# Read-only performance audit — temp-benchmark harness recipe

How to find processing jank in a data path without editing tracked files. Worked example:
Go collector → WebSocket/REST → React/Dither dashboard (snmp-traffic-monitor, `feat/dither-kit-proto`).

## Pre-flight (do this FIRST, every time)

1. `git status --short` + `git diff` — the working tree may carry uncommitted WIP that does not
   compile. Baseline claims ("tests pass", "builds green") describe some commit, not necessarily
   the tree you are standing in.
2. If a file you read earlier in the session now differs on re-read, re-read it — in a multi-agent
   session files can change under you. Audit the CURRENT on-disk state.
3. `go vet ./...` (or the language's compile check) before trusting any Go bench output — a
   broken package poisons every downstream result.

## Harnesses (all untracked, deleted when done)

- **TS/React**: temp vitest spec, e.g. `web/src/__audit/bench.test.ts`. Vitest resolves `@/` aliases
  from `vite.config.ts`, so `import { buildGraphArrays } from '@/features/graph/graph-data'` loads
  the real module. Replicate the render path's pure-function call sequence (window + build + stats +
  spacing) to get per-flush cost. Run `npx vitest run src/__audit/bench.test.ts`.
- **Go**: temp `zz_bench_audit_test.go` per package → `go test -bench Audit -benchmem -run=^$`.
  For packages that won't compile (WIP), a standalone `go run ./.audit-bench/main.go` inside the
  module still imports `internal/*` and can measure marshal/fanout/ring ops in isolation.
- **Node one-off micro-checks**: `Date.parse` cost/correctness, array-spread cost — plain script.

## Realistic inputs

- Go `encoding/json` emits RFC3339Nano: `2026-08-10T12:34:56.789012345Z` (9-digit fraction).
  V8 `Date.parse` handles this correctly (0.4 µs/parse) — verify, don't assume a NaN hazard.
- Generate sample arrays at the SAME capacity the app actually uses. A function with a 7,320-sample
  default capacity is 15× slower per render than the 520 the panels really use (24.7 ms vs 1.69 ms).
  Always measure at both the worst-case and the realistic config.

## Where the jank hides (worked example findings)

Measured (Node 22 / Xeon E5-2660):

| Path | Cost |
|---|---|
| `appendSample` full-buffer array copy @ cap 7320 | ~0.5 µs — NOT the problem |
| `liveView`-equivalent derivation @ cap 7320 | 24.7 ms |
| same @ cap 520 (realistic panel) | 1.69 ms |
| 8 panels bound to one device, same rAF flush | 10.7 ms |
| Go ring `Window` scan of 900 | 86 µs, 130 KB / 9 allocs |
| Go marshal of 900-sample replay frame | 3.4 ms, 256 KB |

Lessons:
- **Repeated `Date.parse` of the same string across passes** (4–5×/panel/flush) + sort-based
  cadence discovery dominate; array copies and decimation are cheap (`decimateRuns` 86k→400 = 9 µs).
- **One global store map** (nanostore `$buffers`) invalidates every subscriber when one series
  changes; same-device series all change in one poll → N panels recompute in one flush.
- **Per-data-change full canvas repaint** is real but downstream of the derivation cost; fix the
  pipeline first, cache epoch-ms at ingestion and cadence per buffer, hoist ≤400-point decimated
  arrays into the store (one derivation per series per flush instead of per panel).
- Go side at 1 Hz is fine (4.3 µs/frame marshal shared by all clients); only replay storms hurt.

## Browser end-to-end measurement (optional but convincing)

- Run the mock/backend on an alternate port (`PORT=9090`), vite on another
  (`VITE_COLLECTOR_HTTP/WS` envs). Never kill an unknown port occupant.
- If panels show "no series", localStorage may hold an empty persisted layout: clear it, or drive
  adoption via dynamic import: `await import('/src/features/dashboard/panels-store.ts')` then
  `firstRunAdoptSeries([...])`.
- Measure with `document.querySelectorAll('canvas').length` and rAF-delta / LongTask sampling from
  the browser console.

## Cleanup & reporting

- Delete every temp file (bench specs, `zz_*_test.go`, `.audit-bench/`); list them as untracked
  artifacts in the final report.
- Report: prioritized file:line findings, each with a measured number or complexity argument, and
  smallest-safe behavior-preserving fixes.
- `curl | python3` style pipes can trip terminal security scanners — write curl output to a file
  first, then parse the file.
