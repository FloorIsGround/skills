# Reviewing client history/backfill/window fixes (adaptive-window telemetry graphs)

Use when the diff under review changes how a client fetches historical data or
computes its display window — e.g. "fetch configured 5m but render an adaptive
400×cadence window, so history was only 25% filled; fix performs one expanded
fetch". Worked case: snmp-traffic-monitor history-window fix (base 7929c7e,
branch feat/dither-kit-proto).

## Checklist (verify each mechanically)

1. **Calibration-data sufficiency.** If the fix derives cadence (median sample
   spacing) from the *first, configured-window* fetch and only expands when
   that cadence is known, check what happens when the first fetch returns
   <2 samples. That is guaranteed when device cadence ≥ configured window
   (e.g. 5m polling with a 5m default window, or a 1m panel window on slower
   polling). Result: no expansion, and the renderer widens to 400×cadence
   (clamped 24h) only *after* 2+ live samples arrive — the graph stays
   underfilled for ~400 poll cycles despite the server retaining plenty.
   Fix patterns: when spacing is unknown, fall back to a max-window request
   (bounded by server ring capacity → cheap); or add a follow-up fetch once
   live samples reveal cadence. **Test the <2-sample path**, not just the
   happy expansion path and the no-extra-request path.

2. **Retention math vs the actual server.** Adaptive window = N_points ×
   cadence. Server retention = ring capacity × cadence. Underfill is
   impossible-by-design only when ring capacity ≥ N_points. Verify the real
   `--ring-capacity` default (e.g. 900) and that the history handler returns
   raw ring samples with no response cap beyond the ring (check
   `rings.Window(from,to)` — no downsampling, no limit).

3. **Server semantics of client "config" params.** The client may pass
   `resolution` computed from the window; the handler may merely *echo* it and
   return raw samples. Grep the handler before trusting the client doc
   comment. Forward-compat note: if the server later implements downsampling,
   median-spacing-derived windows become resolution-bound (e.g. 400×1m ≈ 6.7h)
   — not underfill, but "adaptive to true cadence" silently degrades.

4. **Failure-mode regression from added requests.** A two-step loader that
   returns *only* the expanded response discards the initial partial data if
   the second request rejects — old code rendered 25% filled, new code renders
   nothing. Patch: `.catch(() => initial)` in the loader (or apply-then-
   replace). Every added request widens the failure surface; check the partial
   fallback.

5. **Merge semantics when interleaving REST history with live WS frames.**
   Verify the sequence-dedup merge keeps held samples *newer* than the
   snapshot's lastSequence (live tail preserved) while dropping held samples
   older than the snapshot range. This makes concurrent history loads and
   live frames safe.

6. **Window-promotion races (multi-panel, shared series).** Out-of-order
   history completions from different panels bound to the same series must be
   monotonic (max), not last-writer-wins — a smaller panel's completion must
   not shrink a larger panel's recovery window. Then check the seeder:
   `syncWsWithPanels`-style functions re-run on every store mutation with
   *absolute* sets, clobbering promoted windows until the next remount.

7. **Units crossing the client/server boundary.** A "window" passed to a WS
   snapshot request is milliseconds on the server (`from = now - windowMS`);
   passing a *point count* (400) as the window is a real bug class — the
   server treats it as a 400 ms window ≈ 1 sample. Confirm the server handler
   unit, then confirm the fix stores durations.

8. **Guard check.** Superseded responses must be dropped: `stale`/`disposed`
   flags in the uPlot-style effect, generation counters in keyed/remount
   components. Also check `res.samples` is null-guarded consistently across
   sibling renderers (`?? []`) — an unguarded one throws inside `.then` and
   the `.catch` swallows it into a silently empty graph.

## Reporting shape

Ship/no-ship verdict first; state explicitly "no blockers/highs" when true;
include a verified-correct list (things actually grepped: ring capacity,
server handler, merge function, guard flags) so the parent can distinguish
checked claims from unexamined ones. Note in the report if the working tree
changed mid-review (parent iterating) — re-capture the final diff and re-run
tests/typecheck on the final state.
