# Ranked-band & resample implementation review findings (verified 2026-08)

Verified during an adversarial review of a dither-kit traffic graph
(`AreaChart stackType="ranked"`, `interpolation="step-after"`, NaN gap
preservation, `backingSize(..., minCols = dataLength)`). Every claim below
was confirmed by running numerical probes against the real source — not by
reading alone. These are the failure modes that survive design-level
checklists and only show up in the actual band/resample code.

## 1. Equal values produce zero-height bands → the "higher" series is invisible

Per-row ranked bands assign `[floor, value]` with `floor` = previous value.
When two series tie (`in == out`), the later series gets `[v, v]` — zero
depth. The painter's `depth <= 0` branch draws only a 1 px border exactly
coincident with the other series' top edge. Verified:
`computeBands([{in:5,out:5}], keys, 'ranked')` → `out_bps: [[5,5]]`.

At idle (both series 0) **both** bands are `[0,0]` and the painter's
config-key iteration order means the second series fully overdraws the
first — one series is invisible on every idle/symmetric interface.

Fixes: split tie groups evenly around the value (`v·k/n` … `v·(k+1)/n`),
or give ties an epsilon slice; never let the second series be a degenerate
`[v, v]`. Add tests for `[{in:5,out:5}]` and `[{in:0,out:0}]`.

## 2. Ranked + linear interpolation re-creates the mud at every crossing

Bands are ranked per row, then `top`/`floor` are resampled independently
with the series' interpolation. With `linear`, a rank flip between samples
overlaps mid-interval. Measured probe: `in: 2→7`, `out: 5→3` resampled to
3 columns → middle column overlap of **71 px** (`in[71.1,156.4]` vs
`out[85.3,170.6]`). The overlap is exactly the mud the ranked layout exists
to prevent. Safe today only because the traffic graph passes
`step-after`; the library default is `linear`, so any other consumer gets
silent overlap.

Fixes: enforce the invariant (warn/throw on `ranked` + `linear`), or
resample raw values first and rank per column.

## 3. Ranked sort on raw value, not absolute value

Sorting `a.value - b.value` breaks the documented "absolute-value slice"
intent with negatives: `in=-5, out=-3` → in `[0,-5]`, out `[-5,-3]` (the
smaller-magnitude series is NOT drawn from zero), and `in=-3, out=5` makes
out span 8 units (|in| + |out|). Nil for traffic rates (≥ 0) but the
comment/code disagree. Sort on `Math.abs` or fix the doc.

## 4. Step-after holds each value one interval "late"

`out[c] = src[floor(t)]` paints sample i's value across `[i, i+1)` — the
staircase rises at the *next* sample's x-position. For interval rates
(rate averaged over the poll interval ending at the sample timestamp) the
honest mapping is step-before (`src[i+1]` over `[i, i+1)`). Combined with
the window-head zero-fill, a burst reads shifted right by one poll.
Defensible (the rate is only known at the sample), but the doc comment
should state the direction explicitly.

## 5. `resample` with cols < src.length discards peaks (nearest-by-floor)

`resample` picks `src[floor(t)]` per column — a burst peak landing between
two column boundaries is dropped, not preserved. The traffic graph avoids
this via `backingSize(width, height, dataLength)` (1:1 columns when
`dataLength ≤ MAX_COLS`), but any other consumer downsampling to `cols <
src.length` silently loses spikes. Use bucket-max inside resample, or keep
`minCols = src.length`.

## 6. JS gotcha: `?? 0` does NOT coalesce NaN

`cur.top[x] ?? 0` leaves NaN alone (nullish coalescing only replaces
null/undefined). This is *why* NaN gap columns survive into
`paintColumn`'s `Number.isFinite` guard and render as gaps. When reviewing
gap-preservation code, check that no `?? 0` / `|| 0` / `?? a` sits between
the NaN and the painter — a single one silently turns every gap into a
baseline plunge.

## 7. Data-layer decimation: per-series peak loss + duplicate x

`decimateRuns` bucket-max scores `|in| + |out|`, so a series' own true peak
can be discarded when the other series is busier elsewhere in the same
bucket (`in=10,out=8` mag 18 beats `in=1,out=12` mag 13 → out's 12-unit
peak lost). Adjacent buckets built from `s=floor(...)`/`e=ceil(...)` can
overlap and emit the same sample twice (probe: `x:[1,3,3]`). Fix: score by
`max(|in|,|out|)` or track per-series peaks; partition buckets
non-overlapping.

## 8. Lifecycle/performance traps seen in the same review

- **Canvas loop restart per revision**: sizing `cols` from `dataLength`
  (`backingSize(..., minCols)`) means every WS flush changes cols on narrow
  panels → the rAF loop effect (`[cols, rows]`) tears down and re-creates
  canvases + resets the easing `current` surface. Quantize `minCols`
  (e.g. round up to 16) or resize inside the loop.
- **Global revision token**: a single shared `$revision` atom makes EVERY
  panel re-derive rows when ANY series updates (P panels × N series row
  builds per flush). Memoize on the specific buffers' object identity
  instead.
- **`animate={false}` still eases**: `EASE = reduce ? 1 : 0.18` ignores the
  animate flag, so a live graph's surface is perpetually mid-ease (~100 ms
  behind). Gate EASE on `!animate` too.

## 9. Honesty of the ranked representation

Ranked keeps the Y domain at `max(a,b)` (never a fabricated `a+b` sum —
verified) and preserves peaks, but each higher series' filled area is
`value − lower value`, so the area visually understates its absolute
magnitude, and crossings read as the series swapping roles. The chart can
be misread as a stacked total. Add a legend/axis hint ("top edge = higher
rate, not the sum") where absolute area fidelity matters.

## Verification technique: numerical probes without touching the review target

Write the probe to `/tmp/probe.ts`, run from the project dir with the
repo's TS toolchain so aliases/vite config resolve:

```bash
npx vite-node /tmp/probe.ts
```

Import the real modules by absolute path, then assert the concrete edge
cases (ties, all-zero, NaN rows, crossings with both interpolations,
bucket boundaries). This confirms claims numerically before they go into a
review. When the working tree is being edited concurrently, snapshot the
state first (`stat -c '%y %n'` on the reviewed files, `git status`, full
`vitest run` + `tsc --noEmit`) and re-read files whose mtime is newer than
your last read before quoting line numbers — the tree can move under you
mid-review.
