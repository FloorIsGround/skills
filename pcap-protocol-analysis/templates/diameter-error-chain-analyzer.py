#!/usr/bin/env python3
"""
Diameter Error Chain Analyzer — dpkt (manual AVP walk, RFC 3588 padding fix)
─────────────────────────────────────────────────────────────────────────────
RECOMMENDED for Diameter PCAP analysis. 30-50x faster than pyshark.

Fixes two critical dpkt bugs:
  1. SCTP chunk offset bug — chunks start at +12 (past common header), NOT 0
  2. AVP padding bug (RFC 3588 §4) — dpkt's `Diameter.unpack()` uses unpadded
     `len(avp)` to advance, landing on padding bytes. Only 1-2 AVPs parsed,
     Result-Code always missing → 0 errors. Fixed with manual walk_avps().

Extracts IMSI/MSISDN from Subscription-Id (network-dependent type mapping)
and User-Name (3GPP NAI format), and Error-Message (AVP 281) when present.

⚠️  Subscription-Id-Type mapping varies by network:
    - RFC 4006: 0=IMSI, 4=MSISDN
    - 3GPP IMS networks often invert: 0=E164, 1=IMSI
    Check counters output first and adjust SUB_ID_TYPES accordingly.

Usage:
  pip install dpkt
  python diameter-error-chain-analyzer.py analyze ./capture.pcap
  python diameter-error-chain-analyzer.py analyze ./capture.pcap --app-id 16777236
  python diameter-error-chain-analyzer.py analyze ./capture.pcap --frames-csv frames.csv
  python diameter-error-chain-analyzer.py extract ./capture.pcap errors.pcap
  python diameter-error-chain-analyzer.py extract ./capture.pcap errors.pcap --diameter-only
"""

import sys, os, struct, time, csv
from collections import defaultdict, Counter

# ── Constants ────────────────────────────────────────────────────
CMD_NAMES = {
    257: 'Capabilities-Exchange (CER/CEA)',
    258: 'Re-Auth (RAR/RAA)',
    265: 'Session-Termination (STR/STA)',
    271: 'Abort-Session (ASR/ASA)',
    272: 'Credit-Control (CCR/CCA)',
    274: 'Re-Auth (RAR/RAA)',
    275: 'Session-Termination (STR/STA)',
    280: 'Device-Watchdog (DWR/DWA)',
    282: 'Disconnect-Peer (DPR/DPA)',
    303: 'Diameter-EAP (DER/DEA)',
    309: 'User-Authorization (UAR/UAA)',
    316: 'Server-Assignment (SAR/SAA)',
    318: 'Authentication-Info (AIR/AIA)',
    324: 'Multimedia-Auth (MAR/MAA)',
}

# ⚠️ Subscription-Id-Type mapping — ADJUST PER NETWORK
# RFC 4006 (default): 0=IMSI, 4=MSISDN
# 3GPP IMS networks often: 0=E164, 1=IMSI
SUB_ID_TYPE_NAMES = {0: 'E164', 1: 'IMSI', 2: 'NAI', 3: 'PRIVATE', 4: 'MSISDN'}

# 3GPP NAI suffix patterns to strip from User-Name for clean IMSI
IMSI_NAI_SUFFIXES = ('@ims.mnc', '@nai.epc', '@wlan.mnc', '@3gppnetwork', '@mnc', '@mcc')

R_BIT, E_BIT = 0x80, 0x20
DIAMETER_HDR_LEN = 20

# AVP codes of interest
AVP_USER_NAME           = 1
AVP_SESSION_ID          = 263
AVP_ORIGIN_HOST         = 264
AVP_VENDOR_ID           = 266
AVP_RESULT_CODE         = 268
AVP_ERROR_MESSAGE       = 281
AVP_ORIGIN_REALM        = 296
AVP_EXPERIMENTAL_RESULT = 297
AVP_EXPERIMENTAL_RESULT_CODE = 298
AVP_SUBSCRIPTION_ID     = 443
AVP_SUB_ID_DATA         = 444
AVP_SUB_ID_TYPE         = 450

# ── Utilities ────────────────────────────────────────────────────
def align4(n: int) -> int:
    return (n + 3) & ~3


# ── Manual AVP Walk (fixes dpkt padding bug in RFC 3588 §4) ─────
def walk_avps(buf):
    """
    Walk an AVP buffer with correct 4-byte alignment per RFC 3588 §4.
    Yields dicts with: code, flags, len, vendor_flag, vendor_id, data.
    Use INSTEAD of dpkt.diameter.Diameter.avps (which is broken by padding).
    """
    offset = 0
    while offset < len(buf):
        b = buf[offset:]
        if len(b) < 8: break
        code = struct.unpack('!I', b[0:4])[0]
        flags = b[4]
        avp_len = (b[5] << 16) | (b[6] << 8) | b[7]
        if avp_len < 8 or avp_len > len(b): break
        vendor_flag = bool(flags & 0x80)
        d_off = 8
        vid = None
        if vendor_flag:
            if avp_len < 12: break
            vid = struct.unpack('!I', b[d_off:d_off+4])[0]
            d_off += 4
        data = b[d_off:d_off + avp_len - d_off]
        padded_len = ((avp_len + 3) // 4) * 4  # ⭐ KEY FIX
        yield {'code': code, 'flags': flags, 'len': avp_len,
               'vendor_flag': vendor_flag, 'vendor_id': vid, 'data': data}
        offset += padded_len


def parse_diameter_header(buf):
    """Parse Diameter message header. Returns dict or None."""
    if len(buf) < DIAMETER_HDR_LEN or buf[0] != 1: return None
    return {
        'v': 1,
        'len': (buf[1] << 16) | (buf[2] << 8) | buf[3],
        'flags': buf[4],
        'cmd': (buf[5] << 16) | (buf[6] << 8) | buf[7],
        'app_id': struct.unpack('!I', buf[8:12])[0],
        'hop_id': struct.unpack('!I', buf[12:16])[0],
        'end_id': struct.unpack('!I', buf[16:20])[0],
    }


def avp_str(d):
    try: return d['data'].decode('utf-8').rstrip('\x00')
    except: return d['data'].hex()

def avp_int(d):
    dd = d['data']
    return (struct.unpack('!I', dd)[0] if len(dd) == 4 else
            struct.unpack('!H', dd)[0] if len(dd) == 2 else
            dd[0] if len(dd) == 1 else None)

def get_avp(avp_list, code):
    """Return first AVP dict with given code, or None."""
    for a in avp_list:
        if a['code'] == code: return a
    return None


# ── Subscriber Extraction ───────────────────────────────────────
def extract_imsi_from_user_name(user_name):
    """
    Clean IMSI from User-Name AVP (3GPP NAI format).
    '001010000000001@ims.mnc001.mcc001.3gppnetwork.org' -> '001010000000001'
    """
    if not user_name: return ''
    lower = user_name.lower()
    for suffix in IMSI_NAI_SUFFIXES:
        idx = lower.find(suffix)
        if idx >= 0: return user_name[:idx]
    stripped = user_name.strip()
    if stripped.isdigit() and len(stripped) == 15: return stripped
    return user_name


def guess_sub_id_type(value, sub_id_types):
    """
    Heuristic: guess Sub-ID-Type int from value when no type AVP present.
    sub_id_types: the active SUB_ID_TYPE_NAMES dict (network-dependent).
    Returns type int or None.
    """
    if not value: return None
    v = value.strip()
    # E.164 MSISDN: + followed by digits -> use whichever name is MSISDN/E164
    if v.startswith('+') and v[1:].isdigit():
        for tid, tname in sub_id_types.items():
            if tname in ('MSISDN', 'E164'):
                return tid
    # 15-digit numeric IMSI
    if v.isdigit() and len(v) == 15:
        for tid, tname in sub_id_types.items():
            if tname == 'IMSI':
                return tid
    # SIP URI / NAI
    if v.startswith('sip:') or v.startswith('sips:') or '@' in v:
        for tid, tname in sub_id_types.items():
            if tname in ('SIP-URI', 'NAI'):
                return tid
    return None


def build_subscriber(avp_list, sub_id_types=None):
    """
    Extract subscriber info from parsed AVP list.
    sub_id_types: network-dependent SUB_ID_TYPE_NAMES dict.
    Returns (subscriber_summary, imsi, msisdn, user_name_raw, error_message).
    Priority: Subscription-Id > User-Name. IMSI/MSISDN in separate fields.
    """
    if sub_id_types is None:
        sub_id_types = {0: 'E164', 1: 'IMSI', 2: 'NAI', 3: 'PRIVATE', 4: 'MSISDN'}
    imsi = ''
    msisdn = ''
    parts = []

    for a in avp_list:
        if a['code'] == AVP_SUBSCRIPTION_ID:
            id_type, id_data = None, None
            for inner in walk_avps(a['data']):
                if inner['code'] == AVP_SUB_ID_TYPE:
                    id_type = avp_int(inner)
                elif inner['code'] == AVP_SUB_ID_DATA:
                    id_data = avp_str(inner)
            if not id_data:
                continue
            id_data = id_data.strip()

            # Determine type (use heuristic for unknown types)
            if id_type is None or id_type not in sub_id_types:
                guessed = guess_sub_id_type(id_data, sub_id_types)
                if guessed is not None:
                    id_type = guessed

            type_name = sub_id_types.get(id_type, f'type-{id_type}') if id_type is not None else 'unknown'

            # Key off NAME not hardcoded int (supports both type mappings)
            if type_name == 'IMSI':
                imsi = id_data
            elif type_name in ('MSISDN', 'E164'):
                msisdn = id_data

            parts.append(f'{type_name}: {id_data}')

    # Fallback: User-Name for IMSI
    raw_user_name = ''
    user_name_avp = get_avp(avp_list, AVP_USER_NAME)
    if user_name_avp:
        raw_user_name = avp_str(user_name_avp)
    extracted_imsi = extract_imsi_from_user_name(raw_user_name)
    if not imsi and extracted_imsi:
        imsi = extracted_imsi

    if not parts and raw_user_name:
        parts.append(f'User-Name: {extracted_imsi}')

    # Error-Message AVP
    error_msg = ''
    em_avp = get_avp(avp_list, AVP_ERROR_MESSAGE)
    if em_avp:
        error_msg = avp_str(em_avp)

    return ', '.join(parts), imsi, msisdn, raw_user_name, error_msg


# ── Frame Builder ───────────────────────────────────────────────
def frame_from_msg_bytes(msg_bytes, src, dst, frame_num, sub_id_types=None):
    """Build a frame dict from raw Diameter message bytes."""
    hdr = parse_diameter_header(msg_bytes)
    if not hdr:
        return None
    avp_buf = msg_bytes[DIAMETER_HDR_LEN:hdr['len']]
    avp_list = list(walk_avps(avp_buf))

    rc = avp_int(get_avp(avp_list, AVP_RESULT_CODE))
    rc_int = rc if rc is not None else 0

    sub_summary, imsi, msisdn, raw_un, err_msg = build_subscriber(avp_list, sub_id_types)

    return {
        'frame': frame_num, 'src': src, 'dst': dst,
        'cmd_code': hdr['cmd'],
        'cmd_name': CMD_NAMES.get(hdr['cmd'], f'cmd-{hdr["cmd"]}'),
        'is_request': bool(hdr['flags'] & R_BIT),
        'is_error_flag': bool(hdr['flags'] & E_BIT),
        'flags_hex': f'0x{hdr["flags"]:02x}',
        'hopbyhopid': f'0x{hdr["hop_id"]:08x}',
        'endtoendid': f'0x{hdr["end_id"]:08x}',
        'application_id': str(hdr['app_id']),
        'session_id': avp_str(get_avp(avp_list, AVP_SESSION_ID)) if get_avp(avp_list, AVP_SESSION_ID) else '',
        'origin_host': avp_str(get_avp(avp_list, AVP_ORIGIN_HOST)) if get_avp(avp_list, AVP_ORIGIN_HOST) else '',
        'origin_realm': avp_str(get_avp(avp_list, AVP_ORIGIN_REALM)) if get_avp(avp_list, AVP_ORIGIN_REALM) else '',
        'result_code_raw': '' if rc_int == 0 else str(rc_int),
        'result_code': rc_int,
        'subscriber': sub_summary, 'imsi': imsi, 'msisdn': msisdn,
        'user_name_raw': raw_un, 'error_message': err_msg,
        'raw': msg_bytes,
    }


# ── SCTP Extraction ─────────────────────────────────────────────
def extract_diameter(pkt_buf, frame_num, reassembler):
    """
    Extract Diameter messages from a raw pcap frame.
    Handles VLAN tags (0x8100), IPv4, IPv6, SCTP fragmentation.
    """
    results = []
    buf = pkt_buf
    if len(buf) < 14:
        return results

    # Link layer — handle VLAN tags
    eth_type = struct.unpack('!H', buf[12:14])[0]
    off = 14
    while eth_type in (0x8100, 0x88a8):
        if len(buf) < off + 4:
            return results
        eth_type = struct.unpack('!H', buf[off+2:off+4])[0]
        off += 4
    if eth_type not in (0x0800, 0x86DD):
        return results

    # Network layer
    if eth_type == 0x0800:  # IPv4
        if len(buf) < off + 20:
            return results
        ihl = (buf[off] & 0x0F) * 4
        if ihl < 20:
            return results
        ip_len = struct.unpack('!H', buf[off+2:off+4])[0]
        ip_proto = buf[off + 9]
        src = '.'.join(str(b) for b in buf[off+12:off+16])
        dst = '.'.join(str(b) for b in buf[off+16:off+20])
        p_start = off + ihl
        p_len = min(ip_len - ihl, len(buf) - p_start)
    else:  # IPv6
        if len(buf) < off + 40:
            return results
        ip_proto = buf[off + 6]  # next header
        p_len = struct.unpack('!H', buf[off+4:off+6])[0]
        src = ':'.join(f'{buf[off+i]:02x}{buf[off+i+1]:02x}' for i in range(8, 24, 2))
        dst = ':'.join(f'{buf[off+i]:02x}{buf[off+i+1]:02x}' for i in range(24, 40, 2))
        p_start = off + 40

    if ip_proto != 132 or p_len < 12:
        return results  # Not SCTP
    sctp = buf[p_start:p_start + p_len]

    # Walk SCTP chunks — start at +12 (past 12-byte common header), NOT 0!
    co = 12
    while co + 4 <= len(sctp):
        ct, cf = sctp[co], sctp[co+1]
        cl = struct.unpack('!H', sctp[co+2:co+4])[0]
        if cl < 4:
            break
        if ct == 0 and cl >= 20:  # DATA chunk
            ppid = struct.unpack('!I', sctp[co+12:co+16])[0]
            if ppid in (46, 57):
                stream = struct.unpack('!H', sctp[co+4:co+6])[0]
                ds, de = co + 16, min(co + cl, len(sctp))
                for complete_bytes, fn in reassembler.feed(
                    src, dst, stream, cf, ppid, sctp[ds:de], frame_num
                ):
                    if len(complete_bytes) >= 20 and complete_bytes[0] == 1:
                        results.append((complete_bytes, src, dst, fn))
        co += align4(cl)

    return results


class SCTPReassembler:
    """Reassembles fragmented SCTP DATA chunks using B/E bits (RFC 4960 §3.3.1)."""
    def __init__(self):
        self._fragments = {}
    def feed(self, src, dst, stream, flags, ppid, payload, fn):
        u = bool(flags & 0x04)
        b = bool(flags & 0x02)
        e = bool(flags & 0x01)
        key = (src, dst, stream)
        if u or (b and e):
            yield (payload, fn)
        elif b and not e:
            self._fragments[key] = {'buf': bytearray(payload), 'fn': fn}
        elif not b and not e:
            self._fragments.setdefault(key, {'buf': bytearray(), 'fn': fn})['buf'].extend(payload)
        elif not b and e:
            if key in self._fragments:
                self._fragments[key]['buf'].extend(payload)
                yield (bytes(self._fragments.pop(key)['buf']), fn)
            else:
                yield (payload, fn)


# ── PCAP Reader ─────────────────────────────────────────────────
def read_pcap(path, max_pkts=0, app_id=0, sub_id_types=None):
    import dpkt
    r = SCTPReassembler()
    frames = []
    with open(path, 'rb') as f:
        magic = f.read(4)
        f.seek(0)
        if magic[:4] == b'\x0a\x0d\x0d\x0a':
            reader = dpkt.pcapng.Reader(f)
        else:
            reader = dpkt.pcap.Reader(f)

        for fn, (ts, buf) in enumerate(reader, 1):
            if max_pkts and fn > max_pkts:
                break
            for msg_bytes, src, dst, fn2 in extract_diameter(buf, fn, r):
                hdr = parse_diameter_header(msg_bytes)
                if app_id and hdr and hdr['app_id'] != app_id:
                    continue
                f = frame_from_msg_bytes(msg_bytes, src, dst, fn2, sub_id_types)
                if f:
                    f['ts'] = ts  # capture timestamp for pcap extraction
                    frames.append(f)
    return frames


# ── Request↔Response Correlation ────────────────────────────────
def correlate_pairs(frames):
    reqs = defaultdict(list)
    for f in frames:
        if f['is_request']:
            reqs[f['endtoendid']].append(f)
    used, pairs = set(), []
    for f in frames:
        if not f['is_request']:
            candidates = [r for r in reqs[f['endtoendid']] if r['frame'] < f['frame']]
            if candidates:
                pairs.append({'request': max(candidates, key=lambda x: x['frame']), 'response': f})
                used.add(f['frame'])
    orphans = [f for f in frames if not f['is_request'] and f['frame'] not in used]
    return pairs, orphans


def find_error_chains(pairs):
    chains = []
    for p in pairs:
        rq, rp = p['request'], p['response']
        if not (rp['is_error_flag'] or rp['result_code'] >= 3001):
            continue
        chains.append(dict(
            result_code=rp['result_code'],
            result_code_raw=rp['result_code_raw'],
            cmd_code=rq['cmd_code'], cmd_name=rq['cmd_name'],
            session_id=rq['session_id'],
            subscriber=rq.get('subscriber', ''),
            imsi=rq.get('imsi', ''),
            msisdn=rq.get('msisdn', ''),
            error_message=rp.get('error_message', ''),
            origin_host=rq['origin_host'], origin_realm=rq['origin_realm'],
            request_frame=rq['frame'], response_frame=rp['frame'],
            src=rq['src'], dst=rq['dst'],
            is_error_flag=rp['is_error_flag'],
            is_rc_error=rp['result_code'] >= 3001,
            endtoendid=rq['endtoendid'], application_id=rq['application_id'],
        ))
    return chains


# ── Reporting ───────────────────────────────────────────────────
COL = '-' * 70

def print_report(chains, pairs_total, frames_total, orphans_total, time_s):
    print(f"""
{'='*70}
 DIAMETER ERROR CHAIN ANALYSIS (dpkt)
{'='*70}
 Processed in:        {time_s:.1f}s
 Total diameter pkts: {frames_total}
 Request-response:    {pairs_total}
 Orphan responses:    {orphans_total}
 Error chains:        {len(chains)}
{'='*70}
""")
    if not chains:
        print(" ✓ No error chains detected.")
        return

    for i, c in enumerate(chains, 1):
        if c['result_code'] >= 5000:
            rc_label = '3GPP Permanent Failure'
        elif c['result_code'] >= 4000:
            rc_label = 'Transient Failure'
        elif c['result_code'] >= 3000:
            rc_label = 'Protocol Error'
        elif c['result_code'] == 0:
            rc_label = '(no Result-Code AVP)'
        else:
            rc_label = f'status={c["result_code"]}'

        print(f"""{COL}
  Error #{i}
 {'_'*30}
  Command:       {c['cmd_name']} (code {c['cmd_code']})
  Result-Code:   {c['result_code']} -- {rc_label}
  E-bit (flags): {'YES' if c['is_error_flag'] else 'NO'}
  RC error:      {'YES' if c['is_rc_error'] else 'NO'}""")
        if c.get('imsi'):
            print(f"  IMSI:          {c['imsi']}")
        if c.get('msisdn'):
            print(f"  MSISDN:        {c['msisdn']}")
        if c.get('error_message'):
            print(f"  Error-Msg:     {c['error_message']}")
        print(f"""  Subscriber:    {c['subscriber'] or '(none)'}
  Origin-Host:   {c['origin_host']}
  Origin-Realm:  {c['origin_realm']}
  Session-Id:    {c['session_id']}
  App-Id:        {c['application_id']}
  End-to-End:    {c['endtoendid']}
  Path:          {c['src']} -> {c['dst']}
  Frames:        Req #{c['request_frame']} -> Resp #{c['response_frame']}
""")

    print(f"{'='*70}\n ERROR CODE SUMMARY")
    for rc, count in Counter(c['result_code'] for c in chains).most_common():
        print(f"  {rc:<12} {count}")

    print(f"\n{'-'*70}\n BY COMMAND")
    for cmd, count in Counter(c['cmd_name'] for c in chains).most_common():
        print(f"  {cmd:<44} {count}")

    subs = [c['subscriber'] for c in chains if c['subscriber']]
    if subs:
        print(f"\n{'-'*70}\n SUBSCRIBERS WITH ERRORS")
        for s, count in Counter(subs).most_common():
            print(f"  {s:<50} {count}")
        imsis = [c['imsi'] for c in chains if c.get('imsi')]
        if imsis:
            print("\n    IMSIs:")
            for imsi, count in Counter(imsis).most_common():
                print(f"  {imsi:<50} {count}")
        msisdns = [c['msisdn'] for c in chains if c.get('msisdn')]
        if msisdns:
            print("\n    MSISDNs:")
            for msisdn, count in Counter(msisdns).most_common():
                print(f"  {msisdn:<50} {count}")

    flag_only = sum(1 for c in chains if c['is_error_flag'] and not c['is_rc_error'])
    rc_only = sum(1 for c in chains if not c['is_error_flag'] and c['is_rc_error'])
    both = sum(1 for c in chains if c['is_error_flag'] and c['is_rc_error'])
    print(f"\n{'-'*70}\n ERROR DETECTION METHOD")
    print(f"  E-bit flag only: {flag_only}\n  Result-Code only: {rc_only}\n  Both:              {both}")


# ── CSV Export ──────────────────────────────────────────────────
def export_frames_csv(frames, path):
    fieldnames = [
        'frame', 'src', 'dst', 'cmd_code', 'cmd_name', 'flags_hex',
        'is_request', 'is_error_flag', 'hopbyhopid', 'endtoendid',
        'application_id', 'session_id', 'origin_host', 'origin_realm',
        'result_code', 'subscriber', 'imsi', 'msisdn', 'error_message',
    ]
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for frame in frames:
            w.writerow({k: frame.get(k, '') for k in fieldnames})
    print(f"[✓] Frames CSV: {path} ({len(frames)} rows)")

def export_error_csv(chains, path):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow([
            'ReqFrame', 'RespFrame', 'CmdCode', 'CmdName',
            'ResultCode', 'Ebit', 'SessionId', 'Subscriber',
            'IMSI', 'MSISDN', 'ErrorMessage',
            'OriginHost', 'EndToEndId', 'Src', 'Dst',
        ])
        for c in chains:
            w.writerow([
                c['request_frame'], c['response_frame'],
                c['cmd_code'], c['cmd_name'],
                c['result_code'], c['is_error_flag'],
                c['session_id'], c['subscriber'],
                c.get('imsi', ''), c.get('msisdn', ''), c.get('error_message', ''),
                c['origin_host'], c['endtoendid'], c['src'], c['dst'],
            ])
    print(f"[✓] Error CSV: {path}")

# ── Frame-by-Number Extraction ──────────────────────────────────

def extract_frames_by_number(pcap_path, frame_nums, output_path, diameter_only=False):
    """
    Copy frames by frame number from source pcap.

    If diameter_only=True, re-verifies each frame actually contains
    at least one parseable Diameter message before writing it, using
    the same extract_diameter() parser as the analyze pass.

    Writes raw Ethernet/SCTP frames as-is (no IP/UDP reformatting).
    """
    import dpkt
    from dpkt.pcap import Reader as PcapReader
    r = SCTPReassembler()
    selected = set(frame_nums)
    written = 0
    with open(pcap_path, 'rb') as f:
        reader = PcapReader(f)
        writer = None
        for fn, (ts, buf) in enumerate(reader, 1):
            if fn not in selected:
                continue
            if diameter_only:
                has_dia = False
                for _ in extract_diameter(buf, fn, r):
                    has_dia = True
                    break
                if not has_dia:
                    continue
            if writer is None:
                writer = dpkt.pcap.Writer(open(output_path, 'wb'))
            writer.writepkt(buf, ts)
            written += 1
        if writer:
            writer.close()
    print(f"[✓] Extracted {written} frames → {output_path}")
    return written


# ── CLI ─────────────────────────────────────────────────────────
def main():
    import argparse
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest='command', required=True)

    a = sp.add_parser('analyze')
    a.add_argument('pcap')
    a.add_argument('--app-id', type=int, default=0, help='Filter to Application-ID')
    a.add_argument('--max-pkts', type=int, default=0)
    a.add_argument('--csv', help='Export error chains to CSV')
    a.add_argument('--frames-csv', help='Export all parsed frames to CSV')
    a.add_argument('--frame-numbers', help='Export error chain frame numbers to text file')

    e = sp.add_parser('extract')
    e.add_argument('pcap')
    e.add_argument('output_pcap')
    e.add_argument('--app-id', type=int, default=0)
    e.add_argument('--diameter-only', action='store_true',
                   help='Re-verify each frame contains Diameter; skip SCTP-only frames')
    e.add_argument('--max-pkts', type=int, default=0)
    e.add_argument('--csv', help='Export error chains to CSV')
    e.add_argument('--frames-csv', help='Export all parsed frames to CSV')
    e.add_argument('--frame-numbers', help='Export error chain frame numbers to text file')

    args = p.parse_args()
    t0 = time.time()

    frames = read_pcap(args.pcap, args.max_pkts, args.app_id, SUB_ID_TYPE_NAMES)
    ts = time.time() - t0
    print(f"[*] {len(frames)} diameter messages in {ts:.1f}s")

    nr = sum(1 for f in frames if f['is_request'])
    ne = sum(1 for f in frames if not f['is_request'] and f['is_error_flag'])
    print(f"[*] Requests: {nr}  Responses: {len(frames)-nr}  E-bit set: {ne}")

    if nr == 0:
        print("[!] 0 requests -- check SCTP chunk offset (+12) and AVP padding.")
        return

    pairs, orphans = correlate_pairs(frames)
    chains = find_error_chains(pairs)
    total_time = time.time() - t0
    print_report(chains, len(pairs), len(frames), len(orphans), total_time)

    if args.frames_csv:
        export_frames_csv(frames, args.frames_csv)
    if args.csv:
        export_error_csv(chains, args.csv)
    if args.frame_numbers:
        with open(args.frame_numbers, 'w') as f:
            for c in chains:
                f.write(f"{c['request_frame']}\n{c['response_frame']}\n")
        print(f"[✓] Frame numbers: {args.frame_numbers}")

    if args.command == 'extract' and chains:
        nums = sorted(set(c['request_frame'] for c in chains) |
                      set(c['response_frame'] for c in chains))
        written = extract_frames_by_number(args.pcap, nums, args.output_pcap,
                                        diameter_only=args.diameter_only)
        if written == 0:
            import subprocess
            result = subprocess.run(
                ['editcap', '-r', os.path.abspath(args.pcap),
                 os.path.abspath(args.output_pcap)] + [str(n) for n in nums],
                capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[✓] editcap: {len(nums)} frames -> {args.output_pcap}")
            else:
                print(f"[!] editcap failed: {result.stderr}")


if __name__ == '__main__':
    main()
