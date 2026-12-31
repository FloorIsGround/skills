#!/usr/bin/env python3
"""
Diagnose pyshark diameter field names for your specific tshark version.

Run this FIRST before writing any pyshark-based analysis:
  python diagnose-pyshark-fields.py ./capture.pcap

It dumps ALL diameter layer attributes AND all avp_tree entry contents
from 3 packets so you can see EXACTLY what attribute names exist.

The #1 failure mode with pyshark is hardcoding wrong attribute names.
This script eliminates that by showing you reality.
"""

import pyshark
import sys

if len(sys.argv) < 2:
    print("Usage: python diagnose-pyshark-fields.py <pcap>")
    sys.exit(1)

pcap = sys.argv[1]
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 3

cap = pyshark.FileCapture(pcap, display_filter='diameter',
                          keep_packets=False, use_json=True)

count = 0
for pkt in cap:
    try:
        dia = pkt.diameter
    except AttributeError:
        print(f"Frame {pkt.number}: no diameter layer")
        continue

    print(f"\n{'='*70}")
    print(f"FRAME {pkt.number}")

    # ── All top-level attributes ──
    print(f"\n  [diameter layer attributes]")
    for attr in sorted(dir(dia)):
        if not attr.startswith('_'):
            try:
                val = getattr(dia, attr)
                if not callable(val):
                    # Truncate very long byte strings
                    s = repr(val)
                    if len(s) > 150:
                        s = s[:150] + '...'
                    print(f"    {attr} = {s}")
            except Exception:
                pass

    # ── Field names list ──
    try:
        print(f"\n  [field_names()]")
        for fname in dia.field_names:
            print(f"    {fname}")
    except AttributeError:
        pass

    # ── avp_tree: actual parsed AVP values ──
    try:
        avp_list = dia.avp_tree
        print(f"\n  [avp_tree ({len(avp_list) if isinstance(avp_list, list) else 0} entries)]")
        if isinstance(avp_list, list):
            for i, avp_layer in enumerate(avp_list):
                print(f"\n    avp_tree[{i}]:")
                try:
                    print(f"      layer_name = {avp_layer.layer_name}")
                except AttributeError:
                    pass
                try:
                    for fn in avp_layer.field_names:
                        # Skip binary fields and tree fields
                        if fn in ('len', 'flags', 'pad', 'code', 'vendorId',
                                  'flags_tree', 'addr', 'mcc', 'mnc',
                                  'access-type', 'utran-cell-id-3gpp'):
                            continue
                        val = getattr(avp_layer, fn, 'N/A')
                        s = repr(val)[:120]
                        print(f"      {fn:<35} = {s}")
                except AttributeError:
                    pass
                # Also show inner tree for grouped AVPs
                for fn in avp_layer.field_names:
                    if '_tree' in fn:
                        inner = getattr(avp_layer, fn, None)
                        if inner and isinstance(inner, list):
                            for j, inner_avp in enumerate(inner):
                                try:
                                    for in_fn in inner_avp.field_names:
                                        in_val = getattr(inner_avp, in_fn, 'N/A')
                                        print(f"        (inner) {fn} → {in_fn:<30} = {repr(in_val)[:100]}")
                                except AttributeError:
                                    pass
    except AttributeError:
        print(f"\n  [avp_tree: not available]")

    # ── IP layer for reference ──
    try:
        ip = pkt.ip
        print(f"\n  [ip]  src={ip.src}  dst={ip.dst}")
    except AttributeError:
        pass

    count += 1
    if count >= limit:
        break

cap.close()

print(f"\n{'='*70}")
print(f"Dumped {count} packet(s).")
print(f"\nKey things to note:")
print(f"  1. The 'flags' attribute is a RAW HEX byte, not individual booleans")
print(f"  2. AVP values live in 'avp_tree[i]' with hyphenated field names")
print(f"  3. Look for 'Result-Code', 'Origin-Host', 'Session-Id', 'User-Name' there")
print(f"  4. R-bit = 0x80, E-bit = 0x20 — parse from flags hex")
