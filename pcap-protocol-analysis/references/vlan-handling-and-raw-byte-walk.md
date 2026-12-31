# VLAN Tags and dpkt: The Silent Failure

## The Problem

`dpkt.ethernet.Ethernet(buf)` **silently fails** on VLAN-tagged frames (ether type `0x8100`).

When dpkt's Ethernet parser sees `0x8100` at offset 12-13, it does NOT strip the 4-byte VLAN header (TCI + real EtherType). Instead:
- `eth.type` stays as `0x8100`
- The IP check (`eth.type in (ETH_TYPE_IP, ETH_TYPE_IP6)`) fails
- `extract_diameter()` returns `[]`
- You see `Payload: 0 bytes` when inspecting `ip.data`

**The user sees no error** — just "0 diameter messages" even though the pcap is full of them.

## Detection

Always check the pcap **link type** AND sniff the first few frames' raw hex:

```python
import struct, dpkt

with open('capture.pcap', 'rb') as f:
    reader = dpkt.pcap.Reader(f)
    linktype = reader.datalink()
    print(f"Link type: {linktype} ({dpkt.pcap.dlt_to_str(linktype)})")

    for i, (ts, buf) in enumerate(reader):
        if i >= 3: break
        eth_type = struct.unpack('!H', buf[12:14])[0]
        print(f"Packet {i+1}: ethertype @12=0x{eth_type:04x}")
        if eth_type == 0x8100 and len(buf) >= 16:
            real_eth = struct.unpack('!H', buf[16:18])[0]
            print(f"  → VLAN! Real EtherType @16=0x{real_eth:04x}")
            if real_eth == 0x0800 and len(buf) >= 38:
                ver_ihl = buf[18]
                ihl = (ver_ihl & 0x0F) * 4
                proto = buf[27]
                print(f"  IP @18: proto={proto}, ihl={ihl}")
```

## Two Approaches

### Approach A: VLAN Stripping (fragile)

Slice out the 4-byte VLAN header and re-parse:

```python
raw = buf[:12] + buf[16:]  # dst(6) + src(6) + skip VLAN(4) = rest
eth = dpkt.ethernet.Ethernet(raw)
```

**Caveat**: After VLAN stripping, dpkt's IP parser may produce glitched results (`ip.src` shows raw bytes, `ip.data` has 0 length). Not recommended.

### Approach B: Raw Byte Walk (RECOMMENDED)

Skip dpkt's protocol stack entirely. Walk packet bytes manually with `struct.unpack`. Use dpkt only for `pcap.Reader()` and `dpkt.diameter.Diameter()`:

```python
from dpkt.diameter import Diameter, AVP
```

**Use dpkt for**:
- `pcap.Reader()` / `pcapng.Reader()` — pcap format, frame iteration, timestamps
- `dpkt.diameter.Diameter(buf)` — real Diameter header + AVP parsing (works on raw payload)
- `dpkt.diameter.AVP(data)` — individual AVP parsing from grouped AVP payloads

**Do NOT use dpkt for**:
- `dpkt.ethernet.Ethernet(buf)` on VLAN-tagged pcaps — use raw byte walk
- `dpkt.ip.IP(data)` on VLAN-stripped buffers — may produce glitched results
- `bytes(ip.data)` — may return zero-length payload

### Raw Byte Walk Algorithm

See `templates/diameter-error-chain-analyzer.py` for the complete working implementation. The algorithm:

1. Parse Ethernet header (bytes 0-13), get ethertype
2. If 0x8100, skip 4 bytes (VLAN TCI), re-read ethertype at offset 16
3. Parse IPv4 header at offset 18 (or for 8100) to get proto 132, src IP, dst IP
4. Compute SCTP start = offset + IP IHL
5. Walk SCTP chunks from there:
   - Skip 12-byte SCTP common header
   - For each DATA chunk (type=0): check PPID at chunk_offset+12 for 46/57
   - Parse Diameter from chunk_offset+16

## Edge Cases to Check

1. **Multiple VLAN tags** (Q-in-Q, 802.1ad): two `0x8100` or `0x88a8` + `0x8100`. Walk until you find a non-VLAN EtherType.
2. **Linux SLL (cooked-mode) capture** (link type 113): header structure is different. Detect with `reader.datalink()`.
3. **Raw IP captures** (link type 101/228): no Ethernet header at all — IP/SCTP starts at byte 0.
4. **Multi-chunk SCTP packets**: Process ALL DATA chunks in a single SCTP packet — each may contain a Diameter message.
5. **Stacked Diameter messages**: A single SCTP DATA chunk may contain multiple Diameter messages back-to-back. Parse one, advance by `dia.len`, parse the next.
