# Dither-kit style configuration map (vendored, branch prototype)

All paths relative to `web/src/components/dither-kit/` in the SNMP-AGG repo
(`feat/dither-kit-proto` branch). The package is installed via the shadcn
registry and fully vendored — editing these files IS the way to restyle;
there is no npm package to configure.

## Where the look comes from

| Knob | File | What it does |
|---|---|---|
| Series colors | `palette.ts` (lines 15–37, `PALETTE`) | Per-color `{ fill, line, star }` RGB seeds. `fill` = the dither field hue, `line` = bright series stroke, `star` = sparkle. Valid color names: `green, blue, purple, pink, orange, red, grey`. |
| Dither texture | `dither-paint.ts` (lines 6–22) | `BAYER` = 4×4 ordered Bayer matrix (threshold table), `CELL` = css px per dither cell (2 = chunky pixels — the most likely "jarring" culprit), `MAX_COLS`/`MAX_ROWS` = backing-canvas bounds, `BORDER_ALPHA` = top-outline opacity, `OFF_TIER` = opacity of an "off" cell vs an "on" cell. |
| Fill style | `chart-context.tsx` (`AreaVariant`, `AreaGradientDirection`) | `variant` selects `"gradient"`, `"dotted"`, `"hatched"`, or `"solid"`. `gradientDirection="down"` makes density strongest at the value boundary and dissolve toward the zero/band baseline; `"up"` preserves the original inverse fade. Both are selected per series through `<Area>`/`<Line>`. |
| Line style | `chart-context.tsx` line 33 (`StrokeVariant`) | `"solid"` | `"dashed"` via `strokeVariant` prop. |
| Glow / bloom | `cartesian-root.tsx` props (lines 47–55) | `bloom` (BloomInput, default `"off"`), `bloomOnHover`, `animate` + `animationDuration`, `interactive`, `hovered`, `markerIndex`, `onHoverChange`. |
| Which colors get used | `web/src/features/graph/traffic-graph-dk.tsx` (~line 112) | The `config` prop: `{ in_bps: { label: 'in', color: 'green' }, out_bps: { label: 'out', color: 'blue' } }`. |

## Quick experiments (from the 2026-08 session)

- `CELL` controls geometry resolution as well as texture: increasing it makes
  cells coarser/chunkier; decreasing it toward 1 and raising backing-canvas
  caps makes outlines smoother. For a smooth identity-carrying line without
  losing the coarse dither aesthetic, keep the fill low-resolution and draw
  a separate full-resolution/device-pixel-ratio outline above it.
- `variant` and `strokeVariant` live on the `<Line>` elements inside the
  `LineChart` in `traffic-graph-dk.tsx`.
- To move colors to theme tokens later: the seeds are raw RGB; wire them
  to CSS variables (e.g. `--chart-1/2`) at the component boundary and keep
  `palette.ts` as the fallback.

## Rendering model gotchas (affect style work)

- The x geometry is index-based, not epoch-time. An axis may format `row.t`
  as timestamps while still placing points and ticks at evenly spaced row
  indexes; timestamp labels alone do not close the uPlot time-scale parity gap.
- The y scale always includes zero (`.domain([min(0,min), max(0,max)])`
  in `scales.ts` ~line 94) — the zero-anchor is automatic.
- React 19 is required (the vendored files call `use(SomeContext)`); on
  React 18 you must shim those calls to `useContext` in `series-context`,
  `polar-context`, `chart-context`, `common-context`.
- Per-revision row rebuilds go through React reconciliation — for 16+
  panels at 1 Hz, memoize row derivation (`useMemo` on the revision) or
  the prototype will not scale to 256 series.
