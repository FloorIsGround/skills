# History, Display-Window, and Refresh Coordination

Use this reference when a chart has historical data available but reload or
refresh initially paints only a fraction of the x-axis. This usually indicates
window-contract drift, not deletion.

## Signature symptom

- Collector ring/API can return enough old samples.
- Immediately after mount or refresh, only roughly 15–75% of the viewport has
  real data; live samples slowly fill the rest.
- Both renderers show the same behavior because they share the data/window
  builder.

## Root-cause formula

A common bug is requesting history with the nominal panel window while drawing
an adaptive sample-count window:

```ts
historyFrom = now - panelWindowMs
visibleWindowMs = medianSampleSpacingMs(samples) * targetPointCount
```

The initially populated fraction is therefore approximately:

```text
panelWindowMs / (observedCadenceMs * targetPointCount)
```

For a nominal 5-minute fetch and a 400-sample graph:

- 1s effective cadence: `300 / (1*400) = 75%`
- 3s effective cadence: `300 / (3*400) = 25%`
- 5s effective cadence: `300 / (5*400) = 15%`

Poll latency matters: use actual sample timestamp spacing, not only the
configured interval. A configured 1s poll can have a ~3s effective cadence.

## Diagnose before changing rendering

1. Query the history API for the nominal window and a deliberately wider
   window. Record sample count, oldest/newest timestamps, total span, median
   timestamp gap, and missing count. Do not inspect or print SNMP credentials.
2. Compare the API's returned span with the chart's actual x-domain.
3. Inspect browser-buffer capacity and merge behavior. A full API response can
   still be sliced to a smaller frontend capacity.
4. Confirm whether the backend really implements `resolution`. An endpoint that
   merely echoes `resolution=1s|1m` but returns raw ring samples does no history
   downsampling; do not reason as if it does.
5. Check refresh variants independently: mount backfill, live-card refresh,
   paused-snapshot refresh, replay, and buffer-rotation snapshot.

## Correct contract

Compute one `effectiveWindowMs` and use it consistently for:

- REST history `from`/`to`
- renderer x-domain
- WebSocket snapshot/recovery requests
- frontend buffer capacity
- refresh behavior
- stats and missing/stale intervals

For a fixed-time UI, `effectiveWindowMs = panelWindowMs`. For a target-point UI,
`effectiveWindowMs = clamp(observedCadenceMs * targetPointCount, min, max)`.
Do not mix the two silently.

## Bootstrap pattern for adaptive windows

Adaptive cadence is unknown before any samples arrive. Use a bounded two-stage
load:

1. Capture one right edge (`toMs`) and fetch the configured/fallback window.
2. Estimate cadence from median timestamp spacing. If the response contains only
   one sample, fall back to that canonical sample's finite positive
   `interval_ms`; otherwise a slow-poll series can expand only after the second
   live sample and recreate the underfill.
3. Calculate `requiredWindowMs = max(configuredWindowMs,
   windowForSamples(probe.samples))`.
4. If wider, issue exactly one expanded request with the SAME `toMs`. Return and
   merge only the final authoritative response, not the partial probe first;
   this prevents a visible 25%-filled flash and avoids two snapshot merges.
5. Guard the entire loader with the component's request generation plus cleanup
   cancellation. A stale component must apply neither history nor recovery
   window metadata.

A backend alternative is a bounded `max_points` history request that returns the
newest N retained samples plus explicit actual start/end metadata.

## Shared-series recovery-window races

Multiple cards may bind the same canonical series. History promises can finish
out of order, so `setSeriesWindow(id, derivedMs)` in every completion is unsafe:
a shorter card can shrink a recovery window already required by a wider card.
Use two operations with distinct authority:

- panel synchronization **sets** the largest configured window among all bound
  cards, so panel removal/reconfiguration can intentionally reset it;
- successful adaptive history completion only **promotes** the value with
  `max(current, derivedMs)`.

This keeps buffer-rotation snapshots wide enough without making the setting
permanently monotonic after dashboard configuration changes.

## Unit trap: samples are not milliseconds

Never pass a point count to an API named `setSeriesWindow(..., windowMs)`:

```ts
setSeriesWindow(id, MAX_GRAPH_POINTS) // BAD: 400 becomes 400 ms
```

Convert using cadence (`targetPoints * cadenceMs`) or pass the already computed
effective window. This bug often appears only during replay/buffer-rotation
recovery and can return zero or one sample.

## Refresh semantics

- A paused refresh may advance the frozen card to the latest continuously
  collected browser buffer without resuming.
- A live refresh may perform REST resynchronization.
- If REST is started while paused, do not freeze the click-time view and then
  invisibly merge history behind it. Either await history before replacing the
  snapshot or intentionally define paused refresh as buffer-only.

## Objective live verification

Use browser resource timing to prove the request contract rather than inferring
it from labels:

```js
performance.getEntriesByType('resource')
  .map(e => e.name)
  .filter(url => url.includes('/history'))
  .map(url => {
    const u = new URL(url)
    return Date.parse(u.searchParams.get('to')) -
           Date.parse(u.searchParams.get('from'))
  })
```

A 1s cadence with a 5-minute probe should show `300000` followed by `400000`.
For Dither/canvas, scan non-transparent pixels by x column while excluding the
bottom baseline rows; the first meaningful data column should be near the left
edge when retained history is complete. Scanning all rows can produce a false
pass because a synthetic zero baseline itself spans the width. Verify both
renderers from the same production build and check browser console errors.

## Regression tests

- 5-minute nominal window, 3s cadence, 400-point adaptive target: history request
  must cover 20 minutes, not 5.
- A one-sample 3s probe must use `interval_ms` and still expand to 20 minutes.
- Both probe and expanded request share the exact same `toMs`; only the final
  response is returned/applied.
- If the configured window already covers the adaptive domain, perform only one
  request.
- Effective-window value passed to REST, renderer, and WS snapshot is identical.
- Point count is never interpreted as milliseconds.
- Expanded bootstrap runs at most once per binding/generation.
- Out-of-order history completion can promote but cannot shrink a shared-series
  recovery window; panel synchronization can deliberately reset it.
- Collector has full retained history -> initial graph covers the entire intended
  domain (or explicitly zero/no-data fills unavailable head time).
- Mid-stream missing samples remain gaps; broader history must not fabricate
  zeros.
