#!/usr/bin/env python3
"""
Diagnose PCAP structure — run FIRST when getting "0 diameter messages" from dpkt.

Detects VLAN tags, walks SCTP chunks, and tests dpkt.diameter parsing
on the first 3 packets. Covers both raw byte walk and dpkt's native
parse for comparison.

Usage:
  python diagnose-pcap-structure.py ./capture.pcap
"""
import sys
import struct
import dpkt
from dpkt.diameter import Diameter

pcap_path = sys.argv[1]

with open(pcap_path, 'rb') as f:
    try:
        reader = dpkt.pcap.Reader(f)
        linktype = reader.datalink()
        print(f"Pcap format: pcap  Link type: {linktype} ({dpkt.pcap.dlt_to_str(linktype)})")
    except ValueError:
        f.seek(0)
        try:
            reader = dpkt.pcapng.Reader(f)
            linktype = reader.datalink()
            dbginfo = getattr(reader, 'sh', reader)
            print(f"Pcap format: pcapng  Link type: {linktype}")
        except Exception as e:
            print(f"Cannot open pcap: {e}")
            sys.exit(1)

    for i, (ts, buf) in enumerate(reader):
        if i >= 3:
            break

        print(f"\n{'='*70}")
        print(f"PACKET {i+1}: {len(buf)} bytes")

        # Hex dump first 80 bytes
        hex_bytes = buf[:80].hex()
        print(f"  Raw hex (first 80):")
        for row in range(0, min(len(hex_bytes), 160), 32):
            off = row // 2
            print(f"    [{off:3d}-{off+15:3d}] {' '.join(hex_bytes[row:row+32])}")

        if len(buf) < 14:
            print("  Too short, skipping")
            continue

        eth_type = struct.unpack('!H', buf[12:14])[0]
        print(f"  EtherType @12: 0x{eth_type:04x}")

        # Manual raw byte walk
        if eth_type == 0x8100 and len(buf) >= 18:
            real_eth = struct.unpack('!H', buf[16:18])[0]
            print(f"  → VLAN! Real EtherType @16: 0x{real_eth:04x}")
            offset = 18
        else:
            offset = 14
            real_eth = eth_type

        if real_eth not in (0x0800, 0x86DD):
            print(f"  Not IPv4/IPv6 (0x{real_eth:04x}) — skipping")
            continue

        # IPv4
        if real_eth == 0x0800:
            if len(buf) < offset + 20:
                print("  Too short for IP header")
                continue
            ihl = (buf[offset] & 0x0F) * 4
            ip_len = struct.unpack('!H', buf[offset+2:offset+4])[0]
            proto = buf[offset + 9]
            src = '.'.join(str(b) for b in buf[offset+12:offset+16])
            dst = '.'.join(str(b) for b in buf[offset+16:offset+20])
            print(f"  IPv4: {src} → {dst}, proto={proto}, ihl={ihl}, tot_len={ip_len}")

            if proto == 132 and len(buf) > offset + ihl + 12:
                sctp_off = offset + ihl
                sctp_len = min(ip_len - ihl, len(buf) - sctp_off)
                sctp_data = buf[sctp_off:sctp_off + sctp_len]

                s_src = struct.unpack('!H', sctp_data[0:2])[0]
                s_dst = struct.unpack('!H', sctp_data[2:4])[0]
                svtag = struct.unpack('!I', sctp_data[4:8])[0]
                print(f"  SCTP @{sctp_off}: port {s_src}→{s_dst}, verif=0x{svtag:08x}")

                chunk_off = 12  # skip SCTP common header
                while chunk_off + 4 <= len(sctp_data):
                    ctype = sctp_data[chunk_off]
                    clen = struct.unpack('!H', sctp_data[chunk_off+2:chunk_off+4])[0]
                    cname = {0: 'DATA', 1: 'INIT', 2: 'INIT-ACK', 3: 'SACK',
                             4: 'HB', 5: 'HB-ACK', 6: 'ABORT', 7: 'SHUTDOWN',
                             8: 'SHUTDOWN-ACK', 9: 'ERROR', 10: 'COOKIE-ECHO',
                             11: 'COOKIE-ACK'}.get(ctype, f'?{ctype}')
                    if clen < 4:
                        break

                    if ctype == 0 and clen >= 20:
                        ppid = struct.unpack('!I', sctp_data[chunk_off+12:chunk_off+16])[0]
                        d_start = chunk_off + 16
                        d_end = min(chunk_off + clen, len(sctp_data))
                        print(f"    DATA chunk @{chunk_off}: len={clen}, PPID={ppid}, data=[{d_start}:{d_end}]")

                        if ppid in (46, 57):
                            payload = sctp_data[d_start:d_end]
                            print(f"      → DIAMETER PPID! First bytes: {payload[:20].hex()}")
                            if len(payload) >= 20 and payload[0] == 1:
                                try:
                                    dia = Diameter(payload)
                                    print(f"      → dpkt parse OK: v={dia.v}, cmd={dia.cmd}, len={dia.len}")
                                    print(f"      → flags=0x{dia.flags:02x} R={bool(dia.request_flag)} E={bool(dia.error_flag)}")
                                    print(f"      → hop_id=0x{dia.hop_id:08x} end_id=0x{dia.end_id:08x}")
                                    print(f"      → {len(dia.avps)} AVPs")
                                    for avp in dia.avps[:5]:
                                        val = avp.data.decode('utf-8', errors='replace').rstrip('\x00')
                                        print(f"        code={avp.code} len={avp.len} data='{val[:80]}'")
                                except Exception as e:
                                    print(f"      → dpkt parse FAILED: {e}")
                        else:
                            print(f"      (not Diameter PPID)")
                    else:
                        print(f"    {cname} chunk @{chunk_off}: type={ctype}, len={clen}")

                    chunk_off += ((clen + 3) // 4) * 4

        # Also test dpkt's own native parsing for comparison
        if eth_type == 0x8100:
            print(f"\n  dpkt native parse (with VLAN stripping):")
            try:
                stripped = buf[:12] + buf[16:]
                eth = dpkt.ethernet.Ethernet(stripped)
                print(f"    Ethernet type=0x{eth.type:04x}")
                ip = eth.data
                if isinstance(ip, dpkt.ip.IP):
                    print(f"    IP: {ip.src} → {ip.dst}, proto={ip.p}")
                    raw = bytes(ip.data)
                    print(f"    Payload: {len(raw)} bytes")
                else:
                    print(f"    Not IP: {type(ip).__name__}")
            except Exception as e:
                print(f"    Error: {e}")
