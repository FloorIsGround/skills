# uPlot Dashboard Rendering Fixes (session detail, 2026-08)

Phase 3.5 session: user reported (a) graph pressed into the card's lower
region / bleeding into the legend footer, (b) occasional dips to 0 b/s for
both in and out, (c) wanted per-device `poll_interval_s` + `timeout_s`.

## Fix 1 — legend bleed: `.u-over` has no inset (user-diagnosed)

uPlot's `.u-over` (canvas + axes layer) is `position: absolute` but ships
with NO inset, so in a flex column it participates in normal flow AFTER the
unused `.u-under` underlay. The underlay consumed the card height and
shoved the canvas/axes down onto the legend footer ("the under-u div is
pressing the canvas down… taking most of the card" — user's own diagnosis).

Fix in app CSS (uPlot's stylesheet does not cover this):

```css
.uplot .u-over  { position: absolute; top: 0; left: 0; width: 100%; height: 100%; }
.uplot .u-under { position: absolute; inset: 0; width: 100%; height: 100%; }
```

Plus `overflow-hidden` on the chart flex container
(`relative min-h-0 w-full flex-1 overflow-hidden`, `style={{minHeight:160}}`).

Verified: `canvas.getBoundingClientRect()` bottom == footer top (449px card
body, footer at 548–594, zero overlap).

## Fix 2 — y-axis anchoring: `min: 0`, not range callbacks

uPlot 1.6.31: `scales: { y: { min: 0 } }` works. Attempts that did NOT land
(verified by pixel-scan: y labels still read the data range like 90M/100M):
- `range: [0, null]` with `auto: true` — ignored
- `range: (u, min, max) => [0, max]` callback — ignored

Default auto-range over a 99.75–105.25M window flattens a 100 Mbps line
into the bottom ~10% of the plot with labels crammed there.

Caveat discovered after the fix: with `min: 0`, a single huge burst (e.g.
7 Gb/s max) still crushes typical traffic (500 Mb/s) into the bottom of the
chart. Acceptable for v1; the future fix is a percentile-based soft max
(p95-ish) so rare spikes don't destroy the view of typical traffic.

## Fix 3 — "dips to 0 b/s" = real quiet-interface data

Captured the live WS sample stream with a raw RFC-6455 probe (see below):
edge-01/enp6s18 alternates `good` 15–24 Kb/s ↔ `good` 0 b/s every other
second — the interface is near-idle, counters don't tick every poll.
NOT a bug: the collector emits `quality: good` with genuine zero rates.
The synthetic agent (steady 100/60 Mbps, no dips) is the control proving
the pipeline. If a constant-traffic interface reads 0, suspect missing
64-bit `ifHC*` support on that port (silent 0 reads) — verify with
`snmpget -v2c -c X HOST .1.3.6.1.2.1.31.1.1.1.6.<idx>`.

## Fix 2b — startup x-window: anchor to data span, not the full window

Original `redraw()` pinned the x-axis to `[now - windowMs, now]` regardless
of how much data existed. On a fresh collector (or a just-bound panel) with
~30s of data and a 5m window, the line drew into the right edge ~3% of an
empty plot — user report: "does not draw a line until a majority of the
graph is filled."

Fix: when the data span is smaller than the window, anchor `left` to the
first sample and let the window expand as history accumulates:

```ts
const firstTs = sampleTimeMs(primary[0]);           // fall back sensibly
const dataSpan = right - firstTs;
const left = dataSpan < windowMs ? Math.max(firstTs, right - windowMs)
                                 : right - windowMs;
```

Once `dataSpan >= windowMs` the chart behaves like a normal sliding
window. Verified by pixel-scan: colored line columns spanning the data
window immediately after load.

## Fix 2c — stale/no-data band color: neutral, not a chart color

`overlayPlugin.drawClear` shaded missing-data intervals with
`hslVar('--chart-4')` (orange) at 22% alpha. At startup the pre-first-
sample region of the window is a stale band, so a fresh collector showed a
yellow block "hanging off the left side" — orange reads like an alarm.
Switch the fill to `hslVar('--muted-foreground')` (neutral gray): empty
state should look empty, not alarming.

## Debugging pattern — "legend live but plot empty"

Symptom: footer stats update with plausible values while the canvas shows
gridlines but NO series line (pixel-scan saturated-pixel count == 0).
Diagnosis order:

1. The legend values come from the SAME buffer that feeds uPlot, so a
   live legend proves `redraw()` runs and the buffer has samples — an
   empty plot is then a window/scale/data-array problem, NOT missing data.
   BUT: REST history backfill can make the legend look live while the
   WebSocket is actually down (stale backfill values). Distinguish by
   checking the backend's own access log for stream connections
   (`grep 'GET /api/v1/stream' collector.log`) — zero stream GETs with
   history GETs present = WS never connected, legend is backfill.
2. Verify the served bundle is the latest build (script hash vs dist/) —
   a stale cached page silently runs the old code.
3. When still ambiguous, instrument `redraw()` with a debug hook exposing
   buffer length, x-array length, window bounds, first/last sample times
   on `window.__dbg` (or console) and read it from the browser console.
   One redraw frame of that data tells you whether the buffer is empty,
   the window is miscomputed, or samples are being filtered out.

## Fix 4 — stale binary holds the port

After editing the collector, `pkill -f 'collector --config'` killed the
wrong processes / missed the target; `ss -tlnp` showed the OLD collector
still LISTENING on 8081, and the new binary logged
`bind: address already in use` while curl tests hit the OLD binary (which
lacked CORS + new config fields). Kill by exact PID from `ss`/`ps`, verify
the port is free, then start. `pkill -f` can also match your own shell's
command line when the pattern appears in the command string.

## Diagnostic tools that worked

- Canvas pixel-scan (browser console): `getImageData`, cluster rows where
  pixels differ from background → list of gridline y-positions. 12 evenly
  spaced lines across the full height = y-scale correct; a 75px bottom
  strip = auto-range bug still present.
- Served-bundle check: `document.querySelector('script[src]')` filename vs
  the hash in `dist/` — caught that a page was serving a STALE build
  (asset hash mismatch) which explained "fix not visible".
- Raw RFC-6455 WS sample dumper (Python, no libs): handshake + masked
  subscribe frame + frame-length parsing; prints
  `{seq, quality, rate_bps, out_rate_bps, interval_ms}` per sample. The
  masking-key construction bug (`mask` referenced before assignment) was
  fixed by computing `body, mask = masked(sub)` BEFORE building the header.
  See also `scripts/ws_probe.py` in this skill.
