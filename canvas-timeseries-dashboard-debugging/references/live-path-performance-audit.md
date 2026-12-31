# Live-path performance audit — SNMP traffic monitor (Go collector → WS/REST → React/Dither)

Read-only audit of the data path at `feat/dither-kit-proto` (b816a1d). All numbers measured on
Node 22 / Go 1.x (Xeon E5-2660 v2) via untracked temp harnesses; everything below is evidence,
not speculation.

## Cost table (mean per iteration)

| Path | Cost |
|---|---|
| `appendSample` @ cap 7320 / 520 (1 sample) | ~0.5 µs — fine |
| `appendSample` burst 900 (= replay backlog) | 0.24 ms — fine |
| `mergeSnapshot` / `mergeReplay` 900 | 0.17 / 0.24 ms — fine |
| **`liveView`-equivalent @ cap 7320 (1 panel, per flush)** | **24.7 ms** |
| **`liveView`-equivalent @ cap 520 (realistic panel)** | **1.69 ms** |
| **8 panels × liveView-equivalent, same rAF flush** | **10.7 ms** (~⅔ of a 16.7 ms frame) |
| `statsFor` 2×7320 / 2×520 | 7.7 / 0.53 ms |
| `buildGraphArrays` 2×7320 / 2×520 | 4.6 / 0.29 ms |
| `medianSampleSpacingMs` 7320 / 520 (each; called twice per panel) | 4.1 / 0.27 ms |
| `sampleTimeMs` pass over 7320 (pure `Date.parse`) | 3.8 ms |
| Go `Ring.Window` full scan @ cap 900 | 86 µs, 130 KB, 9 allocs |
| Go `Ring.After` @ cap 900 | 45 µs, 65 KB |
| Go `json.Marshal` live sample frame | 4.3 µs, 315 B |
| Go `json.Marshal` snapshot/replay (900 samples) | 3.4 ms, 256 KB/frame |
| `decimateRuns` 86k→400 | 9 µs — NOT the bottleneck |

Key correctness note: **V8 `Date.parse` handles Go-style RFC3339Nano with 9-digit fractional
seconds** (`2026-08-10T12:34:56.789012345Z` → correct epoch). No NaN hazard; only cost.

## Findings (prioritized, file:line)

1. **Per-flush derivation recomputes everything, re-parsing timestamps.** `traffic-graph.tsx:133-176`
   runs, per panel per buffer change: `windowForSamples` → `medianSampleSpacingMs` (`graph-data.ts:133-148`,
   2 arrays + 2 sorts + Date.parse), `buildGraphArrays` (Date.parse + secondary Map build), `statsFor`
   (`graph-data.ts:378-399`, Map rebuild + 2 passes), then `medianSampleSpacingMs` AGAIN for ticks
   (`traffic-graph.tsx:165`). Same string parsed 4–5×/panel/flush. Smallest fix: cache epoch-ms once
   at ingestion + cache per-buffer cadence (key: length+lastSequence, recompute on gap/eviction/merge).
2. **One global `$buffers` map invalidates every panel.** `store.ts:110-134` replaces map + changed
   buffers each rAF; same-device panels all change in one poll → all recompute in one flush (10.7 ms
   measured for 8). Fix: derive the ≤400-point windowed+decimated arrays once per changed series per
   flush, panels memoize off those.
3. **Capacity 7,320 default.** `store.ts:51` `DEFAULT_CAPACITY`; `setSeriesCapacity` (520) only runs
   for panel-bound series (`panels-store.ts:388`). Not-yet-bound series pay the 24.7 ms path.
4. **Go replay/snapshot replies are O(buffer) scan + big marshal per client.** `ring.go:110-127`/
   `80-105` copy 900 samples (130 KB, 9 allocs), `ws.go:213-226`/`194-211` marshal 256 KB in 3.4 ms.
   Fine at 1 Hz; compounds during reconnect storms (drop policy at `ws.go:51-59` disconnects slow
   clients → re-snapshot storm).
5. **History cold-start = 2 sequential REST fetches/panel.** `history-loader.ts:40-48` probe →
   cadence discovery → wider fetch. One 24h request would return ≤900 samples with enough spacing
   info (ring `Window` honors from/to).

## Benchmark harness recipe (untracked, deleted after)

- **TS/React**: temp vitest spec `web/src/__audit/bench.test.ts` (vitest resolves `@/` aliases via
  `vite.config.ts`); import the REAL modules (`@/features/ws/buffer`, `@/features/graph/graph-data`)
  and replicate the component's pure-function call sequence for per-flush cost. Generate realistic
  Go-style RFC3339Nano timestamps (helper above). Run `npx vitest run src/__audit/bench.test.ts`.
- **Go**: temp `zz_bench_audit_test.go` per package (`go test -bench Audit -benchmem -run=^$`).
  For packages that don't compile (WIP tree), a standalone `go run ./.audit-bench/main.go` inside the
  module still imports `internal/*` — measure json.Marshal / ring ops there.
- **Always first**: `git status --short` + `git diff` — the working tree may carry uncommitted WIP
  that breaks compilation (`go vet` catches it) and files can change between reads in a multi-agent
  session. Re-read on-disk files if a read seems stale.
- **Browser E2E jank check**: mock server (`PORT=9090 node dev/mock-server.mjs`) + vite on an alt
  port (`VITE_COLLECTOR_HTTP/WS` envs); if panels show "no series", localStorage may hold an empty
  persisted layout — clear it, or drive adoption by dynamic-importing the panels store:
  `await import('/src/features/dashboard/panels-store.ts')` then call `firstRunAdoptSeries(...)`.
  Measure via `document.querySelectorAll('canvas').length` + rAF-delta/long-task sampling in the
  browser console. Never kill an occupied port — use PORT override instead.
- Delete all temp files when done; list them in the final report as untracked artifacts.
