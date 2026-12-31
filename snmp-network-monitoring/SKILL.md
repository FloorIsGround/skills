---
name: snmp-network-monitoring
description: Use when verifying SNMP agents or building collectors.
version: 1.0.0
author: FloorIsGround
license: MIT
tags: [snmp, network, monitoring, ber, telemetry]
triggers:
  - "Verify an SNMP agent / snmpd over the network"
  - "Query SNMP without snmpget/snmpwalk (no tools, no sudo)"
  - "Build an SNMP collector or traffic monitor (rate math, counter resets)"
  - "Install/configure snmpd on a test host or datacenter box"
---

# SNMP Network Monitoring Skill

Live SNMP polling and verification for traffic-monitoring products (SNMP Traffic Grapher replacements, datacenter dashboards). Covers zero-dependency SNMPv2c querying when no snmp tools exist, snmpd setup with datacenter posture, and correct 64-bit counter rate math. NOT pcap analysis (see `pcap-protocol-analysis`) and not generic service ops (see `linux-service-operations`).

## When to Use

- Verify an snmpd agent over the **network path** from a host that has no snmp tools and no sudo.
- Build an SNMP collector/poller: rate calculation, counter resets, quality states, 1s cadence.
- Install snmpd on a Linux test host or datacenter box.
- Any "query SNMP without `snmpget`/`snmpwalk`" situation.

## Prerequisites

- UDP 161 reachable from the querying host; v2c community or SNMPv3 credentials.
- Tool-less queries need only Python 3 stdlib — hand-rolled BER, no pysnmp.
- `scripts/verify_snmp.py` and `scripts/install_snmpd.sh` are runnable as-is.

## Quick Reference

Key OIDs (IF-MIB / SNMPv2-MIB):

| OID | Object |
|---|---|
| `.1.3.6.1.2.1.1.1.0` | sysDescr |
| `.1.3.6.1.2.1.1.2.0` | sysObjectID |
| `.1.3.6.1.2.1.2.2.1.8` | ifOperStatus (1=up) |
| `.1.3.6.1.2.1.31.1.1.1.6` | ifHCInOctets (Counter64) |
| `.1.3.6.1.2.1.31.1.1.1.10` | ifHCOutOctets (Counter64) |
| `.1.3.6.1.2.1.31.1.1.1.15` | ifHighSpeed |

Rate math — always use **actual elapsed time**, never the intended polling interval:

```text
bits_per_second = ((new_octets - old_octets) * 8) / actual_elapsed_seconds
```

BER tags that matter for hand-rolled SNMPv2c:

| Tag | Meaning |
|---|---|
| `0x02` Integer, `0x04` OctetString, `0x05` NULL, `0x06` OID | scalar types |
| `0x30` SEQUENCE | container |
| `0xA0` GetRequest, `0xA1` GetNextRequest, `0xA2` Response | PDU types |
| `0x41` Counter32, `0x42` Gauge32, `0x43` TimeTicks, `0x46` Counter64 | counter types |

## Procedure

1. **Install snmpd** — `scripts/install_snmpd.sh` (idempotent; run with sudo on the target; backs up distro config to `.distro`; writes v2c test community overridable via `SNMP_COMMUNITY`; self-verifies with a localhost snmpwalk).
2. **Verify from the agent's own host, not localhost** — `python3 scripts/verify_snmp.py <host> [community]` proves the network path, that 64-bit `ifHC*` counters are served, and computes a live bits/s delta from two samples 2s apart.
3. **Tool-less query pattern** (no snmp tools on the querying host): build the packet as `SEQUENCE { INTEGER version=1, OCTET STRING community, PDU }`; PDU = `SEQUENCE { reqid, errstat 0, erridx 0, varbindlist }`; varbind = `SEQUENCE { OID, NULL }` for GET/GETNEXT. Send over UDP, parse the Response-PDU back.
4. **OID encoding**: first byte = `40*subid0 + subid1`; remaining sub-ids base-128 (7 bits + continuation bit 0x80); length encoding short-form `< 0x80`.
5. **Counter math**: sample `ifHCInOctets.<idx>` and `ifHCOutOctets.<idx>` twice, delta over real time. A quiet VM interface legitimately returns 0 b/s — that still proves the math path.
6. **GETNEXT semantics**: the response returns the next lexicographic object after the requested OID (e.g. GETNEXT on sysDescr.0 returns sysObjectID) — don't expect the requested OID back.

## Collector build patterns (Go, gosnmp)

- **gosnmp leading-dot OID gotcha (silent zeros)**: request OIDs may carry a leading dot, but response `Variables[].Name` comes back WITHOUT it. Keying a lookup map by `v.Name` misses every key → all values 0 with `err == nil` (looks "good"). Always normalize both sides: `strings.TrimPrefix(v.Name, ".")`. Also keep lookup constants dotless so they match the normalized map keys — normalizing only ONE side (map keys) while lookups keep the dot is the same bug in a second disguise.
- **Equality-only verification gates pass VACUOUSLY on silent-zero failures**: an "independent delta" gate comparing the collector rate against an offline-recomputed rate passes 68/68 with 0 mismatches even when EVERY value is 0 — both numbers derive from the same broken read, so 0 == 0 is not evidence. This actually happened: the leading-dot bug zeroed all counters, the delta gate stayed green, and only a **plausibility gate against known ground truth** (median rate ≈ the synthetic agent's configured base, e.g. 100 Mb/s) caught it. Rule: every gate suite needs at least one magnitude/ground-truth dimension (configured base rate, non-zero counter growth, expected band), never only cross-checks between two values from the same source.
- **Counter quality state machine** (`internal/collector/quality.go` in the repo): `warming_up` carries the raw counter but no rate; `good` rate = `(new-old)*8 / ACTUAL elapsed` (never nominal interval); `counter_reset` when a value decreases while the device is up; `device_reboot` when sysUpTime regresses (tolerance `1<<31` for wrap); `timeout` = gap, never a synthetic zero.
- **Collector emits a sample EVERY poll, including timeouts** (`seq` increments per attempted poll, quality.md rule 3): ring sequences therefore stay contiguous, and a sequence-gap `missing_count` in history/replay responses is ~always 0. Unusable intervals must be surfaced via the `quality` field, not `missing_count`; any doc that says history "reports timeout/stale intervals via missing_count" is wrong unless the server also counts bad qualities. (The TS client compensates client-side via `computeMissingIntervals`.)
- **Rollover vs reset heuristic** (per direction): `wrapped = new + (MaxUint64 - prev)` — safe, cannot overflow since `new < prev`; `wrapped < 1<<63` → 64-bit rollover, treat as a normal increase; otherwise `counter_reset` and re-baseline. Handle each direction (in/out) independently.
- **Synthetic SNMP agent for scenario injection** (`cmd/synthetic-agent`): deterministic counters from time-based scenario functions (steady/sinusoidal/spike/levelshift/rollover/reboot/downup/reset) plus a localhost control HTTP API (`/drop-next`, `/delay-next`, `/reboot`, `/reset-counters`, `/renumber`, `/down`, `/up`, `/scenario`). Real snmpd cannot fake timeouts/resets/reboots on demand — the fixture is how you test quality states repeatably.
- **Absolute-deadline polling**: fixed monotonic deadlines, not `poll→sleep`. After a timeout stall the lateness drains ~1s per poll — that is correct catch-up, not drift. Lateness gates must exclude post-timeout drain windows (skip samples with a timeout in the previous ~4 polls) or the gate measures the injected fault instead of scheduler drift.
- **Go `http.ServeMux` vs "/"-containing series IDs**: `%2F` is decoded in `r.URL.Path`, so `dev-01/enp6s18` arrives as real slashes and breaks prefix routing. Parse the ID from the path SUFFIX (`TrimPrefix(..., "/api/v1/series/")` + `TrimSuffix(..., "/history")`); never reject slashes in the ID.
- **Go install without sudo**: `curl -L` is required — go.dev redirects to dl.google.com and without `-L` you get "gzip: stdin: not in gzip format". Extract to `~/.local/go`, append to PATH in `~/.bashrc`.
- **Stale-binary trap**: after adding a control endpoint or behavior to a long-lived fixture (agent, collector, mock), rebuild AND restart it — the running process predates your new code and silently 404s or misbehaves (e.g. `/reset-counters` 404 → scenario gate fails).
- **`port` must be explicit in device configs — 161 is the assumed default, not the coded default**: SNMP Traffic Grapher and most SNMP managers assume UDP/161 (IANA-assigned, RFC 3417) and hide the port field entirely; users porting STG configs will expect the same. If `port` is omitted in the collector's JSON config it parses as 0 and every poll fails. Always set `"port": 161` explicitly, and reserve non-161 ports for synthetic agents (1161), port-forwards, or deliberately non-standard agents.
- **Find interface indexes before configuring**: `snmpwalk -v2c -c COMM HOST .1.3.6.1.2.1.31.1.1.1.1` prints `ifName.<ifIndex>` — map names like `GigabitEthernet0/24` → `"if_index": 24` from that output; don't guess indexes.
- **v2c is the only implemented SNMP version in the collector as of P3**: the v3 user/auth/priv fields exist in the config schema but have NO code paths — polling a v3-only device fails. Check this status before promising real-gear testing on a v3-only network.
- **Per-device `poll_interval_s` and `timeout_s` (added P3.5)**: device config accepts `poll_interval_s` (float; overrides the named `poll_profile` interval when > 0) and `timeout_s` (float; overrides the default 2s gosnmp request timeout). Wire both through `ResolveIntervals()`/`ResolveTimeout()` in `internal/collector/config.go`; the gosnmp client `Timeout` comes from the resolved device, never a hardcoded constant. Users asked for these because STG-style tools let you set update period + request timeout per device.
- **Quiet-interface "dips to 0 b/s" are REAL DATA, not a pipeline bug**: a near-idle interface whose counters don't tick every poll legitimately alternates between e.g. 15–24 Kb/s and 0 b/s at 1s cadence — packets arrive in bursts, `ifHC*` only advances when octets arrive. Before "fixing" zero-dips, capture the live sample stream (small WS client or `ws_probe.py`) and check the actual `rate_bps`/quality values: if `quality: good` with a genuine 0 rate, the collector is reporting reality. A constant-traffic interface that reads 0 usually means the device lacks 64-bit `ifHC*` on that port (silent 0 reads) — verify with `snmpget ... ifHCInOctets.<idx>`. The synthetic-agent series (steady 100/60 Mbps) is the control that proves the pipeline: if IT shows no dips, the pipeline is fine.
- **Stale process holds the port; new binary silently fails to bind**: after `pkill -f 'pattern'` doesn't match (exact-match flags, arg mismatch), `ss -tlnp` shows the OLD process still LISTENING; the new binary logs `bind: address already in use` and exits, and your curl/probe tests hit the OLD binary — which lacks your new code (CORS headers, config fields). Kill by exact PID from `ss`/`ps`, verify the port is free, THEN start the new binary. Also: `pkill -f` can match your OWN shell's command line when the pattern appears in the command string — prefer `pkill -x -f` or kill by PID.
- **Series IDs must be unique per interface — keyless interfaces collapse into one ring**: building the series ID as `deviceID + "/" + stable_key` silently merges every interface that lacks `stable_key` into a single `device/` ring where samples overwrite each other (empirically reproduced: 3 configured interfaces → 1 series `"synth-01/"` in GET /api/v1/series). Fall back to `if_index` when `stable_key` is empty (`strconv.Itoa(ifc.IfIndex)`), so identity never depends on an optional field. Diagnostic: series list shorter than the sum of enabled interfaces = identity collapse, not a polling failure.
- **Config changes need a collector restart — no hot-reload**: devices.json is read at startup only. Editing it (adding a device) without restarting means the new device is never polled; after restart the dashboard ALSO needs a reload, and (see the dashboard skill §8) new series only get panels via incremental adoption — first-run-only adoption leaves new devices invisible to existing users.

## STG (.stg config) import / format RE

- `.stg` is a raw Pascal-style record — 1-byte length-prefixed strings (some null-terminated), 4-byte LE int32s, `0x00` padding runs between odd-sized fields. NOT a Delphi TWriter stream (no `TPF0` header). Full field map + annotated hexdump: `references/collector-build-notes.md`.
- **OID tail IS the ifIndex**: `1.3.6.1.2.1.2.2.1.10.<idx>` / `.16.<idx>` → `if_index`. STG tracks 32-bit ifIn/ifOutOctets; the collector hardcodes 64-bit ifHC* counters, so only the index suffix matters for conversion.
- `.stg` stores NO port (assume UDP/161, RFC 3417) and NO interface name (`stable_key` must be synthesized `if<N>` or backfilled from ifName).
- Converter + tests are published as `FloorIsGround/STG-File-Analysis` (Apache-2.0); local workspace `<workspace>/stg-converter/` (`stg2json.py`, `test_stg2json.py`, `dump_stg.py`). Emits collector-schema-exact devices.json — do NOT emit `poll_interval_s` (the Go schema ignored it as `json:"-"` until P3.5; as of P3.5 it IS a supported override, but `.stg` has no equivalent field so the converter still never emits it — intervals derive from poll_profile).
- Binary-record RE pitfall: when walking an unknown record of mixed len-strings and int32s, **skip `0x00` padding runs BEFORE classifying each field**. A naive alternation walk lets int32 alignment swallow string length bytes and desyncs mid-file (happened: after 3 pad bytes the walk parsed `untitled.csv` as int32s).
- Workflow: when another agent may be actively working in the main repo, do all RE/import/converter work in a separate workspace dir — never write into the main repo (read schema/docs read-only; copy samples out). For analysis repos published as **one-shot artifacts**, do NOT add contribution-ask / "open an issue" sections.

## Dashboard / streaming-client build patterns (Phase 3)

- **Renderer consolidation (2026-08-10)**: Dither Kit is the sole graph renderer. The uPlot component, runtime renderer selector/preference, uPlot dependency/theme CSS, and dead shadcn Select wrapper were intentionally removed. New graph features belong in `web/src/features/graph/traffic-graph.tsx` and `web/src/components/dither-kit/`; do not restore a dual-renderer parity burden. Historical uPlot bullets below remain useful as records of data/window/stream semantics, not as instructions to retain uPlot.
- **Contract + hot-path once-over**: reconcile implemented REST/WS shapes before optimizing. Keep history half-open, replay sequence-based, full snapshots authoritative, replay tails mergeable, and series IDs opaque. Expose bounded-ring retention/truncation metadata instead of making an underfilled range ambiguous. Browser sample bursts should be grouped per series for one buffer copy per animation-frame flush; parsed timestamps can be identity-cached because wire samples are immutable. Durable 400-slot anomaly keys require a collector generation ID because sequence numbers restart. Detailed checklist, exact-counter JSON companions, storage-neutral anomaly seam, and verification gates: `references/data-contract-and-streaming-hot-path.md`.

- **Dev mocks must be protocol-faithful under load, not merely visually plausible**: RFC 6455 payloads above 65,535 bytes require the 10-byte length-127 header (`header[1] = 127`, `writeBigUInt64BE(BigInt(payload.length), 2)`). Also advance each synthetic series once per collector tick and fan the same sample to every client; history/snapshot/replay reads must not mutate sequence state. Verify with multiple clients and a large snapshot. Full checklist: `references/data-contract-and-streaming-hot-path.md`.
- **Subscription-gated vs broadcast frames — the "live but no samples" diagnostic**: in a JSON-over-WS protocol, some frames go to every client (e.g. health) while others are gated on a `subscribe` message (e.g. samples). If the header shows live/connected and health frames arrive but graphs never fill, the client connected but NEVER SENT `subscribe` — a client bug, not a server or network fault. In the SNMP dashboard this happened because the module-level subscription callback fired at import time (before the client existed) and `connectStream()` didn't seed `initialSeriesIds`. Fix: seed the subscription set from current app state at connect time, wired in the entrypoint that already imports both modules (avoids store↔store import cycles).
- **Snapshot merge after `buffer_rotated` re-snapshot**: a re-snapshot is authoritative. Drop held samples OLDER than the snapshot range (stale pre-rotation data) and keep only the live tail newer than the snapshot's `last_sequence`; merging everything leaves disconnected sequence islands that break gap detection.
- **Vite `preview` serves the built `dist/` — `VITE_*` env vars are baked at BUILD time, not runtime.** To E2E a built dashboard against a live backend: rebuild with `VITE_COLLECTOR_HTTP` / `VITE_COLLECTOR_WS` set, then `vite preview`, then verify in a real browser (DOM: canvas present, footer stats, the "waiting for samples" placeholder) plus console for errors. Unit/type checks pass even when live-data wiring is broken — the browser E2E is what caught the subscribe bug.
- **Node 18 → Vite 5.x**: latest Vite (6/7) requires Node 20.19+/22.12+; pin Vite ^5 on Node 18 hosts. A dev-server proxy (`/api/v1` → collector with `ws: true`) gives same-origin WS with no CORS work.
- **Check port ownership before assuming a listener is yours** (`ss -tlnp`): another local service may already bind `127.0.0.1:8080` — mock servers/collectors must move to another port (e.g. `8081`) or expose a `PORT` override.
- **uPlot dashboard rendering fixes (P3.5 session)**: `.u-over` has no inset and lets the underlay shove the canvas into the legend footer (pin both layers to the wrap + `overflow-hidden`); y-axis must be `min: 0` (range callbacks empirically don't land in uPlot 1.6); "0 b/s dips" on quiet interfaces are real data; verify canvas rendering by pixel-scan, not vision. Later additions: startup x-window must anchor to the data span (not `[now-window, now]`) or the line hugs the right edge of an empty plot; stale/no-data bands should be neutral gray (`--muted-foreground`), not a chart color; "legend live but plot empty" means redraw runs but the window/scale/data-array is wrong — check the backend access log for stream GETs to rule out REST-backfill masquerading as live WS. Full detail: `references/dashboard-uplot-rendering-fixes.md`.

## Pitfalls

- **`mibs +IF-MIB` is a CLIENT directive** (`/etc/snmp/snmp.conf`), not an snmpd one. Putting it in `snmpd.conf` logs `line N: Warning: Unknown... mibs` — harmless, but snmpd serves all compiled-in MIBs (incl. 64-bit `ifHC*`) by default; no directive is needed to "enable" them.
- **BER parser offset bug**: when descending into a TLV's content, reset the parse offset to 0 — reusing the outer offset (which now points past the whole message) throws `IndexError`. Symptom: valid hexdump response, crash on first inner read.
- **Python BER decoder double-parse**: a decoder that re-reads a TLV header from *content* it was handed is wrong by construction — pass `(tag, content)` explicitly, never feed content back into a header parser. Symptom: values decode as raw hex like `0x38:55d0` while the raw packet is correct.
- **Terminal tool flags `&` bitwise ops inside heredocs as shell backgrounding** — write debug/parse scripts via `write_file` instead of `python3 - <<EOF` heredocs.
- **Remote host with password-only sudo**: don't sit at a sudo prompt; write an idempotent install script, `scp` it to the box, have the user run `sudo bash ~/script.sh`, then verify independently from your own host. Localhost checks on the box do NOT prove network reachability.
- **Counter64 decode**: `int.from_bytes(content, "big")`. OID-typed values (tag `0x06`) in responses are objects (e.g. sysObjectID) — decode as OID, not string. In Go/gosnmp, values arrive as several possible integer types (`uint`, `uint32`, `uint64`, `int` variants) — use an `asUint64(any)` switch helper rather than a single type assertion.
- **Slow WebSocket viewers must never block collection**: marshal once, use a bounded non-blocking enqueue per client, remove slow clients under the hub lock, then stop/close sockets after releasing it. Never `close(send)` while read/snapshot/replay goroutines can enqueue — that races into a process-killing send-on-closed-channel panic. Prefer an idempotent `stopCh`, leave the producer-visible send channel open, and make every producer use a stop-aware `enqueue`. Close the socket to wake blocked reads; verify the full-queue path with `go test -race`. See `references/data-contract-and-streaming-hot-path.md`.
- **Probing a live WS protocol**: after sending `replay`/`ping`, an in-flight live `sample` frame may be read before the reply — drain frames until you see the expected reply type (`snapshot`/`error`/`pong`) instead of labeling the first frame read as the response. See `scripts/ws_probe.py` (zero-dependency RFC 6455 handshake + masking + frame parse; verifies snapshot → live stream → replay live, no WS library).
- **v2c community is test-only posture**: production SNMP is SNMPv3 authPriv. Never commit communities/credentials to tracked files; keep testbed state in gitignored `.local/` (the snmp-traffic-monitor repo does this).
- Response PDU tag is `0xA2`; the parser doesn't need to distinguish request tags, just parse whatever PDU comes back.

## Verification

- `scripts/verify_snmp.py` prints `NETWORK_PATH_AND_64BIT_COUNTERS_OK` only when: response received with error-status 0, Counter64 values decoded, and a live delta computed.
- Cross-check: `snmpwalk -v2c -c <community> localhost 1.3.6.1.2.1.31.1.1.1.6` on the box (localhost path) vs `verify_snmp.py` from the agent host (network path) — both must work.

## Linked Files

- **`scripts/verify_snmp.py`** — zero-dependency SNMPv2c verifier: GETNEXT sysDescr, 64-bit counter walk, live bits/s delta. `python3 verify_snmp.py <host> [community]`.
- **`scripts/install_snmpd.sh`** — idempotent snmpd installer + config writer (datacenter test posture, community overridable, self-verifying). `sudo bash install_snmpd.sh`.
- **`scripts/ws_probe.py`** — zero-dependency WebSocket probe: handshake, client masking, frame parsing; verifies snapshot → live stream → replay against a JSON-over-WS endpoint (e.g. collector `/api/v1/stream`). `WS_SERIES=<id> python3 ws_probe.py [host] [port] [path] [seconds]`.
- **`references/snmp-traffic-monitor-project.md`** — the ongoing SNMP Traffic Grapher replacement project: repo, architecture, testbed state, phase status.
- **`references/collector-build-notes.md`** — deep detail from the Phase 0–2 build: synthetic-agent control endpoints, spike harness command + gate semantics + measured evidence, WS stream implementation notes, `.stg` research findings.
- **`references/dashboard-phase3-build-notes.md`** — Phase 3 dashboard session detail: the two subagent timeouts and what each left, the subscribe-seeding + snapshot-merge bugs found only by browser E2E, the E2E verification recipe, and resolving `127.0.0.1:8080` port collisions.
- **`references/wsl2-bringup-recipe.md`** — bringing the collector + dashboard up from scratch on a work desktop via WSL2: Go 1.26-from-go.dev + Node 18 toolchain, `.local/devices.json` creation (gitignored, not in clone), snmpget/snmpwalk pre-flight, WSL2 localhost/NAT quirks, and the 161-default-port / v3-not-implemented caveats.
- **`references/data-contract-and-streaming-hot-path.md`** — behavior-preserving Go→REST/WS→browser contract reconciliation, full-snapshot vs replay semantics, half-open history, per-series rAF batching, immutable timestamp caching, race-safe slow-client fan-out, protocol-faithful mock rules, and a vendor-neutral 400-observation anomaly-storage seam.
- **`references/dashboard-uplot-rendering-fixes.md`** — P3.5 uPlot session detail: `.u-over` inset bug and the legend-bleed CSS fix, y-axis `min: 0` anchoring (range callbacks don't work in uPlot 1.6), startup x-window data-span anchoring, neutral stale-band coloring, the "legend live but plot empty" diagnostic (REST-backfill vs live WS), quiet-interface 0 b/s semantics, stale-binary/port trap, and the canvas pixel-scan verification technique.
