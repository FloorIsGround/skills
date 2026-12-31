# Renderer Parity & Panel Grid — Verified Recipes (SNMP-AGG, 2026-08)

Concrete implementations from the uPlot ⇄ dither-kit prototype branch
(`feat/dither-kit-proto`) and the panel interaction suite. Both live in
the same repo that built the zero-fill/y-anchor fixes; the tests below
are the behavior contracts that must survive any renderer swap.

## Parity contract tests (graph-data.test.ts)

Fixture helper: `sample(sampledAt, rateBps, seq, outRateBps?)` builds a
minimal `Sample` with `quality: 'good'`, `rate_bps` (nullable), and
`out_rate_bps` (nullable). Cast through `as unknown as Sample` since
graph-data only reads `sequence`, `sampled_at`, `rate_bps`,
`out_rate_bps`.

Assertions that lock behavior (both engines consume `buildGraphArrays`):

1. **Window-head zero-fill with cadence hold**: first samples at `T0+10s`
   and `T0+30s`, each declaring `interval_ms = 1000`, window
   `[T0, T0+60s]` → points at `T0` (zero), `T0+9s` (zero hold), then
   both real samples (length 4). Prefer the sample's declared interval over
   observed timestamp spacing; the latter may include missed polls. The hold
   point prevents an interval-end step path from applying the first observed
   rate across the collector's entire pre-start window. No synthetic points
   are added when the first sample is already at the window start (length 1).
2. **Mid-stream gaps stay NaN**: sample → null-rate sample → sample
   yields `Number.isNaN(data.in[1]) === true` — never a fabricated 0.
3. **Raw bps out**: values pass through unnormalized (e.g. `7_210_000_000`).
4. **out_rate_bps precedence** over the primary rate.
5. **visibleIntervals**: head region is NOT shaded (zero-filled), but a
   **sequence hole** (seq 1 then seq 3 — sample 2 never arrived) produces
   an interval exactly `[t(last), t(next)]`. Gap detection is
   SEQUENCE-based (`next.sequence > cur.sequence + 1`), not time-based —
   a 30s timestamp gap with consecutive sequences is NOT a hole.

## Layout store functions (panels-store.test.ts)

- `rectsOverlap(a, b)`: AABB overlap; edge-touching is not overlap.
- `movePanelSnap(id, x, y)`: round → clamp x to `[0, GRID_COLUMNS - w]`,
  y ≥ 0 → move target → relocate any panel now overlapping to
  `findFreeSlot`. Property test: for every panel × (x ∈ {0,3,6,9,11},
  y ∈ {0,2,5}) move, no two rects overlap afterward.
- `swapPanels(idA, idB)`: exchanges `position` objects.
- `exportPanels()` → `JSON.stringify({version: 1, panels}, null, 2)`;
  `importPanels(json)` accepts either the versioned object or a bare
  array, filters invalid entries through `isPanelConfig`, clamps
  positions, returns imported count or `null`.
- `pxToCells(deltaPx, cellPx, gapPx = 12)`: `Math.round(deltaPx / (cellPx + gapPx))`
  — adds the gap back so a drag of one cell+gap lands on the next cell.
  Cell width from the grid rect:
  `(rect.width - GRID_GAP_PX * (GRID_COLUMNS - 1)) / GRID_COLUMNS`.

## Drag gesture pattern (App.tsx)

- `pointerdown` on the panel header (edit mode only, `e.button === 0`):
  `e.preventDefault()`, record origin in a **ref** (`dragOffsetRef`), add
  window-level `pointermove`/`pointerup`.
- pointermove: compute dx/dy from the ref origin, `6px` threshold to skip
  clicks, call `movePanelSnap` per move event (cheap: store round-trip).
- pointerup: remove listeners, clear drag state.
- Resize handle: same pattern with `start = {x, y, w, h}` captured at
  pointerdown; `resizePanel(id, clamp(start.w + dw), clamp(start.h + dh))`.
- `stopPropagation` on the resize handle so it doesn't start a drag.

## Dither-kit engine facts (for the swap decision)

- Registry: `https://tripwire.sh/r/dither-kit.json` (deps: area/bar/pie/
  radar charts + avatar/button/gradient — the "everything" bundle).
- `LineChart data config` + `<Line dataKey>`, `<Grid>`, `<XAxis>`,
  `<YAxis tickFormatter>`; colors are named: `green|blue|purple|pink|
  orange|red|grey`.
- Requires **React 19** (`use()` from "react"); project was on 18.3.1 →
  upgraded `react`/`react-dom` to 19.2.8 + `@types/react@^19` — all
  existing uPlot/radix/nanostores code kept passing.
- y-scale always includes zero (`lo = Math.min(0, min)`). Cartesian area/line
  charts can opt into timestamp-proportional geometry with `xDataKey` plus an
  explicit `xDomain`; hover lookup, canvas resampling, markers, and explicit
  X-axis tick values must all use the same continuous scale. Validate that x
  values are finite and monotonic before enabling the continuous path.
- Perf: React reconciliation per revision; `animate={false}` is expected for
  live streaming; rows must be memoized for 16+ panels. Treat the device/window
  inputs and the specific buffer revision as memo dependencies — omitting the
  window silently leaves stale rows after a layout/import change.
- Bundle: both engines can ship in one production build. A validated runtime
  selector is preferable when users need direct comparison; lazy chunks can be
  added later if loading both engines becomes material.

## Runtime renderer selector — verified production pattern

Use one global renderer preference first; per-panel selection is a later UX
choice, not a prerequisite for shipping both engines. A global selector keeps
all panels visually consistent and makes A/B diagnosis unambiguous.

```ts
type GraphRenderer = 'uplot' | 'dither-kit';
const STORAGE_KEY = 'stm.renderer.v1';

const normalize = (value: unknown): GraphRenderer | null =>
  value === 'uplot' || value === 'dither-kit' ? value : null;

const configured = normalize(import.meta.env.VITE_RENDERER) ?? 'uplot';
const renderer = atom<GraphRenderer>(configured);

function initRenderer() {
  let saved: string | null = null;
  try { saved = localStorage.getItem(STORAGE_KEY); } catch { /* optional */ }
  renderer.set(normalize(saved) ?? configured);
  renderer.subscribe((value) => {
    try { localStorage.setItem(STORAGE_KEY, value); } catch { /* optional */ }
  });
}
```

Rules learned from the working implementation:

1. Validate storage values before putting them in the typed store; stale IDs
   from an older build must fall back safely.
2. Keep `VITE_RENDERER` as the **initial default**, not the permanent
   compile-time branch. The persisted user choice wins after initialization.
3. Render the chosen engine at the same panel boundary so both consume the
   same IDs, window, buffer, footer contract, and shared data builder.
4. Verify both paths in one served build: switch Dither → uPlot, compare canvas
   counts/labels, reload, and confirm the preference survived.
5. Runtime switching may remount every graph and repeat history requests. That
   is acceptable for an occasional global choice, but do not place the control
   somewhere users will toggle accidentally; share/cache history before adding
   per-panel switching.
6. Do not call Dither “production parity” merely because the selector works.
   Track stale/no-data annotations, accessibility, and high-panel-count
   profiling as explicit gates. Timestamp-proportional geometry, wall-clock
   ticks, and nearest-sample hover must be verified together; implementing
   only timestamp-shaped labels over index positions is not parity.

## Burst-safe dither rendering contract

For sampled network rates, a production dither path should combine:

- an explicit series-composition choice. A useful operational presentation is
  inbound as a zero-anchored dithered area plus outbound as a one-cell thin line
  painted afterward in the foreground. A one-cell point per x column is not
  sufficient when adjacent values jump: join adjacent finite y cells with an
  inclusive vertical raster span, but reset after NaN so genuine gaps remain
  gaps. If both directions are areas, use ranked/envelope bands rather than
  overlapping fill curtains;
- interval-hold interpolation, with its time direction documented (`step-after`
  means the observed value occupies `[sample_i, sample_{i+1})`; rates timestamped
  at interval end require step-before). uPlot's equivalent is a stepped path
  with `align: -1`, paired with a cadence hold point before the first sample;
- no extrapolation outside the first/last positioned source samples when using
  an explicit time domain—unknown head/tail time must remain blank. Exact source
  columns own their source value even beside NaN neighbours; duplicate timestamps
  deterministically use the last row at that timestamp. Keep generic index-space
  resampling on its original arithmetic path so adding timestamp geometry does
  not introduce floating-point or single-category regressions;
- NaN preservation through row conversion, band construction, resampling, and
  the painter's finite guard;
- enough Cartesian backing columns to avoid a second lossy downsample. A useful
  guard is `backingSize(width, height, minCols = dataLength)` with a hard cap;
- peak-preserving reduction when samples exceed that cap. Plain
  `src[floor(t)]` resampling skips bursts.

For ranked bands containing negatives, partition the positive and negative
sides independently from zero. Sorting all raw values in one list causes the
positive band to span across negative territory and reintroduces overlap.

## Cadence-derived history must match the displayed domain

History-window bootstrap, one-sample `interval_ms` fallback, recovery-window
unit/race handling, and objective request-span verification are also summarized
in `history-window-and-refresh-coordination.md`. Renderer parity adds one
invariant: uPlot and Dither must call the same adaptive history loader and apply
the same final authoritative response; do not duplicate window calculations in
each renderer adapter.

If the renderer displays `medianSampleSpacingMs(samples) × MAX_GRAPH_POINTS`
but REST history fetches only a fixed fallback window, a slower poll cadence
produces a predictably underfilled graph even when the collector retains the
missing history. Example: a 5-minute fetch plus a 3-second cadence gives a
20-minute, 400-sample domain, so only 25% is populated.

Use one shared loader for every renderer:

1. Fetch the configured/fallback window to discover effective cadence.
2. Prefer median timestamp spacing; if only one sample is returned, bootstrap
   from canonical `interval_ms`.
3. If cadence is still unknown (zero usable samples), issue one bounded 24-hour
   raw-history request; a capped collector ring keeps the payload bounded.
4. Compute `max(configuredWindowMs, windowForSamples(response.samples))` and,
   when wider, issue one expanded request with the same right edge. Apply only
   that authoritative response; do not visibly merge the partial probe first.
5. If the optional expansion fails, fall back to the usable initial probe rather
   than turning a partially populated graph into an empty one.
6. Promote the WebSocket recovery snapshot window to the resulting adaptive
   span after history resolves. Panel-store synchronization must also promote,
   not overwrite, or unrelated panel mutations can erase that adaptive span.

Keep history cadence discovery at raw resolution even if the server later adds
downsampling; otherwise a `1m` aggregate response becomes indistinguishable
from a true one-minute collector cadence. Keep units explicit:
`setSeriesWindow()` accepts milliseconds; passing `MAX_GRAPH_POINTS` (for
example `400`) accidentally requests a 400 ms recovery snapshot. Regression
tests should include the exact 3-second / 5-minute / 20-minute case, one-sample
`interval_ms`, zero-sample discovery, expansion failure fallback, and repeated
panel synchronization after cadence promotion.

## Replay frames must not replace full history

A startup race can look like a browser-cache bug: history briefly renders,
then the graph collapses to one or two recent samples; a card refresh restores
it. Check whether the WebSocket protocol reuses the same frame type for both
full snapshots and replay tails.

If a short replay response is passed to an authoritative snapshot merge, it
will delete older REST history. Preserve the distinction at the protocol and
client-state layers:

- add an explicit, backward-compatible reply discriminator such as
  `response_to: "snapshot" | "replay"` when one wire frame type serves both;
- full snapshot / buffer-rotation recovery: replace the authoritative range,
  preserving only a newer live tail;
- replay response for a pending sequence gap: merge by sequence into the
  existing buffer, retaining older history and newer live samples;
- for rolling upgrades, fall back to a pending-replay marker only when the
  discriminator is absent;
- classify the frame before clearing replay state, and let an explicit full
  snapshot supersede/clear a stale marker;
- clear abandoned markers on disconnect/recovery so a later full snapshot is
  not accidentally treated as a replay.

Do not rely solely on a boolean pending marker when multiple responses can be
in flight: an unrelated snapshot may consume it first, and a dropped replay
can leave it stale. A wire discriminator makes response semantics stable under
reordering while the marker fallback preserves compatibility with older
collectors.

Regression-test both layers:

1. Populate ~400 REST-history samples, append the newer live sample that
   exposes a sequence gap, then merge the overlapping replay tail; assert old
   history remains, duplicates collapse, `lastSequence` is monotonic, and
   capacity is still enforced.
2. Exercise store-level routing with explicit replay/full discriminators, an
   absent discriminator plus pending-marker fallback, and an explicit full
   snapshot clearing a stale marker.
3. Live-probe the server and verify requested snapshots and replay replies carry
   the expected discriminator values.

Browser QA should reload repeatedly and verify graph occupancy, not merely that
canvases exist.

## Per-panel Dither inspection controls

For high-frequency operational charts, pause must freeze only the selected
panel's **derived view** (`rows`, x-domain/ticks, and stats), never pause the
shared WebSocket buffer. Keep computing a separate live view while paused so
refresh can advance that one snapshot to the latest buffer and resume can drop
the snapshot immediately. Point hover should drive all three surfaces from the
same row index: crosshair/colored markers, floating timestamp + in/out readout,
and footer current values. Average/max values come from the same displayed
(live or frozen) view so a paused chart cannot show live stats under frozen
pixels.

Key the stateful chart implementation by its complete binding (`seriesIds` plus
`windowMs`) so a panel rebind cannot retain a phantom parent hover or resurrect
an old frozen snapshot when it later returns to a previous series. Parent hover
state and the canvas controller are separate: resume/refresh must both clear the
parent index **and remount/reset the chart controller**, otherwise the footer can
return to current values while a stale crosshair remains painted.

A practical refresh split is: paused refresh advances that frozen card to the
latest continuously collected buffer without resuming; live refresh performs
the REST history resync for the IDs bound to that panel. Starting REST refresh
while paused and freezing before its promise completes makes the fetched history
invisible to the paused card. Guard overlapping history requests with both a
generation token and effect-cleanup cancellation; otherwise superseded or
post-unmount promises can apply stale history. Remember that the underlying
buffer is shared: live refresh is panel-scoped by requested IDs and inspection
state, but duplicate cards bound to the same canonical series necessarily
observe the same merged history.

Prefer a lightweight traffic-specific DOM readout when the generic Dither
`Tooltip` is not already in the bundle. Importing its animated implementation
can pull `motion/react` into an otherwise static operational dashboard (observed
cost: about 134 kB minified / 44 kB gzip). Verify the point readout against the
footer values in-browser, exercise pause → refresh-while-paused → resume, and
check accessible button labels plus console errors.

Presentation checks verified alongside this pattern:

- Deduplicate adjacent formatted X labels (`HH:MM`) after candidate tick
  generation; two different timestamps may format to the same minute.
- All-zero domains need precision-aware sub-unit labels (`0, 0.2, …, 1`), not
  integer rounding that produces `0, 0, 0, 1, 1, 1`.
- Keep the conservative engine available until the dither parity matrix passes;
  a visually successful burst panel is evidence, not the whole parity claim.
