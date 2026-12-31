# dpkt SCTP + Diameter Extraction

## ⚠️ Critical: VLAN Tags Break dpkt's Protocol Stack

`dpkt.ethernet.Ethernet(buf)` **silently fails** on VLAN-tagged frames (ether type `0x8100`). The Ethernet parser sees `0x8100`, doesn't strip the 4-byte VLAN header, and the IP check fails — you get "0 diameter messages" with no error.

**If your pcap has VLAN tags, do not use `dpkt.ethernet.Ethernet()` or `dpkt.ip.IP()` for SCTP extraction.** Use the raw byte walk pattern in `references/vlan-handling-and-raw-byte-walk.md`. Only use dpkt classes: `pcap.Reader()`, `pcapng.Reader()`, `dpkt.diameter.Diameter()`, `dpkt.diameter.AVP()`.

Always detect VLAN on the first packet before writing extraction code:
```python
import struct
eth_type = struct.unpack('!H', buf[12:14])[0]
if eth_type == 0x8100:
    print("VLAN detected — switch to raw byte walk")
    # See references/vlan-handling-and-raw-byte-walk.md
```

## The Problem

SCTP (Stream Control Transmission Protocol) encapsulates Diameter messages in DATA chunks. 
You must walk the SCTP chunk chain, find DATA chunks with PPID 46 or 57, and feed the payload 
to `dpkt.diameter.Diameter`.

## SCTP Packet Structure

```
SCTP Common Header (12 bytes):
  - Source Port (2 bytes)
  - Dest Port (2 bytes)
  - Verification Tag (4 bytes)
  - Checksum (4 bytes)

Chunks follow the common header. Each chunk:
  - Chunk Type (1 byte): 0=DATA, 1=INIT, 2=INIT ACK, etc.
  - Chunk Flags (1 byte)
  - Chunk Length (2 bytes): includes this 4-byte header
  - Chunk Value (variable)

For DATA chunks (type=0):
  - TSN (4 bytes)
  - Stream Identifier (2 bytes)
  - Stream Sequence Number (2 bytes)
  - Payload Protocol Identifier / PPID (4 bytes) ← THIS identifies Diameter
  - User Data (rest of chunk)
```

## PPID Values for Diameter

| PPID | Protocol |
|------|----------|
| 46   | Diameter over SCTP (IANA-assigned) |
| 57   | Diameter (alternative/legacy) |

## Working Extraction Code (WITH SCTP Reassembly)

```python
import struct
import dpkt
from dpkt.diameter import Diameter


class SCTPReassembler:
    """Reassembles fragmented SCTP DATA chunks into complete messages."""

    def __init__(self):
        self._fragments = {}

    def feed(self, src_ip, dst_ip, verif_tag, stream_id,
             flags, ppid, payload, frame_num):
        """Feed a DATA chunk fragment. Yields (complete_bytes, frame_num).

        RFC 4960 §3.3.1 DATA chunk flags byte:
          Reserved(5) | U(1) | B(1) | E(1)
          U=0x04, B=0x02, E=0x01
        """
        u_bit = bool(flags & 0x04)  # Unordered
        b_bit = bool(flags & 0x02)  # Beginning fragment
        e_bit = bool(flags & 0x01)  # Ending fragment

        key = (src_ip, dst_ip, verif_tag, stream_id)
        if u_bit or (b_bit and e_bit):
            yield (payload, frame_num)       # single message
        elif b_bit and not e_bit:
            self._fragments[key] = {'buf': bytearray(payload), 'first_frame': frame_num}
        elif not b_bit and not e_bit:
            if key in self._fragments:
                self._fragments[key]['buf'].extend(payload)
            else:
                self._fragments[key] = {'buf': bytearray(payload), 'first_frame': frame_num}
        elif not b_bit and e_bit:
            if key in self._fragments:
                self._fragments[key]['buf'].extend(payload)
                complete = bytes(self._fragments[key]['buf'])
                del self._fragments[key]
                yield (complete, frame_num)
            else:
                yield (payload, frame_num)


def extract_diameter_from_frame(pkt_buf, frame_num, reassembler):
    """Extract all Diameter messages from a raw pcap frame buffer."""
    results = []
    try:
        eth = dpkt.ethernet.Ethernet(pkt_buf)
    except Exception:
        return results

    if eth.type not in (dpkt.ethernet.ETH_TYPE_IP, dpkt.ethernet.ETH_TYPE_IP6):
        return results

    ip = eth.data
    src, dst = str(ip.src), str(ip.dst)
    proto = ip.nxt if isinstance(ip, dpkt.ip6.IP6) else ip.p

    if proto != 132:  # SCTP only
        return results

    raw = bytes(ip.data)

    # ⚠️ CRITICAL: SCTP common header is 12 bytes. Chunks start at +12, NOT 0!
    offset = 12
    while offset + 4 <= len(raw):
        chunk_type = raw[offset]
        chunk_flags = raw[offset + 1]
        chunk_len = struct.unpack('!H', raw[offset+2:offset+4])[0]
        if chunk_len < 4:
            break

        if chunk_type == 0:  # DATA chunk
            if chunk_len < 20:
                offset += ((chunk_len + 3) // 4) * 4
                continue
            ppid = struct.unpack('!I', raw[offset+12:offset+16])[0]
            if ppid in (46, 57):
                stream_id = struct.unpack('!H', raw[offset+4:offset+6])[0]
                data_start = offset + 16
                data_end = min(offset + chunk_len, len(raw))
                # Feed to reassembler (handle fragmentation via B/E bits)
                for complete_msg, fn in reassembler.feed(
                    src, dst, 0, stream_id, chunk_flags, ppid,
                    raw[data_start:data_end], frame_num
                ):
                    if len(complete_msg) >= 20 and complete_msg[0] == 1:
                        try:
                            dia = Diameter(complete_msg)
                            if dia.v == 1 and dia.len > 20:
                                results.append((dia, src, dst, fn))
                        except Exception:
                            pass
        offset += ((chunk_len + 3) // 4) * 4  # 4-byte align

    return results
```

## ⚠️ CRITICAL: SCTP Common Header Offset Bug

**SCTP chunks do NOT start at byte 0 of the SCTP payload.** The SCTP common header is **12 bytes**:

```
SrcPort(2) + DstPort(2) + VerifTag(4) + Checksum(4) = 12 bytes
```

The first chunk starts at **offset 12**, NOT 0.

**Wrong** (starts at 0 — reads checksum bytes as chunk type, finds 0 messages):
```python
sctp_data = bytes(ip.data)
offset = 0                              # ← BUG: offset 0 is checksum, not a chunk!
while offset + 4 <= len(sctp_data):
```

**Correct** (starts at 12):
```python
sctp_data = bytes(ip.data)
offset = 12                             # ← CORRECT: skip 12-byte common header
while offset + 4 <= len(sctp_data):
```

This is the **#1 bug** when writing dpkt-based SCTP extractors. You'll get "0 diameter messages" with no error, no exception, and the pcap reader works fine. Every single extraction function MUST start chunk walking at +12.

## ⚠️ CRITICAL: SCTP Fragmentation (B/E Bits)

Diameter messages > ~1400 bytes get **fragmented across multiple SCTP DATA chunks**. The chunks carry B-bit (beginning) and E-bit (end) in their chunk-flags byte:

| B | E | Meaning |
|---|---|---|
| 0 | 0 | Middle fragment |
| 0 | 1 | Last fragment (reassemble and parse) |
| 1 | 0 | First fragment of a multi-chunk message |
| 1 | 1 | Complete unfragmented message (or U-bit=1 = unordered single) |

**Without reassembly**, `dpkt.diameter.Diameter(only_the_first_chunk)` only sees the header + first few AVPs — **Result-Code is always missing** because it's usually deep in the AVP chain. This causes:
- `result_code = 0` for every truncated message
- Error detection returns 0 results (no Result-Code >= 3001)
- Even though E-bit flags ARE correctly parsed (in the first chunk header)
- You see "20 E-bit responses" but "0 error chains"

**Always use a `SCTPReassembler` class** (see the template). Feed each DATA chunk's payload, and only call `Diameter()` when the E-bit says the message is complete.

## ⚠️ CRITICAL: dpkt AVP Padding Bug (RFC 3588 §4)

**dpkt's `Diameter.unpack()` misparses AVPs.** Per RFC 3588 §4:

> A number of zero-valued bytes are added to the end of the AVP Data field till a word boundary is reached. The length of the padding is not reflected in the AVP Length field.

dpkt's `Diameter.unpack()` walks AVPs like this:
```python
avp = AVP(self.data)
l_.append(avp)
self.data = self.data[len(avp):]         # ← BUG: uses UNPADDED length
```

`len(avp)` returns the unpadded AVP length. The next real AVP is on a 4-byte boundary, but dpkt advances past it by only the unpadded length, landing on padding bytes. It creates a garbage AVP (code=0/len=0) and stops. **Only 1-2 AVPs are parsed.** The Result-Code AVP is always missed → every message has `result_code=0` → 0 errors detected.

**SYMPTOM**: diagnostic shows `Dia parse OK: 2 AVPs` on every message, even in non-VLAN pcaps. Should show 10-30+.

**THE FIX**: Use a manual AVP walk with correct 4-byte alignment:

```python
def walk_avps(buf):
    """Walk AVP buffer with correct 4-byte padding (RFC 3588 §4 fix).
    Yields dicts: {code, flags, len, padded_len, vendor_flag, vendor_id, data}.
    Use *instead of* dpkt.diameter.Diameter.avps.
    """
    offset = 0
    while offset < len(buf):
        b = buf[offset:]
        if len(b) < 8:
            break
        code = struct.unpack('!I', b[0:4])[0]
        flags = b[4]
        avp_len = (b[5] << 16) | (b[6] << 8) | b[7]
        if avp_len < 8 or avp_len > len(b):
            break
        vendor_flag = bool(flags & 0x80)
        d_off = 8
        vid = None
        if vendor_flag:
            if avp_len < 12:
                break
            vid = struct.unpack('!I', b[d_off:d_off+4])[0]
            d_off += 4
        data = b[d_off:d_off + avp_len - d_off]
        # ⭐ KEY: round up to 4-byte boundary
        padded_len = ((avp_len + 3) // 4) * 4
        yield {'code': code, 'flags': flags, 'len': avp_len,
               'padded_len': padded_len, 'vendor_flag': vendor_flag,
               'vendor_id': vid, 'data': data}
        offset += padded_len
```

**Also use `parse_diameter_header()` for header fields** instead of `dpkt.diameter.Diameter()` when you're already doing raw byte parsing:

```python
def parse_diameter_header(buf):
    if len(buf) < 20 or buf[0] != 1:
        return None
    return {
        'v': 1,
        'len': (buf[1] << 16) | (buf[2] << 8) | buf[3],
        'flags': buf[4],
        'cmd': (buf[5] << 16) | (buf[6] << 8) | buf[7],
        'app_id': struct.unpack('!I', buf[8:12])[0],
        'hop_id': struct.unpack('!I', buf[12:16])[0],
        'end_id': struct.unpack('!I', buf[16:20])[0],
    }
```

## ⚠️ Application-ID Filtering

The working pyshark script uses `display_filter='diameter.applicationId == 16777236'` — it only processes IMS Diameter traffic. When porting to dpkt, add this filter explicitly:

```python
for dia, src, dst in extract_diameter(buf):
    if app_id_filter and dia.app_id != app_id_filter:
        continue
    f = process_diameter(dia, src, dst, frame_num)
```

Without this filter, you'll process many more messages (the pyshark version filtered them out). Pass `--app-id 16777236` to match pyshark output.

## dpkt.diameter.Diameter vs AVP Reference

| dpkt.Diameter attribute | Type | Description |
|---|---|---|
| `.v` | int | Version (always 1) |
| `.len` | int | Message length (unpacked from 3 bytes) |
| `.flags` | int | Raw flags byte |
| `.request_flag` | property(bool) | R-bit (bit 7) |
| `.proxiable_flag` | property(bool) | P-bit (bit 6) |
| `.error_flag` | property(bool) | E-bit (bit 5) |
| `.retransmit_flag` | property(bool) | T-bit (bit 4) |
| `.cmd` | int | Command code |
| `.app_id` | int | Application-ID |
| `.hop_id` | int | Hop-by-Hop Identifier |
| `.end_id` | int | End-to-End Identifier |
| `.avps` | list(AVP) | All parsed AVPs |

| dpkt.AVP attribute | Type | Description |
|---|---|---|
| `.code` | int | AVP Code |
| `.flags` | int | Raw flags byte |
| `.vendor_flag` | property(bool) | V-bit |
| `.mandatory_flag` | property(bool) | M-bit |
| `.protected_flag` | property(bool) | P-bit |
| `.len` | int | AVP length (unpacked from 3 bytes) |
| `.vendor` | int | Vendor-ID (only if V-bit set, set during unpack) |
| `.data` | bytes | Raw AVP value (after header + optional vendor) |

### Decoding AVP Data

```python
import struct

def avp_str(avp):
    """Decode AVP data as UTF-8 string, stripping null padding."""
    return avp.data.decode('utf-8').rstrip('\x00')

def avp_int(avp):
    """Decode AVP data as 4-byte big-endian int."""
    if len(avp.data) == 4:
        return struct.unpack('!I', avp.data)[0]
    elif len(avp.data) == 2:
        return struct.unpack('!H', avp.data)[0]
    return None
```

### Key AVP Codes

| Code | Name | Data type | Notes |
|---|---|---|---|
| 1 | User-Name | UTF-8 string | 3GPP: IMSI in NAI format (e.g. `00101@ims.mnc...`). Strip `@domain` for clean IMSI. |
| 258 | Auth-Application-Id | 4-byte int | |
| 263 | Session-Id | UTF-8 string | |
| 264 | Origin-Host | UTF-8 string (FQDN) | |
| 266 | Vendor-Id | 4-byte int | |
| 268 | Result-Code | 4-byte int | |
| **281** | **Error-Message** | **UTF-8 string** | **Human-readable error text on error responses. Always check `avp_str()` — may be absent even when E-bit is set.** |
| 283 | Destination-Realm | UTF-8 string | |
| 293 | Destination-Host | UTF-8 string (FQDN) | |
| 296 | Origin-Realm | UTF-8 string | |
| 297 | Experimental-Result | Grouped AVP | Contains Vendor-Id (266) + Experimental-Result-Code (298) |
| 298 | Experimental-Result-Code | 4-byte int | |
| 443 | Subscription-Id | Grouped AVP | Contains type (450) + data (444) |
| 444 | Subscription-Id-Data | UTF-8 string | |
| 450 | Subscription-Id-Type | 4-byte int | 0=IMSI, 1=SIP-URI, 2=NAI, 3=PRIVATE, **4=MSISDN** |

### Subscription-Id-Type Values

| Value | Name | Per |
|---|---|---|
| 0 | END_USER_IMSI | RFC 4006 §8.49 |
| 1 | END_USER_SIP_URI | RFC 4006 §8.49 |
| 2 | END_USER_NAI | RFC 4006 §8.49 |
| 3 | END_USER_PRIVATE | RFC 4006 §8.49 |
| **4** | **END_USER_MSISDN** | **RFC 4006 §8.49** (NOT 5) |
| 5 | (undefined in RFC 4006) | Reserved/vendor-specific |

> ⚠️ Common bug: mapping type 4 as 'E164' and type 5 as 'MSISDN'. Type 4 IS MSISDN. Type 5 doesn't exist in RFC 4006 and is sometimes used by vendors for their own purposes.
