# Dither-kit ranked-area composition and gap parity

Use this when two absolute time-series are visually layered with dithered fills and the lower boundary must remain readable. This is an overlap-composition problem, not ordinary stacking.

## Diagnostic: data difference vs renderer difference

Before changing the painter, compare each panel's raw window:

- count, min/median/mean/max, zero count, invalid count;
- coefficient of variation or median absolute step;
- relative magnitude of the two series;
- per-panel Y domain and whether it is independently auto-scaled.

A steady high-rate panel and a bursty near-zero panel should look different. Independent zero-anchored auto-scales make low absolute bursts occupy substantial vertical space. The renderer can still exaggerate the difference through narrow glow bands, low-resolution pixel scaling, static overpaint order, or invalid-to-zero coercion.

## Why a dither `Line` can look chopped

In the vendored continuous canvas, `Line` uses a narrow floor such as `top + glow` rather than the zero baseline. Isolated one-sample bursts therefore become thin vertical needles with a short dither curtain. If the intended design fills to zero, the semantic primitive is an area, not a line with glow.

Simply replacing two `Line`s with two `Area`s is incomplete: both areas overlap, and whichever series is painted later can hide the lower boundary.

## Ranked/envelope area composition

Desired absolute geometry for two valid positive values `a` and `b` at each X column:

```text
high = max(a, b)
low  = min(a, b)

[0, low]    -> fill using the lower series' color
[low, high] -> fill using the higher series' color
```

Then draw outlines separately:

1. higher outline;
2. lower outline last, so the lower boundary is always visible.

At crossings, interpolate the crossing position and swap ownership there. Stable per-column tie-breaking avoids shimmer at equal values.

Prefer an explicit API such as `overlapMode="ranked"` or `overlapMode="envelope"`. Do **not** implement this with `stackType="stacked"`: ordinary stacking graphs `a + b`, changes the Y maximum, and destroys the absolute-value meaning. Ranked composition keeps the domain bounded by `max(a, b)`.

An equivalent back-to-front implementation paints the higher full area first and the lower full area second, but translucent dither cells can leak the rear color through the foreground. Explicit non-overlapping bands are cleaner and avoid muddy blending.

## Missing-value contract through the renderer

A shared graph builder may correctly emit `NaN` for missing/unusable samples, yet the renderer can silently break parity:

```text
NaN -> React row null -> numeric helper returns 0 -> baseline plunge
```

Audit the complete chain. Default/non-stacked band construction must preserve invalid values as gaps rather than coerce them to zero. Use separate numeric policies where necessary:

- absolute/default mode: invalid remains a gap sentinel;
- stacked mode: define explicit missing behavior rather than inheriting d3's zero coercion;
- resampling: never interpolate across a gap run;
- painter: both missing means no columns painted; one valid means draw only that series.

This is a renderer-level parity test, not only a data-builder test. A passing `buildGraphArrays` gap test does not prove the canvas respects the gap.

## Time geometry parity

Timestamp labels do not make a time scale. If geometry uses `scalePoint(index)` and the axis merely formats `row.t`, irregular cadence and missing intervals are still spread evenly. Verify separately:

- label content;
- label/tick placement;
- point geometry based on epoch time;
- hover/index lookup based on the same time geometry.

## Smoothing without hiding NOC spikes

Avoid moving averages as a cosmetic fix; they suppress peaks operators care about. Prefer:

- full ranked-area fills for visual continuity;
- a separate full-resolution or device-pixel-ratio outline layer above the low-resolution dither fill;
- gap-aware interpolation;
- pixel-column min/max or peak-preserving reduction when data exceeds available columns.

Keep the dither fill coarse if desired, but do not force the identity-carrying stroke to the same low backing resolution.

## Verification matrix

Tests should cover:

1. fixed ordering (`a < b` for the whole window);
2. one crossing with interpolated ownership swap;
3. rapidly alternating ordering without stale paint order;
4. equal values with deterministic tie handling;
5. one series missing while the other remains valid;
6. both series missing, producing a true gap;
7. zero values;
8. Y maximum equals `max(a, b)`, never `a + b`;
9. irregular timestamps retain proportional spacing;
10. pixel/geometry assertion that the lower outline is painted last and remains visible.

## Minor presentation checks

- All-zero domains can generate several distinct numeric ticks that collapse to duplicate formatted labels (`0, 0, 0, 1, 1`). Use precision-aware formatting or a simplified empty/zero axis.
- A static config insertion order is not a foreground policy. Inspect `Object.keys(config)` and painter iteration before assuming z-order is data-driven.
- Density reduction (`sparse`) on later layers can reduce muddiness but cannot guarantee the lower line remains visible.