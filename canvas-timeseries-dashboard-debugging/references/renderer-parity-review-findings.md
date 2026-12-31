# Renderer-parity review — traffic-graph-dk.tsx (2026-08)

Adversarial review of the uncommitted `feat/dither-kit-proto` diff
(`web/src/features/graph/traffic-graph-dk.tsx`, 185+/63−, base HEAD
94e7057) adding uPlot-parity hover readout, avg/max footer, and per-card
pause/resume/refresh to the dither-kit renderer. Reference paths for
future reviews: `web/src/features/graph/traffic-graph.tsx` (uPlot ground
truth), `graph-data.ts` (shared pipeline), `components/dither-kit/*`
(renderer internals).

## Verified (claims not trusted)

- typecheck + lint (max-warnings 0) + vitest 89/89 green; `npm run build`
  = 449.54 kB / 154.36 kB gzip (claimed 449.61 / 154.38 — matches).
- Diff touches only traffic-graph-dk.tsx.

## Confirmed-parity items (no action needed)

- Hover readout (L256–275) and footer currents (L169–170, L288–297) read
  the SAME decimated rows → same sample by construction.
- avg/max (L299–308) computed by `statsFor` over RAW window samples —
  matches uPlot redraw (traffic-graph.tsx L191–197).
- NaN→null rows, `formatBits(null)` → '—', window-head zero-fill rows are
  real hoverable points (0 b/s), same as uPlot.
- The diff FIXES two parity bugs vs base:
  1. `next_sequence - 1` (L107) instead of base `next_sequence` — passing
     `next_sequence` to `mergeSnapshot` makes the newest live sample a
     "duplicate" (held seq == snapshotLastSequence is not preserved) and
     it gets dropped from the merged buffer.
  2. Footer current now `statsFor().current` (last usable in window) vs
     base `rows[rows.length-1].value`, which showed '—' on trailing gaps.

## Findings by severity

### Medium
1. **Unmount race (L92–114).** The history effect has NO cleanup; the
   generation check only holds while a newer effect run exists. Unmount
   (panel delete, renderer switch, HMR) lets an in-flight
   `fetchSeriesHistory` call `applyHistorySamples` → shared `$buffers`
   mutation + `$revision` bump after the card is gone. Base had a
   `staleRef` cleanup; uPlot guards `stale || disposed` (traffic-graph.tsx
   L231). Fix: `return () => { historyGenerationRef.current += 1 }`.
2. **Phantom hover on series/window change (L82, L168, L203, L211).**
   Parent `hoverIndex` survives the `key={seriesKey}` remount (chart's
   INTERNAL hover resets, parent's doesn't) → readout + footer show a row
   the pointer isn't on, with no canvas crosshair. Realistic trigger:
   automatic series adoption (`adoptNewSeries`, panels-store.ts L437).
   `windowMs` changes don't even remount → the chart-internal crosshair
   also goes stale.
3. **Stale pause snapshot resurrects (L83–86, L164, L172–174).** Snapshot
   is keyed by `seriesKey` but never cleared: pause on A → rebind B →
   rebind A → old frozen frame + "paused" badge reappear unprompted.

### Low
4. **Resume/refresh leave the chart-internal crosshair up (L175–189).**
   `setHoverIndex(null)` is parent-only; the canvas marker
   (cartesian-canvas.tsx L268–289 reads `s.hoverIndex`) persists over new
   data until the pointer moves — footer (stats.current) then disagrees
   with the visible marker.
5. **Refresh on a paused card advances one frame only (L179–189).**
   Snapshot updates to click-time `liveView`; the refetched history merges
   into the shared buffer but the frozen card never shows it (other cards
   do). Defensible semantics; the refetch is a no-op for the frozen card.
6. **Connection status surface removed.** `dither-kit · live`/status
   replaced by avg/max; the dither renderer now has no stream-health
   indicator (uPlot shows 'stream closed', traffic-graph.tsx L378–388).
7. **Per-pointer-move React re-render.** `onHoverChange={setHoverIndex}`
   re-renders the card per mousemove, and `hoverIndex` is in the memoized
   ctx value (chart-context.tsx L523/568) so chart consumers re-render
   (canvas targets stay memoized). uPlot does direct-DOM writes.
8. **A11y/layout nits.** 24×24px buttons (below the 44px touch target;
   aria-label/title/aria-pressed + focus-visible ring otherwise correct);
   the `right-2 top-2` overlay can obscure the top-right data region; the
   centered `min-w-40` readout can clip narrow cards.

## Reusable verdict pattern

No P0/P1. Items 1–3 are 2–4 line fixes worth landing before merge; 4–6
are conscious trade-offs to confirm with the user. All line refs are to
the reviewed revision — re-derive before citing in a new review.
