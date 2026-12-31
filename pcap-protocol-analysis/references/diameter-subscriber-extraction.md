# Diameter Subscriber Extraction (IMSI / MSISDN / SIP-URI)

## The Problem

Diameter error chain analysis needs subscriber identity attached to each error.
Subscriber info can appear in multiple AVPs with different semantics:

| AVP | Code | Where used |
|---|---|---|
| User-Name | 1 | 3GPP networks: IMSI in NAI format (`00101@ims.mnc...`) |
| Subscription-Id | 443 (Grouped) | RFC 4006 Credit-Control; contains Sub-ID-Type + Sub-ID-Data |
| Subscription-Id-Type | 450 | Type enum — see mapping below |
| Subscription-Id-Data | 444 | The actual identifier value |

**Critical**: Responses often **do not echo back** subscriber AVPs. Always extract
from the **request** and attach to the paired response.

## ⚠️ Subscription-Id-Type Mapping is Network-Dependent

RFC 4006 §8.49 defines the official mapping, but **real 3GPP networks (IMS Cx/Sh/Rx)
commonly invert types 0 and 1**:

| Type | RFC 4006 Official | Observed in some 3GPP IMS networks |
|---|---|---|
| 0 | END_USER_IMSI | **END_USER_E164** (MSISDN) |
| 1 | END_USER_SIP_URI | **END_USER_IMSI** |
| 2 | END_USER_NAI | END_USER_NAI |
| 3 | END_USER_PRIVATE | END_USER_PRIVATE |
| 4 | END_USER_MSISDN | END_USER_MSISDN (rare in IMS) |

**Always check your first 5 frames** before assuming the mapping. Use counter
output to see the raw type distribution:

```
Subscription-Id Type Distribution:
    0    (E164)     48231
    1    (IMSI)     48231
```

Define the mapping as a **configurable constant** at the top of your script:

```python
# RFC 4006 mapping (0=IMSI, 4=MSISDN):
SUB_ID_TYPES = {0: 'IMSI', 1: 'SIP-URI', 2: 'NAI', 3: 'PRIVATE', 4: 'MSISDN'}

# Inverted mapping (0=E164, 1=IMSI) — common in some 3GPP IMS nets:
SUB_ID_TYPES = {0: 'E164', 1: 'IMSI', 2: 'NAI', 3: 'PRIVATE', 4: 'MSISDN'}
```

The IMSI/MSISDN extraction checks should key off **type name** (via dict lookup)
rather than hardcoded integers, so switching the mapping works automatically:

```python
type_name = SUB_ID_TYPES.get(type_int, f'type-{type_int}')
if type_name == 'IMSI':
    imsi = sv
elif type_name in ('MSISDN', 'E164'):
    msisdn = sv
```

## User-Name AVP and IMSI in NAI Format

In 3GPP IMS networks (Cx/Dx/Sh interfaces), the `User-Name` AVP (code 1)
carries the IMSI in NAI format:

```
001010000000001@ims.mnc001.mcc001.3gppnetwork.org
```

To extract the clean IMSI, strip at the first known 3GPP NAI suffix:

```python
IMSI_NAI_SUFFIXES = (
    '@ims.mnc', '@nai.epc', '@wlan.mnc', '@3gppnetwork', '@mnc', '@mcc',
)

def extract_imsi_from_user_name(user_name):
    if not user_name:
        return ''
    lower = user_name.lower()
    for suffix in IMSI_NAI_SUFFIXES:
        idx = lower.find(suffix)
        if idx >= 0:
            return user_name[:idx]
    stripped = user_name.strip()
    if stripped.isdigit() and len(stripped) == 15:
        return stripped
    return user_name
```

## Heuristic Type Guessing (Network-Aware)

When a Subscription-Id lacks a type sub-AVP, guess from value pattern.
**Must match your network's type mapping** — the same value pattern resolves
to different type integers depending on the mapping:

| Value Pattern | RFC 4006 guess | Inverted guess |
|---|---|---|
| `+1...` (E.164) | 4 (MSISDN) | 0 (E164) |
| 15-digit numeric | 0 (IMSI) | 1 (IMSI) |
| `sip:` / `@` | 1 (SIP-URI) | 2 (NAI) |

Best practice: use a generic `guess_sub_id_type(value, sub_id_types)` that
looks up the correct integer from the active SUB_ID_TYPES dict by name.

## Error-Message AVP (code 281)

Present on some error responses. Contains human-readable diagnostic text (UTF-8).
**Not every error has one** — always check for presence before display.

```python
AVP_ERROR_MESSAGE = 281

# When walking AVPs:
elif code == AVP_ERROR_MESSAGE:
    avps['Error-Message'] = avp_str(avp)

# Include in error chain output:
if c.get('error_message'):
    print(f"  Error-Msg:     {c['error_message']}")
```

## Subscription-Id Type Distribution Counter

Track what types appear in your network to detect mapping issues:

```python
# In Counters:
self.sub_id_type_counts = Counter()

# In extract_avps, after parsing an inner Subscription-Id:
if inner['type'] is not None:
    try:
        type_val = int(inner['type'])
        counters.sub_id_type_counts[type_val] += 1
    except (ValueError, TypeError):
        pass

# In counters report:
if self.sub_id_type_counts:
    for tid, count in sorted(self.sub_id_type_counts.items()):
        tname = SUB_ID_TYPES.get(int(tid), f'type-{tid}')
        print(f"    {tid:<4} ({tname:<10}) {count}")
```
