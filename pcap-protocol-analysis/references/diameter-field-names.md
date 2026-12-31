# Diameter Field Names — WARNING: Three Different Name Systems

There are THREE different naming systems for Diameter fields, and they **do NOT match** each other:

1. **DPKT** — `dpkt.diameter.Diameter` attributes (binary parser)
2. **pyshark** — attribute names from `-T json -j diameter` JSON keys
3. **tshark `-e`** — flat field names from `-G fields`

**Always verify with the diagnostic script before hardcoding.**

## System 1: dpkt.diameter (RECOMMENDED for performance)

| Concept | dpkt Access Pattern |
|---|---|
| Version | `dia.v` (int, always 1) |
| Command Code | `dia.cmd` (int) |
| Request flag | `dia.request_flag` (property, bool) |
| Error flag | `dia.error_flag` (property, bool) |
| App ID | `dia.app_id` (int) |
| Hop-by-Hop ID | `dia.hop_id` (int) |
| End-to-End ID | `dia.end_id` (int) |
| All AVPs | `dia.avps` (list of `AVP` objects) |
| AVP code | `avp.code` (int) |
| AVP data (raw) | `avp.data` (bytes) |
| AVP length | `avp.len` (int) |
| AVP vendor ID | `avp.vendor` (int, only if V-bit set) |
| AVP vendor flag | `avp.vendor_flag` (property, bool) |
| AVP mandatory flag | `avp.mandatory_flag` (property, bool) |

AVP data must be decoded manually:
- **String AVPs**: `avp.data.decode('utf-8').rstrip('\x00')`
- **4-byte Int AVPs**: `struct.unpack('!I', avp.data)[0]`
- **Grouped AVPs**: recurse — call `AVP(data)` on the inner data

## System 2: pyshark (attribute names from JSON keys)

These are ACCESSED via `getattr(dia, name)`. Key behaviors:

| Concept | pyshark attribute | Notes |
|---|---|---|
| Request flag | **`flags`** (raw hex, e.g. `'0x40'`) | NO `flags_request` attribute exists! Parse bits: `int(dia.flags, 16) & 0x80` |
| Error flag | **`flags`** (same raw hex) | Parse: `int(dia.flags, 16) & 0x20` |
| Command code | `cmd.code` | Dotted attribute (gets special pyshark handling) |
| Hop-by-Hop | `hopbyhopid` | Run-together, `0x` prefix |
| End-to-End | `endtoendid` | Run-together, `0x` prefix |
| Answer frame | **Not available** | answer_in/answer_to not exposed |
| Parsed AVPs | `avp_tree` (list of Layer objects) | Each has hyphenated `field_names` |
| Session-Id | `avp_tree[i]` → `.Session-Id` | Hyphenated, not underscore |
| Origin-Host | `avp_tree[i]` → `.Origin-Host` | Hyphenated, not underscore |
| Origin-Realm | `avp_tree[i]` → `.Origin-Realm` | Hyphenated, not underscore |
| Result-Code | `avp_tree[i]` → `.Result-Code` | Hyphenated, not underscore |
| Subscription-Id | `avp_tree[i]` → `.Subscription-Id` | Grouped, inner AVPs in `.Subscription-Id_tree` |
| User-Name | `avp_tree[i]` → `.User-Name` | Hyphenated |
| Application-ID | `applicationId` | CamelCase |

To access AVPs from avp_tree:
```python
for avp_layer in dia.avp_tree:
    for fn in avp_layer.field_names:
        if fn == 'Result-Code':
            rc = getattr(avp_layer, fn)
        elif fn == 'Origin-Host':
            origin_host = getattr(avp_layer, 'Origin-Host', '')
```

Note: `cmd.code` is a dotted attribute in pyshark. This is accessed as `dia.cmd.code`, not `dia.cmd_code`. Dotted attributes like this are automatically resolved by pyshark's `__getattr__`.

## System 3: tshark `-e` fields (flat)

Discovered via `tshark -G fields | grep '^diameter\.'`. Common names:

| Concept | `-e` field | Stability |
|---|---|---|
| Command Code | `diameter.cmd.code` | Very stable |
| Request flag | `diameter.flags.request` | Very stable |
| Error flag | `diameter.flags.error` | Very stable |
| Hop-by-Hop | `diameter.hopbyhopid` or `diameter.hop_by_hop` | **Varies by version** |
| End-to-End | `diameter.endtoendid` or `diameter.end_to_end` | **Varies by version** |
| Answer frame | `diameter.answer_in` | Very stable (tshark-generated, NOT an AVP) |
| Session-Id | `diameter.session_id` or `diameter.session.id` | Varies |
| Result-Code | `diameter.result_code` or `diameter.result.code` | Varies |
| Origin-Host | `diameter.origin_host` or `diameter.origin.host` | Varies |
| Origin-Realm | `diameter.origin_realm` or `diameter.origin.realm` | Varies |
| Subscription-Id-Type | `diameter.subscription_id_type` | Many versions don't have this as -e |
| Subscription-Id-Data | `diameter.subscription_id_data` | Many versions don't have this as -e |

## Critical: tshark `-e` AVP Fields Often Don't Exist

In many tshark versions, `diameter.origin_host`, `diameter.result_code`, `diameter.session_id`, `diameter.subscription_id_type`, `diameter.subscription_id_data`, etc. are **NOT available** as `-e` field targets. Instead, only `diameter.avp` (raw hex) appears. 

**If they don't exist as `-e` fields, DON'T try to parse the hex manually** — this is fragile, version-dependent, and the AVP blobs are often split across multiple `diameter.avp` entries. Instead:

1. **Use dpkt** (fast, recommended) — it parses the binary AVP chain correctly
2. **Use pyshark** (slower but works) — it accesses the JSON tree instead

## Context: Cx/Sh Interface Specifics

On 3GPP interfaces like Cx (IMS), the subscriber identifier often appears as:

- **User-Name AVP** (code 1) — carries the IMSI as a full SIP URI or plain string
- **Subscription-Id** (AVP 443, grouped) — wraps type (450) + data (444) where: 0 = END_USER_IMSI, 5 = MSISDN/E.164

In practice, Cx/Sh traffic uses `User-Name` more often than `Subscription-Id`.

## Commands

| Code | Name |
|---|---|
| 257 | Capabilities-Exchange (CER/CEA) |
| 265 | Session-Termination (STR/STA) |
| 271 | Abort-Session (ASR/ASA) |
| 274 | Re-Auth (RAR/RAA) |
| 280 | Capabilities-Exchange (CER/CEA) |
| 282 | Device-Watchdog (DWR/DWA) |
| 300 | User-Authorization (UAR/UAA) |
| 316 | Server-Assignment (SAR/SAA) |
| 318 | Authentication-Info (AIR/AIA) |
| 324 | Multimedia-Auth (MAR/MAA) |
