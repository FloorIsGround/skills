# Dashboard (Phase 3) build notes — SNMP traffic monitor

Session detail from completing the React/Vite dashboard phase (the
`web/` directory of the snmp-traffic-monitor repo). Complements the
Phase 0–2 notes in `collector-build-notes.md`.

## What the two subagent attempts produced (and where they stopped)

Both Hermes subagent attempts hit the 600 s cap (26 and 40 API calls)
on a full frontend build. Each left solid partial work:

- Attempt 1: data layer — WS client (connect/snapshot/subscribe/replay,
  auto-reconnect, gap→replay, `buffer_rotated`→re-snapshot), bounded
  per-series buffers with gap detection, nanostore state with
  rAF-batched ingestion, REST client, persisted panel grid store,
  types/config/format/theme.
- Attempt 2: shadcn/ui components, the uPlot `TrafficGraph` (stale
  bands, annotation markers, crosshair + cur/avg/max via DOM writes,
  window selector, REST history backfill), index.css, vite.config.ts.
- Missing after both: `main.tsx`/`App.tsx` shell, dev mock server,
  vitest tests, README, and ANY verification.

Recovery: dispatched a tight continuation scope to attempt 2 (same
result — another 600 s timeout), then finished hands-on: wrote the
shell, mock server, tests, README; fixed TS strictness issues in the
subagent's code; ran typecheck/lint/test/build to green; E2E-verified
in a real browser against the live collector.

## Real bugs found in subagent output (fixed by parent)

1. **WS stream connected "live" but no samples ever arrived.**
   Root cause: `connectStream()` created the client WITHOUT
   `initialSeriesIds`, and the panels-store's module-level
   `$panels.subscribe(syncWsWithPanels)` callback fired at import time —
   before the client existed — so it no-oped and never re-ran. The
   client therefore never sent `subscribe`, and since the Go hub gates
   `sample` frames on subscription while `health` frames broadcast to
   all clients, the header showed live + health but graphs stayed on
   "waiting for samples".
   Fix: `connectStream(initialSeriesIds)` seeded from
   `allBoundSeries($panels.get())` in `main.tsx` (the entrypoint,
   which already imports both modules — avoids a ws-store ↔ panels-store
   import cycle).
   Diagnostic to remember: health frames arriving + samples not = the
   client never subscribed. This is a protocol-level tell.

2. **`mergeSnapshot` kept stale pre-rotation samples.**
   Original merged held samples with snapshot samples unconditionally,
   so after a `buffer_rotated` re-snapshot the buffer held disconnected
   islands (e.g. [3, 7, 8]). Fix: drop held samples older than the
   snapshot range; keep only the live tail with
   `sequence > snapshotLastSequence`.

3. TS strictness cleanups in subagent code: `u.cursor.idx` is
   `number | null | undefined` (use `i == null`), uPlot `u.data[i]`
   rows can be undefined (guard before indexing), effect deps on
   derived arrays (use the raw props when identity-stable).

## E2E verification recipe (what actually proved the dashboard works)

1. Checks: `npm run typecheck && npm run lint && npm test && npm run build`
   (0 warnings, 9/9 vitest tests on buffer gap/merge/trim logic).
2. `VITE_COLLECTOR_HTTP=http://127.0.0.1:8081 VITE_COLLECTOR_WS=ws://127.0.0.1:8081/api/v1/stream npm run build`
   — env is baked at build time; `vite preview` just serves dist.
3. `npx vite preview --port 4173`, open in browser.
4. Evidence via browser console JS (vision model was down — DOM reads
   are the reliable path):
   - header status text == "live", "2/2 devices", "4 series"
   - `document.querySelector('canvas')` exists
   - panel footer contains real rates: `in 100 Mb/s · avg 100 Mb/s · max 100 Mb/s`
   - click Edit → "+16 demo" → 17 panels / 17 canvases
   - per-panel rates match the synthetic agent's configured bases
     (synth-01/enp6s18 100/60, synth-01/if2 125/75).

## Environment facts that bit during E2E

- `127.0.0.1:8080` is frequently occupied by another local service — the mock server's
  default port and the vite proxy default can collide with it. Run the dev
  collector on an alternate port (e.g. **8081**); the mock supports `PORT=9080` etc.
- First subagent attempt had started a mock on 8080 believing it was
  free; `ss -tlnp` revealed the real owner. Check port ownership
  before debugging "bind: address already in use" as your own bug.
- On Node 18.x hosts → Vite 5.x pinned (Vite 6/7 need Node
  20.19+).

## Project state after this phase

- `web/` committed (37 files, ~9.7k insertions) — P0–P3 all on
  origin/main of SNMP-AGG.
- Dev collector: `cmd/collector --config .local/devices.json --listen 127.0.0.1:8081`.
- Mock: `node web/dev/mock-server.mjs` (PORT override).
- Next: P2b SQLite config store + retention/downsampling, then P4 CRUD
  + auth + `.stg` import adapter (needs real `.stg` samples).
