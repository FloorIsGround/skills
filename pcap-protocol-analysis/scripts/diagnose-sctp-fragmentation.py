#!/usr/bin/env python3
"""
Diagnose SCTP fragmentation in a pcap.
Run this FIRST if dpkt analyzes find very few AVPs per Diameter message
or 0 errors despite E-bit responses existing.

Reports:
  • Total DATA chunks found
  • Fragmented vs unfragmented message counts (B/E bit distribution)
  • AVP counts per message (few AVPs + many SCTP fragments = fragmentation bug)
  • Sample of fragmented message IDs
"""

import sys, struct, dpkt
from dpkt.diameter import Diameter
from collections import Counter

pcap_path = sys.argv[1]

class DiagReassembler:
    def __init__(self):
        self._fragments = {}
        self.chunk_counts = Counter()
        self.chunk_samples = []
        self.avps_per_msg = []
        self.fragmented_ids = []

    def feed(self, src, dst, verif_tag, stream_id, flags, ppid, payload, frame_num):
        b = bool(flags & 0x02)
        e = bool(flags & 0x04)
        u = bool(flags & 0x01)

        if u or (b and e):
            self.chunk_counts['unfragmented (U or B+E)'] += 1
            yield (payload, frame_num)
            return

        key = (src, dst, verif_tag, stream_id)

        if b and not e:
            self.chunk_counts['first fragment'] += 1
            self._fragments[key] = {'buf': bytearray(payload), 'first_frame': frame_num}
        elif not b and not e:
            self.chunk_counts['middle fragment'] += 1
            if key in self._fragments:
                self._fragments[key]['buf'].extend(payload)
            else:
                self._fragments[key] = {'buf': bytearray(payload), 'first_frame': frame_num}
        elif not b and e:
            self.chunk_counts['last fragment'] += 1
            if key in self._fragments:
                self._fragments[key]['buf'].extend(payload)
                complete = bytes(self._fragments[key]['buf'])
                fn0 = self._fragments[key]['first_frame']
                del self._fragments[key]
                yield (complete, fn0)
                self.chunk_counts['reassembled msgs'] += 1
                self.fragmented_ids.append(fn0)
            else:
                yield (payload, frame_num)
                self.chunk_counts['orphan last frag'] += 1


def extract_diameter(buf, frame_num, reassembler):
    """Simplified extraction (no VLAN, no raw walk — just dpkt stack)."""
    if len(buf) < 14:
        return []
    eth_type = struct.unpack('!H', buf[12:14])[0]
    if eth_type == 0x8100:
        return []  # Skip VLAN for this diagnostic
    try:
        eth = dpkt.ethernet.Ethernet(buf)
    except Exception:
        return []
    if eth.type not in (dpkt.ethernet.ETH_TYPE_IP, dpkt.ethernet.ETH_TYPE_IP6):
        return []
    ip = eth.data
    src, dst = str(ip.src), str(ip.dst)
    proto = ip.p if isinstance(ip, dpkt.ip.IP) else ip.nxt if isinstance(ip, dpkt.ip6.IP6) else 0
    if proto != 132:
        return []
    raw = bytes(ip.data)

    results = []
    offset = 12
    while offset + 4 <= len(raw):
        ctype = raw[offset]
        cflags = raw[offset + 1]
        clen = struct.unpack('!H', raw[offset+2:offset+4])[0]
        if clen < 4:
            break
        if ctype == 0 and clen >= 20:
            ppid = struct.unpack('!I', raw[offset+12:offset+16])[0]
            if ppid in (46, 57):
                sid = struct.unpack('!H', raw[offset+4:offset+6])[0]
                d_start = offset + 16
                d_end = min(offset + clen, len(raw))
                for complete, fn in reassembler.feed(
                    src, dst, 0, sid, cflags, ppid, raw[d_start:d_end], frame_num
                ):
                    if len(complete) >= 20 and complete[0] == 1:
                        try:
                            dia = Diameter(complete)
                            if dia.v == 1 and dia.len > 20:
                                results.append((dia, fn))
                        except Exception:
                            pass
        offset += ((clen + 3) // 4) * 4
    return results


print(f"[*] Analyzing SCTP fragmentation in: {pcap_path}\n")

reassembler = DiagReassembler()
total_pkts = 0
total_chunks = 0

with open(pcap_path, 'rb') as f:
    reader = dpkt.pcap.Reader(f)
    for frame_num, (ts, buf) in enumerate(reader, 1):
        total_pkts += 1
        msgs = extract_diameter(buf, frame_num, reassembler)
        for dia, fn in msgs:
            reassembler.avps_per_msg.append(len(dia.avps))

print(f"  Total frames in pcap:   {total_pkts}")
print(f"  Total DATA chunks:      {sum(reassembler.chunk_counts.values())}")
print(f"\n  Chunk type distribution:")
for k, v in sorted(reassembler.chunk_counts.most_common()):
    print(f"    {k:<25} {v}")

if reassembler.avps_per_msg:
    avg_avps = sum(reassembler.avps_per_msg) / len(reassembler.avps_per_msg)
    min_avps = min(reassembler.avps_per_msg)
    max_avps = max(reassembler.avps_per_msg)
    print(f"\n  Messages parsed:       {len(reassembler.avps_per_msg)}")
    print(f"  AVPs per message:")
    print(f"    Min:   {min_avps}")
    print(f"    Max:   {max_avps}")
    print(f"    Avg:   {avg_avps:.1f}")
    print(f"    <5:    {sum(1 for a in reassembler.avps_per_msg if a < 5)} msgs")
    print(f"    >=20:  {sum(1 for a in reassembler.avps_per_msg if a >= 20)} msgs")

    if reassembler.fragmented_ids:
        print(f"\n  SCTP fragmentation: ACTIVE")
        print(f"    Reassembled msgs:  {len(reassembler.fragmented_ids)}")
        print(f"    Example frame IDs: {reassembler.fragmented_ids[:5]}")
        print(f"\n  ⚠️  Without the SCTPReassembler, these {len(reassembler.fragmented_ids)} messages")
        print(f"     would be truncated (avg {avg_avps:.1f} AVPs actually, but")
        print(f"     only 2-3 AVPs visible without reassembly = no Result-Code).")
    else:
        print(f"\n  ✓ No SCTP fragmentation detected — all messages fit in one chunk.")

else:
    print("\n  No Diameter messages parsed. Check VLAN or SCTP offset.")
    print("  Tip: try debug_pcap.py first to verify the packet structure.")
