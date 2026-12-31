# Collector build notes — Phase 0–2 (2026-08-06/07)

Detail behind the SKILL.md patterns, from building the Go collector for the
SNMP-AGG project. Commands are repo-relative (e.g. `<repo>/`).

## Synthetic agent (`cmd/synthetic-agent`)

Deterministic counters via time-based scenario functions; every run is
repeatable for a seed + scenario. Interfaces: iface 1 `enp6s18` base
100 Mb/s in / 60 Mb/s out, iface 2 `if2` 125/75, iface 3 `if3` 150/90.

```
synthetic-agent --port 1161 --scenario steady --control 127.0.0.1:9090
```

Control API (localhost only) — injects faults a real snmpd cannot fake:

| Endpoint | Body | Effect |
|---|---|---|
| `/scenario` | `{"name":"spike"}` | switch rate function live |
| `/drop-next` | `{"count":3}` | silently drop next N requests (client sees timeout) |
| `/delay-next` | `{"count":5,"ms":1500}` | delay next N responses |
| `/reboot` | — | zero counters + reset sysUpTime (device_reboot) |
| `/reset-counters` | `{"ifindex":1}` | zero one interface's counters, bump discontinuity (counter_reset, no reboot) |
| `/renumber` | — | swap ifIndex mapping (identity reconciliation tests) |
| `/down` `/up` | `{"ifindex":1}` | toggle oper status |

Scenarios: `steady, sinusoidal, spike, levelshift, reboot, downup, reset, rollover, everything`.

## Spike harness (`cmd/spike`)

Polls one target at 1 s absolute deadlines, computes rates, re-verifies them
offline against an independent delta pass, injects scenarios, emits JSON report.

```
spike --target 127.0.0.1:1161 --community test --seconds 75 \
      --inject "20s:drop:3,35s:reset,50s:reboot" \
      --control http://127.0.0.1:9090 --out .local/spike-report-synth.json
```

Exit gates (all must pass):
1. steady-state p99 deadline lateness < gate (250 ms default)
2. rate matches independent counter delta (>0.1 % tolerance), recomputed offline
3. each injected fault produces its expected quality state in its time window
4. rate plausibility vs known synthetic base (median ≈ 100 Mb/s)

Measured evidence (passing run): quality counts `{counter_reset:1, device_reboot:1,
good:69, timeout:3, warming_up:1}`; independent delta 68/68 comparisons, 0
mismatches; median in-rate **100 020 665 b/s vs 100 000 000 configured**
(0.02 % — float counter accumulation + true elapsed time).

### Gate incident (why the plausibility gate exists)

First spike run: the leading-dot bug (gosnmp response names) zeroed every
counter. Result: `quality map[good:66 timeout:3 warming_up:1]`, **independent
delta gate PASSED 68/68** (all zeros "match" an offline recompute of zeros),
rate-plausibility gate FAILED (median 0 b/s vs 100 Mb/s). Only the
ground-truth gate caught the silent failure. Sequence of diagnosis:
1. `/state` control endpoint showed real counters on the agent → agent fine.
2. Spike samples showed `in=0 uptime=0` from seq 1 with `err == nil` →
   response parsed but values never matched.
3. Hexdump of a raw GET response was byte-perfect → decoder fine, lookup
   broken. The response `Variables[].Name` lacks the leading dot.

Also observed: `seq 22-24 timeout` with `late=3003/2004/1004` draining 1 s
per poll afterward — absolute-deadline catch-up, correct; the lateness gate
must exclude that drain window (see SKILL.md).

## WS stream implementation notes (`internal/api`)

- Hub implements `collector.Sink`: `Emit()` appends to the ring registry AND
  broadcasts `WSSample` to subscribed clients. One broadcast path, no second queue.
- Slow-client isolation: bounded send channel (512); overflow → close + unregister.
  Client reconnects and replays via sequence numbers — never block collection.
- Client frames: `subscribe` (replaces the set), `snapshot` (window query →
  `WSSnapshot`), `replay` (after_sequence → `WSSnapshot` or
  `error: buffer_rotated` when the ring rotated past the request), `ping` → `pong`.
- Health broadcast 1/s. Ring capacity default 900 samples (15 min @ 1 s).

## `.stg` (SNMP Traffic Grapher) research

- Format: **NOT a Delphi TWriter stream** (no `TPF0` filer signature) — it's a
  raw Pascal-style record: 1-byte length-prefixed strings (some with trailing
  `\0`, some without) + 4-byte LE signed ints, with `0x00` padding runs between
  odd-sized fields. No public specification exists; file-type registries only
  call it "SNMP traffic grapher network graphic file".
- Record layout (validated 2026-08-07 against STG's shipped 153-byte template):
  1. `str` in_oid `1.3.6.1.2.1.2.2.1.10.x` (ifInOctets, tail = ifIndex)
  2. `str` out_oid `1.3.6.1.2.1.2.2.1.16.x` (ifOutOctets)
  3. `i32` poll_interval_ms (3000 in template)
  4. `i32` graph_window_ms (2000, inferred)
  5. `str` community
  6. `str` host
  7. cosmetics: int 64, csv export name (e.g. `untitled.csv`), ints 10/1,
     then −803/362/−270/576/3 (TColor-ish line colors / geometry, unconfirmed)
- STG has NO port field (assumes UDP/161, RFC 3417) and tracks 32-bit
  ifIn/ifOutOctets — the collector polls 64-bit ifHC* hardcoded, so conversion
  only needs the OID tail ifIndex. STG stores no ifName → stable_key must be
  synthesized (`if<index>`) or filled in after import.
- Working converter + tests: `<workspace>/stg-converter/` (stg2json.py,
  test_stg2json.py, dump_stg.py) — outside the repo on purpose (parallel-agent
  isolation). **Published 2026-08-07 as `FloorIsGround/STG-File-Analysis`**
  (Apache-2.0, 2 commits). Emits collector-schema-exact
  devices.json. **Config schema change 2026-08-07 (commit 4759319):** `Device`
  now honors `poll_interval_s` (float, exact override of the profile-derived
  interval) and `timeout_s` (float, default 2 s = `DefaultTimeout`); both
  `json:"omitempty"`. Converter emits `poll_interval_s = STG poll_interval_ms/1000`
  and leaves `timeout_s` unset (STG's 2000 ms field-4 matches `DefaultTimeout`
  but is unconfirmed — do not emit until a real file confirms it).
- Parser pitfall (hit live): naive len-string/int32 alternation walks desync on
  `0x00` padding runs — 3 pad bytes before `untitled.csv` made the walk read it
  as int32s. Fix: skip zero-padding runs BEFORE classifying each field; only
  then does a 153-byte template parse to 100% byte coverage.
- Scope convention: analysis repos published as **one-shot artifacts** omit
  contribution-ask / "open an issue" sections and community scaffolding.
  Also: when another agent is working in the main repo, keep RE work in the
  separate workspace dir entirely (samples copied out, repo never written to).
- Porting strategy agreed with the user: config schema field names/units map 1:1 onto
  STG settings (device host/port/community, poll interval, interface ifIndex selection,
  graph direction in/out/both, unit bits|bytes|packets per s, history window, auto/fixed
  scale + max, line colors). `stg-import` adapter targeted for Phase 4; requires a corpus
  of real `.stg` files (`.local/stg-samples/`, never committed) for byte-level RE.
- Open: multi-record files (several graphs per file) unverified; tail-field
  meanings unconfirmed; field-order drift across STG versions unknown.
- Captured in repo: `PROJECT_PLAN.md` §5.4 + §15 open decision, `docs/schemas/config.md`
  (STG mapping comments per field).

## Contracts

- Frozen in `docs/schemas/`: `sample.md` (canonical sample + multi-metric interface
  extension: out_rate_bps, in/out pkts, errors, discards, oper_status, if_high_speed),
  `quality.md` (9 quality values + transitions + identity reconciliation),
  `websocket.md` (frame protocol), `config.md` (device/interface/panel/dashboard + STG).
- Go types in `internal/schemas/schemas.go` must stay byte-compatible with the docs.
- Series ID = `<device-id>/<interface-key>` (e.g. `edge-01/enp6s18`); one series per
  interface carries the full metric vector.
