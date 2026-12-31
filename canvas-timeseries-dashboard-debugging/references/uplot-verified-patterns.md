# uPlot 1.6.31 — verified patterns (SNMP-AGG dashboard session, 2026-08)

All config below was verified against uPlot ^1.6.31 in a Vite/React 18
dashboard with live WS-fed data.

## Zero-anchored y-axis — the config that WORKS

```ts
scales: {
  x: { time: true },
  y: { min: 0 },   // max auto
},
```

Configs that did NOT hold the y-min at zero (flat-line compression
persisted after rebuild + hard reload):

- `y: { auto: true, range: [0, null] }` — array-form range with null max
- `y: { auto: true, range: (_u, _min, max) => [0, max] }` — callback form

Symptom before fix: steady 100 Mbps in / 60 Mbps out rendered with y-axis
labels "90.0M"/"100M" clustered in the bottom ~75px of a 449px chart;
gridlines all within the bottom strip.

Pixel-scan after fix: gridline rows at 0, 42, 84, ..., 442 of 449px —
full-height distribution confirmed.

## Canvas fill — the sizing pattern that WORKS

```ts
const opts: uPlot.Options = {
  width: container.clientWidth || 320,
  height: 0,                        // auto-size to container
  // ...series/axes/plugins...
};
u = new uPlot(opts, [[], [], []], container);
const ro = new ResizeObserver((entries) => {
  for (const entry of entries) {
    const { width, height } = entry.contentRect;
    u?.setSize({ width: Math.max(width, 40), height: Math.max(height, 80) });
  }
});
ro.observe(container);
```

Plus on the chart wrapper:

```tsx
<div ref={containerRef} className="relative min-h-0 w-full flex-1" style={{ minHeight: 160 }}>
```

The `minHeight` guard prevents the flex chain collapsing the container to
zero before the observer fires.

## Pixel-scan verification recipe

uPlot renders axes/ticks/gridlines/labels as canvas pixels — there are no
`.u-y`, `.u-tick`, `.u-gline`, or label DOM elements to query. This scan
reads gridline distribution objectively:

```js
(() => {
  const canvas = document.querySelector('.uplot canvas');
  if (!canvas) return 'no canvas';
  const ctx = canvas.getContext('2d');
  const { width: W, height: H } = canvas;
  const img = ctx.getImageData(0, 0, W, H).data;
  const rows = [];
  for (let y = 0; y < H; y += 2) {
    let light = 0;
    for (let x = 60; x < W - 10; x += 4) {
      const i = (y * W + x) * 4;
      if (img[i] > 40 || img[i+1] > 40 || img[i+2] > 40) light++;
    }
    if (light > 30) rows.push(y);
  }
  const lines = [];
  for (const y of rows) {
    const last = lines[lines.length - 1];
    if (last && y - last <= 4) last.count++;
    else lines.push({ y, count: 1 });
  }
  return lines.map(l => l.y);  // healthy: spans ~0..H; broken: clustered bottom
})();
```

Vision-model descriptions of the same charts were unreliable: reported
"compressed at bottom" / "labels 90M-100M" both before AND after the fix,
while the pixel scan cleanly distinguished broken (bottom 75px) from
healthy (full height). Treat vision as a hypothesis generator only for
canvas charts.

## WS liveness verification (backend side)

The dashboard header showed "reconnecting" while the legend was clearly
live — client status labels lag or lie after a backend restart. Verify
from the server:

- API log lines `GET /api/v1/stream` at connect time
- `ss -tnp | grep :8081` — ESTAB entries from the browser
- Direct probe: `new WebSocket('ws://127.0.0.1:8081/api/v1/stream')` in
  the page context, count frames in 3s

A legend updating from REST history backfill can look "live" while WS is
down — do not trust legend values alone.

## Stale-bundle check

Confirm the served page matches the fresh build:

```js
const html = await (await fetch(location.href + '?x=' + Date.now())).text();
// compare script src hash against dist/assets/index-<hash>.js
```

`performance.getEntriesByType('resource')` does NOT list WebSocket
connections — only fetch/xhr/script loads.

## Miscellaneous traps hit

- `pkill -f 'collector --config'` killed the invoking shell (pattern
  matched the shell's own command line). Use `pkill -x -f '/tmp/collector'`
  or kill by PID.
- Old collector still bound to the port: `bind: address already in use`
  while a stale process held 8081 — check `ss -tlnp` before restarting.
- Multiple browser tabs each open their own WS; status reads from one tab
  can describe a different connection than the one serving the data.
