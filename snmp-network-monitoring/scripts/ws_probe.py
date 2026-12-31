#!/usr/bin/env python3
"""Zero-dependency WebSocket probe for verifying JSON stream protocols.

Hand-rolls the RFC 6455 handshake + frame parse + client masking so a
protocol can be verified live without a WS library (e.g. a collector's
/api/v1/stream endpoint). Same spirit as verify_snmp.py: prove the real
wire path, no deps, no sudo.

Usage:
    ws_probe.py [host] [port] [path] [seconds]
    # sends {"type":"snapshot","series_id": SERIES, "window_ms": 30000}
    # then subscribes and counts live frames for N seconds

Environment:
    WS_SERIES   series id to snapshot/subscribe (default "series/one")
    WS_SEND     extra JSON client message to send after subscribe

Prints every frame type received; exits non-zero on close/timeout with
no frames. Expects server frames to be JSON text messages.
"""
import base64
import json
import os
import socket
import struct
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8081
PATH = sys.argv[3] if len(sys.argv) > 3 else "/api/v1/stream"
SECONDS = int(sys.argv[4]) if len(sys.argv) > 4 else 6
SERIES = os.environ.get("WS_SERIES", "series/one")
EXTRA = os.environ.get("WS_SEND", "")

def ws_handshake(host, port, path):
    s = socket.create_connection((host, port), timeout=5)
    key = base64.b64encode(os.urandom(16)).decode()
    req = (f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\n"
           f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
    s.sendall(req.encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        resp += s.recv(4096)
    if b"101" not in resp.split(b"\r\n", 1)[0]:
        raise RuntimeError(f"handshake failed: {resp[:200]!r}")
    return s

def ws_send(s, payload):
    data = payload.encode()
    if len(data) < 126:
        header = bytes([0x81, 0x80 | len(data)])          # text + MASK bit
    elif len(data) < 65536:
        header = bytes([0x81, 0x80 | 126]) + struct.pack(">H", len(data))
    else:
        header = bytes([0x81, 0x80 | 127]) + struct.pack(">Q", len(data))
    mask = os.urandom(4)                                   # client frames MUST be masked
    s.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

def ws_recv(s, timeout=5):
    s.settimeout(timeout)
    def read_exact(n):
        buf = b""
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf
    first = read_exact(2)
    opcode = first[0] & 0x0F
    ln = first[1] & 0x7F
    if ln == 126:
        ln = struct.unpack(">H", read_exact(2))[0]
    elif ln == 127:
        ln = struct.unpack(">Q", read_exact(8))[0]
    payload = read_exact(ln)
    if opcode == 8:
        return None                                        # close frame
    if opcode == 9:                                        # server ping -> pong
        ws_send_raw(s, 0x8A, payload)
        return ws_recv(s, timeout)
    return json.loads(payload.decode()) if payload else {}

def ws_send_raw(s, opcode, payload=b""):
    header = bytes([opcode | 0x80, len(payload)])
    s.sendall(header + payload)

s = ws_handshake(HOST, PORT, PATH)
print(f"==> ws connected {HOST}:{PORT}{PATH} (series {SERIES})")

ws_send(s, json.dumps({"type": "snapshot", "series_id": SERIES, "window_ms": 30000}))
snap = ws_recv(s)
print(f"    snapshot: type={snap.get('type')} samples={len(snap.get('samples', []))} last_seq={snap.get('last_sequence')} missing={snap.get('missing_count')}")

ws_send(s, json.dumps({"type": "subscribe", "series_ids": [SERIES]}))
if EXTRA:
    ws_send(s, EXTRA)

got, last_seq, gaps = 0, snap.get("last_sequence") or 0, 0
start = time.time()
while time.time() - start < SECONDS:
    msg = ws_recv(s, 6)
    if msg is None:
        print("    server closed connection")
        break
    t = msg.get("type")
    if t == "sample":
        seq = msg["sample"]["sequence"]
        if seq != last_seq + 1:
            gaps += 1
            print(f"    GAP: seq {last_seq} -> {seq}")
        last_seq = seq
        got += 1
    elif t == "health":
        print(f"    health: {msg.get('collector')}")
    elif t == "pong":
        pass

# Replay check: ask for the last 3 sequences, then DRAIN until the reply
# arrives — an in-flight live 'sample' frame may be read first; keep
# reading until type == 'snapshot' or 'error'.
ws_send(s, json.dumps({"type": "replay", "series_id": SERIES, "after_sequence": max(last_seq - 3, 1)}))
reply = None
for _ in range(5):
    msg = ws_recv(s, 4)
    if msg is None:
        break
    if msg.get("type") in ("snapshot", "error"):
        reply = msg
        break
print(f"    replay: type={reply.get('type') if reply else 'timeout'} samples={len(reply.get('samples', [])) if reply else '?'} last_seq={reply.get('last_sequence') if reply else '?'}")

print(f"==> live frames: {got}, gaps: {gaps}, final seq: {last_seq}")
print("WS_PROTOCOL_OK" if gaps == 0 and got >= 1 else "WS_PROTOCOL_FAIL")
