---
name: pcap-protocol-analysis
author: FloorIsGround
category: software-development
description: Analyze protocol traffic in PCAP files using tshark JSON dump + Python correlation. Covers tshark field extraction, request↔response correlation, error chain isolation, and filtered PCAP export. Protocol-specific field mappings live in references/.
tags: [pcap, tshark, wireshark, diameter, network-analysis]
triggers:
  - "How do I analyze [protocol] in a pcap?"
  - "Extract [protocol] error chains from a capture"
  - "Correlate requests and responses in a pcap"
  - "Filter error packets to a new pcap"
---

## Linked Files

- **`references/diameter-field-names.md`** — Complete field name reference for Diameter across all three naming systems (dpkt, pyshark, tshark `-e`). Includes Cx/Sh interface specifics and Subscription-Id / User-Name AVP handling.
- **`references/dpkt-sctp-extraction.md`** — SCTP chunk walk pattern, PPID values (46/57), **offset bug warning (chunks start at +12 not 0)**, **AVP padding bug fix (RFC 3588 §4)**, fragmentation reassembly via B/E bits (corrected U=0x04/B=0x02/E=0x01), Subscription-Id-Type reference (type 4=MSISDN, not type 5), and `walk_avps()` / `parse_diameter_header()` functions that bypass dpkt's buggy `Diameter.unpack()`.
- **`references/vlan-handling-and-raw-byte-walk.md`** — **CRITICAL for VLAN-tagged pcaps.** dpkt's `Ethernet()` silently fails on 0x8100 VLAN frames. This reference covers detection, raw byte walk (RECOMMENDED), and VLAN stripping (fragile alternative).
- **`references/diameter-subscriber-extraction.md`** — IMSI/MSISDN/SIP-URI extraction from Subscription-Id and User-Name AVPs. **Includes the critical network-dependent mapping warning**: RFC 4006 says 0=IMSI, 4=MSISDN, but 3GPP IMS networks often invert to 0=E164, 1=IMSI. Covers NAI suffix stripping, heuristic type guessing, and Error-Message AVP (code 281).
- **`scripts/diagnose-pyshark-fields.py`** — **Run this FIRST before any pyshark analysis** (if you must use pyshark). Dumps all diameter layer attributes AND avp_tree contents from 2-3 packets. Reveals exact hyphenated field names (Origin-Host, Result-Code, etc.) and confirms whether flags requires bit parsing.
- **`scripts/diagnose-pcap-structure.py`** — Run this FIRST when getting 0 diameter messages from dpkt. Dumps link type, raw hex, detects VLAN tags, walks SCTP chunks manually, and tests dpkt.diameter parsing on first 3 packets. Covers both raw byte walk and dpkt's native parse for comparison.
- **`scripts/diagnose-sctp-fragmentation.py`** — Run this when dpkt finds 295k messages but 0 error chains despite E-bit responses. Checks B/E bit fragmentation, counts fragmented vs unfragmented messages, reports AVP counts per message to confirm whether Result-Code is being truncated.
- **`templates/diameter-error-chain-analyzer.py`** — dpkt-based template (RECOMMENDED). Reads PCAP directly, parses SCTP+Diameter, **handles fragmentation with SCTPReassembler**, supports `--app-id` filter, **extracts IMSI/MSISDN/Error-Message** with network-adjustable Sub-ID-Type mapping (defaults to 0=E164, 1=IMSI for 3GPP IMS networks), correlates requests↔responses, finds errors, exports CSV/filtered PCAP. **Includes `--frame-numbers` flag** (the `extract` subcommand was missing this — caused AttributeError). No subprocess dependency.

---

# PCAP Protocol Analysis with tshark + Python

## Approach

Layer a Python correlation engine on top of tshark's battle-tested protocol dissectors:

```
tshark (extract protocol fields → JSON)
   ↓
Python (parse, correlate requests↔responses, find errors, trace identifiers)
   ↓
editcap / dpkt (write filtered PCAP)
```

This avoids reimplementing protocol parsing in pure Python (fragile, incomplete) and leverages Wireshark's full dissector suite.

## ⚠️ CRITICAL: pyshark/dpkt Attribute Names Differ Radically

pyshark attribute names come from JSON keys in `tshark -T json -j <protocol>` output. These **differ between Wireshark versions** and also **differ from `-e` field names**. The single biggest failure pattern is an `is_request=0` count for ALL frames because the attribute name was guessed wrong.

**ALWAYS run `scripts/diagnose-pyshark-fields.py` FIRST** on your actual pcap to discover attribute names in your version.

### Key Differences: pyshark vs dpkt vs tshark `-e`

| Feature | tshark `-e` field | pyshark attribute | dpkt.diameter attribute |
|---|---|---|---|
| Request flag | `diameter.flags.request` | `flags` (raw `0x40`/`0xc0`) → parse bits | `.request_flag` (property) |
| Error flag | `diameter.flags.error` | `flags` (raw `0x40`/`0xc0`) → parse bits | `.error_flag` (property) |
| Command code | `diameter.cmd.code` | `.cmd_code` (NOTE: non-standard attr!) | `.cmd` (int) |
| Bit parsing | tshark does it | `int(dia.flags, 16) & 0x80 == R-bit`, `& 0x20 == E-bit` | Built-in properties |
| AVPs | `diameter.avp` (raw hex) or individual AVP fields | `dia.avp_tree` — list of `<AVP Layer>` objects with hyphenated names like `Origin-Host` | `dia.avps` — list of `AVP` objects with `.code`, `.data` |
| Answer frame | `diameter.answer_in` | **Not exposed** in many versions | Not available (use e2e ID) |

**pyshark: `flags` is the raw byte, NOT individual flags.** There is no `flags_request`, `flags_requested`, `flags.request`, or `Request` attribute in most versions. Always:

```python
flags_val = int(dia.flags, 16)
is_request = bool(flags_val & R_BIT)  # 0x80
is_error   = bool(flags_val & E_BIT)  # 0x20
```

**dpkt: use built-in properties.** `dpkt.diameter.Diameter.request_flag`, `.error_flag`, `.cmd` (int), `.avps` (list of `AVP` objects with `.code`, `.data`, `.len`, `.vendor_flag`, etc.). No hex parsing needed.

**For SCTP-encapsulated Diameter**, dpkt is 30-50x faster than pyshark because it reads binary directly (no subprocess). Prefer dpkt for bulk analysis.

## Three Approaches

### Approach A: tshark JSON + Python (lightweight)

Best when you just need a few fields, AVPs are exposed as `-e` targets, and speed matters less.

### Approach B: pyshark (full dissector, recommended for complex protocols)

Best when the protocol has deep AVP nesting (Diameter, RADIUS, GTP') where tshark `-e` fields often return only raw hex blobs like `diameter.avp`. pyshark wraps the full Wireshark dissector engine — every AVP is individually addressable via `dia.avp_tree` as `Layer` objects.

```bash
pip install pyshark
# tshark must also be on PATH (pyshark shells out to it)
```

```python
import pyshark
cap = pyshark.FileCapture('input.pcap', display_filter='diameter',
                          keep_packets=False, use_json=True)
for pkt in cap:
    dia = pkt.diameter
    # ⚠️ Attribute names vary wildly! Flags is a raw byte, NOT individual booleans.
    flags_val = int(dia.flags, 16)
    is_req = bool(flags_val & 0x80)
    is_err = bool(flags_val & 0x20)
    # AVPs are in dia.avp_tree as Layer objects with hyphenated names
    for avp_layer in dia.avp_tree:
        try:
            for fn in avp_layer.field_names:
                if fn == 'Result-Code':
                    rc = getattr(avp_layer, fn)  # Works!
                    # ... etc
        except: pass
cap.close()
```

### Approach C: dpkt (pure binary, fastest — RECOMMENDED for bulk Diameter)

> **⚠️ dpkt 1.9.x AVP padding bug**: `Diameter.unpack()` uses unpadded `len(avp)` to advance between AVPs per RFC 3588 §4, landing on padding bytes and stopping after 1-2 AVPs. **Result-Code AVP is always missed** → 0 errors detected. **USE `walk_avps()` / `parse_diameter_header()` from `references/dpkt-sctp-extraction.md` instead of `dia.avps`.** The template now uses fix.

dpkt v1.9+ ships with `dpkt.diameter.Diameter` — a built-in parser. **No subprocesses, no JSON, 30-50x faster than pyshark** on large pcaps.

```bash
pip install dpkt
```

```python
import dpkt
from dpkt.diameter import Diameter, AVP

with open('input.pcap', 'rb') as f:
    reader = dpkt.pcap.Reader(f)
    for ts, buf in reader:
        msgs = extract_diameter(buf)  # See references/dpkt-sctp-extraction.md
        for dia, src, dst in msgs:
            # ⚠️ dpkt uses `.cmd` (int), NOT `.cmd_code`
            is_req = bool(dia.request_flag)
            is_err = bool(dia.error_flag)
            cmd_code = dia.cmd
            app_id = dia.app_id
            hop_id = dia.hop_id
            end_id = dia.end_id

            # AVPs are decoded as AVP objects with .code and .data
            for avp in dia.avps:
                if avp.code == 264:  # Origin-Host
                    val = avp.data.decode('utf-8').rstrip('\x00')
                elif avp.code == 268:  # Result-Code
                    import struct
                    val = struct.unpack('!I', avp.data)[0]
```

### When to choose each

| Situation | Choice |
|---|---|
| Quick one-off, AVPs exposed as `-e` targets, small pcap | **A: tshark JSON** |
| Deep AVP parsing needed, slow path OK, pcap < 50k packets | **B: pyshark** |
| Large pcap (100k+ packets), speed matters, SCTP/TCP Diameter | **C: dpkt** |
| All AVPs are raw hex blobs in `-e` output, no parsed fields | **C: dpkt** (faster than pyshark) |

## ⚠️ CRITICAL: VLAN Tags Break dpkt's Protocol Stack

`dpkt.ethernet.Ethernet(buf)` **silently fails** on VLAN-tagged frames (ether type `0x8100`). Ethernet sees `0x8100`, doesn't strip the 4-byte VLAN header, and your IP check fails silently — you get "0 diameter messages" with no error.

**ALWAYS check the link type and first few frames' ethertype before writing extraction code:**

```python
import struct
with open('capture.pcap', 'rb') as f:
    reader = dpkt.pcap.Reader(f)
    print(f"Link type: {reader.datalink()}")  # Should be 1 (Ethernet)
    for ts, buf in reader:
        eth_type = struct.unpack('!H', buf[12:14])[0]
        if eth_type == 0x8100:
            print("VLAN detected! Must use raw byte walk.")
        break
```

If VLAN is present, **do NOT use `dpkt.ethernet.Ethernet()` or `dpkt.ip.IP()`** — their internal protocol table gets confused even after manual VLAN stripping. Instead, use a raw byte walk (see `references/vlan-handling-and-raw-byte-walk.md` for the full algorithm).

**When to use which extraction method:**

| Situation | Extraction | dpkt classes to use |
|---|---|---|
| No VLAN, standard Ethernet | `dpkt.ethernet.Ethernet(buf)` → `.data` chain | All dpkt classes are fine |
| VLAN-tagged (0x8100) | Raw byte walk by `struct.unpack` | Only `pcap/pcapng.Reader` and `dpkt.diameter.Diameter()` — skip Ethernet/IP/SCTP classes |
| Unknown link type | Check `reader.datalink()` first | Consult pcap DLT reference |

## dpkt SCTP Extraction Pattern

For Diameter over SCTP, you must walk SCTP DATA chunks looking for PPID 46 or 57. **Two critical bugs**:
1. **SCTP chunks start at offset +12** (past the 12-byte common header), NOT 0
2. **Messages > ~1400 bytes are fragmented** across multiple chunks — must reassemble via B/E bits

See `references/dpkt-sctp-extraction.md` for the complete example with `SCTPReassembler` class, or use `templates/diameter-error-chain-analyzer.py` which includes everything.

## New Recommendations from Testing

- **SCTP chunk offset = 12, NOT 0**: The SCTP common header is 12 bytes (src_port+dst_port+verif_tag+checksum). Chunks start at +12. Starting at 0 reads checksum bytes as chunk type and finds 0 messages — silently, no error.
- **SCTP fragmentation via B/E bits**: Messages >~1400 bytes are fragmented. Without reassembly, `dpkt.diameter.Diameter` sees only the first chunk → misses Result-Code AVP → `result_code=0` for everything → 0 errors despite E-bit set. Always use `SCTPReassembler`.
- **Two-phase strategy for SCTP fragmentation**: (1) In parity mode, **skip fragmented chunks entirely** — only parse `B|E` complete chunks. This avoids partial messages without a reassembler. If missing messages, (2) add reassembly.
- **pyshark is ~1.2M packets/minute** (235k in 240s) — fine for interactive but not bulk.
- **dpkt is ~40M packets/minute** (235k in <10s) — use for large pcaps.
- **pyshark `flags_request` is a lie** — use `int(dia.flags, 16) & 0x80` instead.
- **pyshark `avp_tree`** is a list of Layer objects with hyphenated `field_names` like `Origin-Host`, `Result-Code`, `Session-Id`. Access with `getattr(avp_layer, 'Session-Id')`.
- **`diameter.answer_in` / `answer_to`** are NOT exposed by pyshark in many versions — use End-to-End ID fallback.
- **For dpkt**: AVP data is raw bytes. Decode ints with `struct.unpack('!I', avp.data)` (for 4-byte) and strings with `.decode('utf-8').rstrip('\\x00')`.
- **dpkt AVP `.data`** includes everything after the header (and vendor ID if V-bit set). Length is in `avp.len`.
- **Vendor-specific AVPs (V-bit)**: dpkt shifts the data after 4-byte vendor. pyshark includes `.vendor`/`vendorId` on the avp_tree layer.
- **Application-ID filtering matters**: pyshark's `display_filter='diameter.applicationId == 16777236'` restricts to IMS traffic. The dpkt version must mirror this with `--app-id 16777236` or explicit `if dia.app_id != filter: continue`.
- **AVP padding fix** (⚠️ dpkt bug): dpkt's `Diameter.unpack()` advances by `len(avp)` (unpadded), landing on padding bytes. **Use `walk_avps()` from `references/dpkt-sctp-extraction.md`** instead of `dia.avps` for complete AVP parsing.
- **Subscription-Id-Type AVP code 450**: Type 4 = MSISDN (NOT type 5). RFC 4006 §8.49. Common error to swap.
- **IMSI extraction from User-Name (AVP 1)**: In 3GPP networks, User-Name carries IMSI in NAI format like `001010000000001@ims.mnc001.mcc001.3gppnetwork.org`. Strip up to the `@ims.mnc` suffix for the clean IMSI.
- **Heuristic sub-ID type guessing**: When `Subscription-Id` lacks a type AVP, guess from value pattern: `+1...xxx` = MSISDN, `15-digit numeric` = IMSI, `sip:`/`@` = SIP-URI. Use as fallback, not primary.
- **Subscription-Id-Type mapping is network-dependent**: RFC 4006 defines 0=IMSI, 4=MSISDN. But 3GPP IMS networks commonly invert to 0=E164 (MSISDN), 1=IMSI. **Always check the first 5 frames' type distribution before assuming.** Key off **type name** (via dict lookup), not hardcoded ints.
- **Error-Message AVP (code 281)**: Present on some error responses. Human-readable diagnostic text (UTF-8). Not every error has one — always check for presence before display.
- **`--frame-numbers` flag required on BOTH subparsers**: If `extract` subparser is missing `--frame-numbers`, `args.frame_numbers` raises `AttributeError` on both `analyze` and `extract` commands. Add it to both.
- **`--diameter-only` = re-verify in second pass, write raw frame**: Do NOT rebuild Diameter payloads as fake IP/UDP packets. The user explicitly rejected this approach. Instead, re-read the pcap by frame number and re-run `extract_diameter_from_packet()` on each candidate frame. Skip frames with zero Diameter yields. Write raw Ethernet/SCTP frames for those that pass. Simple, reliable, and produces pcaps Wireshark decodes naturally.

### Step 1: Identify relevant protocol fields

Use tshark's field listing to discover valid `-e` names:

```bash
tshark -G fields | grep '^<protocol>\\.' | sort | less
```

For pyshark, the attribute names mirror the JSON keys from `-T json -j <protocol>` output — these may differ from `-e` field names. **Always run `scripts/diagnose-pyshark-fields.py` first.**

### Step 2a (tshark JSON): Extract to JSON

```bash
tshark -r input.pcap -T json --no-duplicate-keys \
  -e frame.number -e ip.src -e ip.dst \
  -e <protocol.field1> -e <protocol.field2> \
  -j <protocol> \
  > frames.json
```

Use `-j <protocol>` (NOT `--include`) to limit JSON to that protocol layer. Older tshark versions may lack `-j` — omit it or use `-Y <protocol>` to filter frames instead.

**Critical flags:**
- **`--no-duplicate-keys`**: Without this, repeated fields (like `diameter.avp` appearing multiple times per frame) only keep the last value in JSON. With it, they become a JSON array.
- **`-j <protocol>`**: Restricts JSON tree to just that protocol. Speeds up output and reduces noise.

### Step 2b (pyshark): Read directly

```python
import pyshark
cap = pyshark.FileCapture('input.pcap', display_filter='diameter',
                          keep_packets=False, use_json=True)
```

### Step 3: Parse & correlate in Python

Key considerations:
- **Frame matching**: correlate responses to requests via two mechanisms, prefer the first:
  1. **`answer_in`** (primary) — tshark/pyshark attaches this to every request as the exact frame number of its matched response. **Also check `answer_to`** on the response (points back to request). Use both bidirectionally.
  2. **End-to-End transaction ID** (fallback) — use the protocol's transaction ID (e.g. Diameter End-to-End Identifier). For multi-proxy paths, use end-to-end IDs, not hop IDs. Take the *last* request before each response.
- **Async support**: some protocols allow multiple outstanding requests per session. Take the *last* request before the response.
- **Error detection**: check BOTH the protocol error flag AND status/result codes. Some implementations set the error flag, some don't but still return error codes ≥ error threshold.
- **Subscriber info**: subscriber identifiers (IMSI, MSISDN, etc.) often live in the **request** only — responses may not echo them back. Always extract from the request side and carry forward when building error chains.

### Step 4: Filter PCAP output

Three options:

- **Re-read by frame number + re-verify (RECOMMENDED — user-approved approach)** — re-read the pcap by frame number. In the second pass, re-run `extract_diameter_from_packet()` on each candidate frame. Skip frames that yield zero Diameter payloads. Write raw Ethernet/SCTP frames for those that pass. **No IP/UDP reformatting** — the user explicitly rejected this because it strips SCTP context and dpkt's header construction is fragile.

  ```python
  if diameter_only:
      has_dia = any(True for _ in extract_diameter_from_packet(buf, fn, Counters()))
      if not has_dia:
          continue
  writer.writepkt(buf, ts)
  ```

  The first parse pass identifies frame numbers via correlation. The second pass isn't redundant — it guards against edge cases where a frame matches a chain but has no Diameter payload (possible with multi-chunk Ethernet frames where PPID ≠ 46/57).

- **editcap** (no Python deps): `editcap -r input.pcap output.pcap <frame_numbers>` — writes raw frames, preserves SCTP headers.

- **scapy**: `rdpcap()` + filter by frame number + `wrpcap()`

**⚠️ What NOT to do:** Do NOT build fake IP/UDP packets from parsed Diameter bytes to "clean up" the pcap. The user rejected this approach — it produces packets Wireshark may not decode properly (no SCTP association context), and dpkt's IP header construction using `struct.pack` fails on string-vs-bytes type mismatches. The simple "does this frame have Diameter?" filter is correct.

### Step 5: Validate output

1. Compare total frames from tshark vs parsed — mismatches mean parsing is wrong
2. Count orphan responses (responses with no matching request) — indicates broken matching
3. Print `is_request` count BEFORE correlation: if `n_req == 0`, `flags_request` attribute name is wrong
4. Check the **`answer_in`/`answer_to` coverage** — if few requests have `answer_in`, either the protocol dissector doesn't support it or the attribute name is wrong
5. Spot-check a few error chains in Wireshark GUI manually

## Field Names: The Common Pitfall

Wireshark display filter names are **NOT** the same as AVP names in the RFC. The convention is:

| RFC AVP Name | Wireshark field name |
|---|---|
| Origin-Host | `protocol.origin_host` |
| Origin-Realm | `protocol.origin_realm` |
| Session-Id | `protocol.session_id` |
| Result-Code | `protocol.result_code` |
| Subscription-Id-Type | `protocol.subscription_id_type` |
| Subscription-Id-Data | `protocol.subscription_id_data` |

**But pyshark attribute names differ from `-e` field names!** Verify with `scripts/diagnose-pyshark-fields.py`. The template uses a FIELD_MAP dict with candidate fallback lists to handle this.

## tshark CLI Pitfalls

1. **`-j` is correct, `--include` is not** — `--include` doesn't exist in most tshark versions. Use `-j <protocol>`.
2. **`-j` with `-e`**: `-j` limits which protocol layers appear in JSON output. The `-e` fields extract from whatever layers are present. If a frame lacks the protocol, `-e` returns nothing for those fields.
3. **Empty JSON output**: If tshark outputs blank JSON (just `[]`), add a display filter: `-Y diameter` before `-T json` to confirm frames exist first.
4. **Field names vary across versions**: `-T json -j diameter` JSON keys and `-e` field names are NOT the same set. Worse, both change between tshark versions. `diameter.hopbyhopid` (run-together) and `diameter.hop_by_hop` (snake_case) both exist in the wild. **Always check your version** with `-G fields | grep '^diameter\\.'` or the diagnostic script.
5. **AVP-level fields may only be raw hex**: In many tshark versions, individual AVPs (Origin-Host, Session-Id, etc.) are NOT exposed as `-e` fields — only `diameter.avp` raw hex blobs exist. Don't fight this; switch to pyshark.
6. **`--no-duplicate-keys` is critical for JSON**: Without it, repeated fields like `diameter.avp` only keep their last value. With it, they become a JSON array you can iterate.
7. **pyshark `flags_request` returning `''` for everything**: If ALL packets show `is_request=False`, the pyshark attribute name doesn't match. Run `diagnose-pyshark-fields.py` to find the real name. Common alternatives: `Request`, `request_flag`, `diameter.flags.request`, or the field is at a different path (`dia.flags.request` as dotted attribute).
