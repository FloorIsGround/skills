---
name: canvas-timeseries-dashboard-debugging
description: "Use when a uPlot/canvas time-series chart renders wrong."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [uplot, canvas, timeseries, dashboard, charting, debugging, verification, websocket]

---

# Canvas Time-Series Dashboard Debugging

Verified config patterns, pixel-scan recipes, and session-specific traps
live in `references/uplot-verified-patterns.md`. When retained collector
history exists but reload/refresh paints only part of the viewport, load
`references/history-window-and-refresh-coordination.md` for the nominal-window
vs adaptive-cadence mismatch, two-stage backfill, resolution-echo check, and
sample-count-versus-milliseconds trap. Renderer-swap parity contracts
(uPlot ⇄ dither-kit) and the panel-grid store/gesture recipes live in
`references/renderer-parity-and-panel-grid.md`. Canonical-ID versus
card-label formatting, persisted-title migration boundaries, and metadata
availability checks live in
`references/card-metadata-and-canonical-identifiers.md`. Connected thin-line
rasterization, full-height crosshairs, and per-series gradient direction live
in `references/dither-line-crosshair-and-fill-direction.md`. For two-series
dither overlap, dynamic lower-line foregrounding, end-to-end NaN/gap
parity, and smoothing without suppressing NOC spikes, use
`references/dither-kit-ranked-area-and-gap-parity.md`. Verified
implementation-level failure modes of per-row ranked bands and resampling
(zero-height tie bands, ranked+linear crossing overlap, step-after
direction, peak-discarding resample, `?? 0` vs NaN) plus the
vite-node probe technique live in
`references/ranked-bands-resample-review-findings.md` — load it before
reviewing or debugging any ranked/envelope multi-series renderer. For
production refinements to the ranked renderer (tie striping, interval
direction, quantized backing columns, series-local memoization), load
`references/ranked-renderer-production-refinements.md`. For the adversarial
diff review checklist of hover/pause/refresh parity regressions, see
`references/renderer-parity-review-findings.md`. For a measured live-path
performance breakdown (timestamp parsing, global buffer invalidation, replay
marshaling, and benchmark harness recipes), see
`references/live-path-performance-audit.md`. For wiring fixed raw `[B,T,C]`
windows to an asynchronous anomaly-detection sidecar with aligned channels and
overlay annotations, load
`references/multivariate-anomaly-sidecar-integration.md`. When uPlot hits
persistent DOM integration errors on simple single-line sparklines, fall back
to the dependency-free pattern in
`references/canvas-fallback-for-sparklines.md`.

## When to Use

A live chart dashboard (traffic monitors, telemetry, any uPlot/canvas time
series) renders but looks wrong: lines flat/compressed into a bottom strip,
huge blank areas above the plot, y-axis labels crammed together, chart not
filling its card, or a status label disagreeing with the data actually
flowing. These failures are almost always scale or sizing — not missing data.

## Core Failure Modes

### 1. Y-axis auto-range flattens steady traffic (most common)

uPlot's default y scale auto-ranges to the data window. Near-constant
traffic (~100 Mbps) on an auto axis of 90–105 Mbps draws into the bottom
~10% of the plot, with axis labels ("90.0M", "100M") clustered in a thin
bottom strip. Reads as "broken chart" on any steady link.

**Fix:** anchor the axis at zero:

```ts
scales: { y: { min: 0 } }   // max stays auto
```

Verified on uPlot 1.6.31: `range: [0, null]` and `range` callbacks do NOT
reliably hold when combined with `auto: true`; the plain `min: 0` scale
option does.

### 2. Canvas collapses to the fallback height at mount

`height: container.clientHeight || 220` freezes a collapsed chart when the
flex/grid parent has not laid out at effect time (clientHeight == 0).
Later layout settles but the canvas keeps its stale size.

**Fix:** pass `height: 0` (uPlot auto-sizes to its container), keep a
ResizeObserver calling `u.setSize({width, height})` from
`entry.contentRect`, and give the chart wrapper a CSS `minHeight`
(e.g. 160px) so the flex chain can never collapse to zero. The observer
may fire before layout settles — guard with the minHeight floor.

### 4. Plot content bleeds into the card's footer/legend

uPlot's `.u-over` layer (canvas + axes) is `position: absolute` but ships
with NO inset, so inside a flex column it participates in normal flow
AFTER the unused `.u-under` underlay — the underlay consumes the card
height and shoves the canvas/axes down onto the legend footer (user
report: "graph leaking into the legend area"). Fix in app CSS, not
uPlot's stylesheet:

```css
.uplot .u-over  { position: absolute; top: 0; left: 0; width: 100%; height: 100%; }
.uplot .u-under { position: absolute; inset: 0; width: 100%; height: 100%; }
```

Plus `overflow-hidden` on the chart's flex container
(`relative min-h-0 w-full flex-1 overflow-hidden`). Verify by comparing
`canvas.getBoundingClientRect().bottom` to the footer's top — they must
touch with zero overlap.

### 5. Startup: line hugs the right edge until the window fills (FINAL FIX: zero-fill)

Pinning the x-axis to `[now - windowMs, now]` regardless of how much data
exists puts a fresh panel's ~30s of data into the right ~3% of the plot.
First attempt anchored the window to the data span and expanded it as
history accumulated — but the user rejected that: a monitoring tool must
not wait to accumulate history, and with a 24h window it would draw
NOTHING until 24h of uptime. The accepted behavior (user directive, 2026-08):

> "If there is no information for a period of time in the past for the
> selected snapshot it should just assume 0 or no data and still draw the
> line."

Implementation that satisfies it:

1. **Always** show the full selected window: `const left = right - windowMs;`
2. **Zero-fill the window head** in the data builder: when the first
   sample lands later than `fromMs` (collector younger than the window),
   synthesize a `{x: fromMs, in: 0, out: 0}` point so the line starts at
   the left edge at 0 and rises where real data begins.
3. **Drop the stale band for head/tail regions** in the interval
   computation — only genuine holes BETWEEN samples get shaded; head is
   zero-filled, tail is the live edge.

Nuance that keeps the quality contract: only "not started yet" is
zero-filled. Genuine mid-stream gaps (timeouts, reboots, counter resets)
stay NaN so uPlot draws a gap — a device that stopped responding must not
look like "0 traffic".

Verification: with a collector ~30s old on a 5m window the line spans
~95% of the canvas width (pixel-scan first/last colored column), rising
from the bottom-left.

### 6. "Empty-state" markers must look neutral, not alarming

Shaded no-data/stale regions drawn with a bright series color (e.g. the
orange `--chart-4`) read as an alarm on a fresh collector, where the
pre-first-sample part of the window is legitimately empty. Use a neutral
tone (`--muted-foreground`) for stale/absent bands.

## The "legend live but plot empty" diagnostic

Footer stats updating while the canvas shows gridlines but no series line
is NOT a data problem: the legend reads from the same buffer that feeds
uPlot, so a live legend proves `redraw()` runs and samples exist — the
defect is in the window computation, scale, or data arrays.

The trap: a legend fed by REST history backfill can LOOK live while the
WebSocket is actually down. Check the backend's own access log for stream
connections (`grep 'GET /api/v1/stream'` on the collector) — zero stream
GETs with history GETs present means the WS never connected and the
legend is stale backfill. Then verify the served bundle hash matches
`dist/` (stale cache runs old code), and if still ambiguous, instrument
`redraw()` with a debug hook (`window.__dbg = {bufferLen, xLen, left,
right, firstSample, lastSample}`) readable from the browser console.

### 7. Default-layout changes never reach existing users

Users with the old panel layout persisted in localStorage keep seeing the old
broken layout after a code fix. First-run adoption logic must only run when
nothing is persisted, and layout-schema changes should bump the storage key
(e.g. `stm.dashboard.panels.v1` → `.v2`).

### 8. New devices/series never get panels after the first session

User-corrected (2026-08): "I added a second device, it is not visible drawn…
the persistence doesn't add a device even though it is in the devices.json."
Root cause: series adoption only ran on FIRST run (when localStorage was
empty). Once panels persist, anything new in the config — a device added to
devices.json — is invisible forever, no matter how correct the collector is.

**Fix: incremental adoption with a known-series registry.**

- On every load, after the series fetch, adopt any series that (a) no panel
  binds AND (b) the dashboard has never seen before — create a panel in a
  free slot (`findFreeSlot`, no overlap).
- The registry (`stm.known_series.v1`, a JSON array of IDs) records what
  has been seen, so a panel the user deliberately deletes does NOT resurrect
  on the next reload — only genuinely new series get panels.
- Keep the in-memory registry as the source of truth with localStorage as
  best-effort persistence (SSR/tests have no storage), and expose a test
  reset hook (`resetKnownSeriesForTest()`); otherwise tests leak registry
  state across cases (node test env has no localStorage).
- Collector must be RESTARTED after devices.json edits — there is no
  hot-reload until the CRUD phase. "Restart collector → refresh browser"
  is the expected workflow.
- Do not guess overlap/z-index: `findFreeSlot` already prevents overlaps;
  an invisible new device is an adoption problem, not a stacking one.

### 8b. Fresh-localStorage doubling: round-robin adoption binds each series N times

User-corrected (2026-08): after clearing cookies to force a full refresh, the
dashboard showed FOUR panels for TWO devices — every series drawn twice.
Root cause: first-run adoption bound the 4 stock panels with
`seriesIds[i % seriesIds.length]`, so with 2 series, panels 1 and 3 got
series A, panels 2 and 4 got series B.

**Fix: one panel per series, no wrapping** — `panels.slice(0, seriesIds.length)`
then bind `seriesIds[i]` to panel `i`. Series beyond the stock panel count are
tiled by `adoptNewSeries` (runs right after) into free slots. Regression test:
2 series → exactly 2 panels with `['devA/eth1', 'devB/eth1']`.

The "already adopted?" check must not rely solely on reading the persisted
key: in SSR/test environments `localStorage` is absent, `persist()` no-ops,
and a second call would re-adopt. Guard with an in-memory flag
(`let firstRunAdopted = false`, set on adoption, reset in `resetPanels()` /
test hooks) alongside the storage read.

### 8c. Collector-side half of "device not visible": keyless series IDs collapse

The frontend adoption fix is only half the story — the collector can emit
bogus series IDs. Series IDs built as `deviceID + "/" + stable_key` produce
`device/` (empty suffix) when an interface has only `if_index` and no
`stable_key`; EVERY keyless interface then lands in the SAME ring and
overwrites each other's samples (verified: 3 configured interfaces → 1
series in `GET /api/v1/series`).

**Fix:** fall back to `strconv.Itoa(ifc.IfIndex)` when `stable_key` is empty,
so `if_index`-only configs still yield unique series IDs. Quick probe: fetch
the series list and check for trailing-slash IDs (`dev/`) — one bogus series
for N interfaces means the key resolution is broken.

## Adaptive window: ~400 samples of the device's poll cadence

User directive (2026-08): "get rid of the time selection for now and just
have the view default to 400 samples of the poll interval." The per-panel
time-window dropdown was REMOVED; the graph window is now derived from the
data itself:

- **`windowMs = clamp(effectiveSpacing × 400, 1m, 24h)`** where spacing
  normally comes from the MEDIAN gap between consecutive sample timestamps
  (robust to occasional timeout outliers, unlike the mean). For a cold probe
  with exactly one retained sample, bootstrap from that sample's finite positive
  canonical `interval_ms`; only fall back to 5m when neither source exists.
- Consequences: a 1s-polled link shows ~6m40s; a 30s-polled one ~3h20m.
  Zero-fill only truly unavailable head time; do not let a one-sample probe wait
  for the second live sample before requesting retained history.
- **Buffer capacity becomes sample-count-based, not duration-based**:
  520 = 400 drawn + margin, regardless of window — an adaptive window makes
  `ceil(windowMs/1000) + margin` capacities wrong (a 24h window would demand
  86k+ samples the graph never draws).
- **Backfill, x-domain, and recovery snapshots must share the adaptive
  window.** Fetching only a nominal 5m fallback and then drawing
  `medianSpacing × 400` leaves the viewport partially populated despite a full
  collector ring (3s cadence gives exactly 25%). Never pass the point count
  `400` to a `windowMs` setter; that requests 400 milliseconds. Use the
  effective duration and load
  `references/history-window-and-refresh-coordination.md` for the verified
  bootstrap and diagnostic workflow.
- Tests worth keeping: median spacing of a regular cadence, outlier-gap
  immunity, `null` for <2 samples, window = 400 × cadence, clamp bounds.
- UX pattern: when the user asks to simplify a dashboard control, removing
  the control and deriving the value from the data (or config) is preferred
  over keeping a dead selector — fewer knobs, same behavior.

## Verification: objective checks, not vision

Vision/description models systematically misread canvas-rendered charts
("compressed at bottom", wrong label values/positions, hallucinated layout).
uPlot draws axes, ticks, gridlines, and labels as canvas pixels — there are
NO `.u-y` / `.u-tick` / `.u-gline` DOM elements to measure.

Objective recipes:

1. **Pixel-scan the canvas** for gridline distribution:

```js
const canvas = document.querySelector('.uplot canvas');
const ctx = canvas.getContext('2d');
const { width: W, height: H } = canvas;
const img = ctx.getImageData(0, 0, W, H).data;
// For each row, count non-background pixels across the plot width;
// cluster consecutive rows into lines. Healthy zero-anchored chart:
// lines span ~full height (e.g. rows 0..442 of 449). Broken chart:
// lines cluster in the bottom ~75px.
```

2. **Measure wrapper vs canvas size**: `.uplot` rect and
   `canvas.width/height` should both match the card's content box.
   A mismatch means the mount-time fallback height stuck.

3. **WS liveness from the backend side**: API/collector access logs showing
   stream GETs plus `ss -tnp` ESTAB entries beat client-side status labels,
   which can lag or lie after a backend restart. A legend updating from
   REST backfill can look "live" while the WS is actually down.

4. **Check the served bundle is the new build**: `performance.getEntriesByType('resource')`
   and the `script[src]` hash vs the built `dist/` hash — stale cached
   pages silently run old config (wrong WS port, old layout).

## Renderer swaps: keep the data layer the contract

Replacing a chart engine (uPlot → dither-kit / Recharts / visx / …) is a
renderer decision, not a data decision. Split the work so behavior cannot
silently regress:

1. **Both renderers consume the SAME pure data builder** (typed arrays /
   rows derived from the shared buffer store), never their own windowing,
   gap, or unit logic.
2. **Lock the shared contract in tests on the data builder**:
   window-head zero-fill, mid-stream gaps stay NaN (never fabricated
   zeros), raw-bps units out, out-rate precedence, stale-band boundaries.
   Then add a **renderer-boundary gap test** for every adapter: a correct
   builder can still become `NaN → null → 0` in row conversion/band scaling,
   turning a genuine gap into a baseline plunge. Data-builder tests prove
   the shared arrays; adapter/painter tests prove each engine honors them.
3. **Ship a validated runtime selector when users need both engines.** Keep
   `VITE_RENDERER` as the initial default, but let a persisted global
   `uplot|dither-kit` preference choose the mounted renderer in the same build.
   Validate stale localStorage values and default to the conservative engine.
   Start global rather than per-panel so comparisons are consistent; see
   `references/renderer-parity-and-panel-grid.md` for the verified store/UI
   pattern and remount/history-request caveat.
4. **Verify live in the browser** before declaring parity: colors, y-anchor,
   full-width data, per-panel footer values, runtime switch, and persistence
   after reload. A successful selector is not parity by itself: timestamp
   geometry, stale bands, tooltip/crosshair behavior, accessibility, and
   high-panel-count performance remain explicit gates.

Engine-specific notes from the dither-kit prototype (2026-08):
- dither-kit installs via the shadcn registry (`shadcn add <url>/r/dither-kit.json`),
  zero npm deps (d3 scales + canvas painter vendored).
- It targets **React 19**'s `use()` context API — the consuming app needs
  React 19 (or a `useContext` shim on the vendored files). Its y-scale
  always includes zero; x is index-based, not epoch-time.
- It renders through React reconciliation (per-store-revision rows rebuild),
  unlike uPlot's imperative canvas — at 16+ panels × 1 Hz, memoize row
  derivation or the prototype will not scale to 256 series.
- The dither aesthetic costs bundle size (~55 kB gzip with the renderer
  included) and adds a regular dot/halftone pattern to fills that reads
  as "grainy" — confirm with the user before swapping a production NOC view.
- The user may want to tune the dither style themselves; the knobs are in
  the vendored package (colors in `palette.ts`, texture in
  `dither-paint.ts`, fill/line variants + bloom on the chart root) — full
  file/line map in `references/dither-kit-style-knobs.md`.

## Capping draw points: bucket-max decimation

A live WS stream fills the browser buffer at poll rate (1 Hz), so a 24h
window holds 86,400 raw samples per series and every renderer draws every
one. Backend history downsampling (`resolutionForWindow`: 1s for ≤2h
windows, 1m beyond) only helps the history FETCH — it does nothing for
live-accumulated samples. Fix in the SHARED data builder so both
renderers benefit:

- **Cap at `MAX_GRAPH_POINTS = 400`** per window regardless of interval.
  Short windows (1m/5m) pass through untouched; only large intervals thin.
- **Bucket-max, never averaging**: each bucket emits its highest-rate
  sample. Averaging buries spikes — a 7 Gb/s burst must survive a 24h
  view (NOC operators watch peaks). When multiple series share a bucket,
  score by `max(|in|,|out|)` (or track per-series peaks), NOT the sum —
  scoring `|in|+|out|` drops one series' true peak whenever the other is
  busier in the same bucket. Also guard against adjacent buckets emitting
  the same sample twice (overlapping `floor`/`ceil` bucket ranges produce
  duplicate x values).
- **Gap runs preserved verbatim**: split the series into usable/gap runs
  at NaN boundaries; decimate ONLY usable runs, re-emit gap runs as NaN.
  Bug to avoid: a run-splitter that does `start = i + 1` on gap (skipping
  NaN samples) silently erases mid-stream gaps from the output — the line
  looks continuous across missing data. Gap runs must be recorded as
  runs, not skipped.
- Allocate buckets proportionally across USABLE samples only (a gap-heavy
  window still gets ~400 useful points) and preserve the first x so the
  window edge stays anchored (bucket picks may shift the last x).
- Tests: 86,400 samples → ≤400 out, pass-through under the cap,
  single-sample peak inside a large bucket survives, NaN gap survives
  decimation, integration through `buildGraphArrays`.

## Panel grid interaction suite (drag/snap/swap/persist)

Dashboard panel layout operations belong in the store as pure, testable
functions — the same discipline as the data layer:

- **Collision-aware move**: snap to integer grid cells, clamp `x` to
  `GRID_COLUMNS - w`, and push overlapped panels to `findFreeSlot` (they
  keep size, shift to first free slot). Property-test: after ANY move of
  ANY panel, no two panel rects overlap.
- **Swap**: exchange two panels' positions (two-click affordance: arm ⇄,
  then click target; highlight the armed panel with an amber ring).
- **Resize**: bottom-right corner handle dragging with live grid-cell
  rounding (`Math.round(dx / (cellPx + gapPx))`); clamp to min/max.
- **Export/import**: layout serialized as versioned JSON
  (`{version: 1, panels: [...]}`), import validates shape, filters invalid
  entries, clamps out-of-bounds positions, replaces layout on success.
- **Persistence**: localStorage via the store; import/export rides on top
  of the same persisted shape.
- Drag gestures: pointerdown on the panel header records the origin in a
  ref (not state — state churn breaks pointermove math), window-level
  pointermove/pointerup listeners, 6px movement threshold to distinguish
  click from drag, `e.preventDefault()` so text selection can't hijack it.

## Concurrent collaborator / commit safety

Canvas/dashboard work often happens while another agent or the user is editing
the same feature branch. Treat an active commit as a shared critical section:

1. If the user says they are in the middle of a commit or says not to make
   changes, stop **all writes, commits, rebases, and pushes immediately**. A
   read-only source-location answer is safe; do not finish a "small" patch
   first.
2. Before resuming, check `git status`, fetch the tracked branch, and compare
   local/remote divergence. Status captured before the collaborator's commit is
   stale evidence.
3. If a remote commit lands mid-task, inspect its complete diff before
   integrating. Preserve it as-is, identify file overlap, then rebase/autostash
   only your isolated changes on top; never force-push over it.
4. Rerun tests, typecheck, lint, production build, and the relevant live canvas
   interaction after integration even when Git reports no textual conflict.
   Persisted panel titles/layout can change behavior without touching the
   renderer file.
5. Verify the remote head again before push. If it advanced twice, repeat the
   inspection rather than assuming the second change is harmless.

## Other Gotchas

- `pkill -f '<binary>'` can match and kill the invoking shell when the
  pattern appears in the shell's own command line. Use
  `pkill -x -f` with an exact pattern, or kill by PID.
- A collector/backend bounced mid-session leaves client WS status stale
  ("reconnecting") even after the backend is healthy — hard-reload the
  page (bypass cache) before concluding the client is broken.
- Multiple browser tabs each open their own WS — a status read from one
  tab may describe a different connection than the one serving the data.
