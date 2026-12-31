# Ranked Renderer Production Refinements (verified 2026-08)

These refinements were validated while promoting a dual uPlot/dither canvas
traffic dashboard from prototype to a production-capable selectable renderer.
They supplement the earlier ranked-band adversarial findings.

## Truthful visibility for equal values

A ranked layout naturally gives the later series a zero-height `[v, v]` band
when two values tie. Do **not** split tied values into artificial vertical
slices or add epsilon merely to expose both colors; that falsifies geometry.
Keep every top edge at the real shared value and stripe the coincident 1 px
outline by backing column (`x % tieCount === tieIndex`). Detect ties after
mapping to backing pixels with a sub-pixel tolerance (for example `< 0.5`).
Test equal nonzero rows, all-zero rows, and the pure stripe pattern.

## Interval direction and ranked crossings

Independently interpolating ranked band edges linearly causes overlap whenever
series swap rank. Enforce the invariant at the renderer boundary: ranked bands
must use a step mode unless raw values are resampled before ranking.

For SNMP rates averaged over the poll interval **ending** at each sample
timestamp, step-before is the honest mapping: sample `i+1` occupies the visual
interval `(i, i+1]`. Step-after shifts the burst one polling interval late.
Document the direction in the public series API and regression-test it.

## Backing geometry without restart churn

At least one backing column per source sample prevents a second lossy resample
from dropping one-sample bursts. A growing startup window can otherwise change
canvas width on every sample and restart the RAF loop, recreate offscreen/bloom
canvases, and reset easing. Quantize requested backing columns (for example,
round up to multiples of 16) before the hard cap. Also ensure
`animate={false}` sets geometry easing to 1 rather than continuing to chase
live targets.

## Series-local memoization

A global immutable buffer map can update for any series. Components may still
subscribe to that map, but expensive row derivation should depend on the two
panel-specific buffer object identities. Unchanged buffers retain identity
across a flush, so unrelated traffic causes a cheap render but not a 400-row
rebuild in every panel. Include panel binding and window inputs as dependencies.

## Peak-safe non-overlapping decimation

Use non-overlapping integer bucket boundaries:

```ts
const start = runStart + Math.floor((bucket * length) / bucketCount)
const end = runStart + Math.floor(((bucket + 1) * length) / bucketCount)
```

This prevents adjacent buckets from selecting the same timestamp. For a shared
in/out representative, score with `max(abs(in), abs(out))`, not the sum; summed
activity can hide a larger directional peak. When strict preservation of both
directions is required, emit separate per-series representatives within the
point budget.

## Gap and preference parity

- If a stack library requires numeric zero placeholders, restore every missing
  series point to `[NaN, NaN]` after layout. Tooltip adapters render gaps as
  `—`, never fabricated `0` or literal `NaN`.
- A runtime renderer preference should validate stale storage values, initialize
  idempotently, and persist only after an actual store change. Nanostores
  `subscribe()` emits immediately; skip that first emission so a build default
  is not frozen into localStorage as an explicit user choice.
- Live verification should switch both engines in one served build, reload to
  confirm explicit persistence, count the expected renderer DOM/canvas nodes,
  and check the browser console for errors.
