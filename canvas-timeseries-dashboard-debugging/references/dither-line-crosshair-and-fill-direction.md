# Dither Line, Crosshair, and Fill-Direction Contracts

Verified presentation rules for vendored canvas/dither time-series renderers.

## Connected thin lines

A thin line that paints only one cell per backing x column reads as scatter
when adjacent samples jump vertically. For each finite current y, paint an
inclusive vertical span from the previous finite y to the current y. If either
side is NaN, start a new one-cell segment instead of bridging the data gap.
Keep this path separate from dithered area curtains.

## Hover crosshair

Paint one neutral, full-height x column once per hover frame, then add small
colored point blocks at each finite series value. Do not paint a separate
series-colored curtain from each value to the baseline: those marker curtains
look like additional traffic bars. Objective check: pixel-scan the snapped
hover x and confirm every backing row is painted.

## Per-series gradient direction

Direction is a series property, not a global painter flip:

- `down`: strongest density at the value boundary, dissolving toward the
  zero/band baseline;
- `up`: original inverse field, strongest toward the baseline.

Thread the setting through the series registration/context, include it in the
canvas repaint signature, and default it for every registrar (including bars)
so a new required series field does not break unrelated components. Unit-test
normalized density at positions 0 and 1. A useful operational composition is
inbound as a green downward-fading area and outbound as a connected blue thin
foreground line.

## Repaint and gap invariants

- Include `variant`, gradient direction, and line style in paint-cache keys.
- Preserve NaN through scaling/resampling/painter finite checks.
- Do not extrapolate outside positioned source samples.
- Verify a steady panel (continuity), burst panel (joined vertical changes),
  real gap (not bridged), crosshair height, light/dark contrast, and console.
