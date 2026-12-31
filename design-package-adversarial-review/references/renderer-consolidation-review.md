# Dependency-removal / renderer-consolidation audits

Worked case: adversarial review of the uncommitted "Dither Kit as sole graph renderer"
consolidation in snmp-traffic-monitor (branch feat/dither-kit-proto): the uPlot
TrafficGraph was replaced by the dither-kit implementation merged into
`traffic-graph.tsx`; `traffic-graph-dk.tsx`, `lib/renderer.ts`, the renderer
preference/selector UI, `components/ui/select.tsx`, and the `uplot` +
`@radix-ui/react-select` deps were all deleted. Verdict: no blockers; three LOW
findings. This reference distills the audit checklist for "replace renderer/library
X with Y as the sole implementation" reviews.

## Checklist

1. **Whole-repo sweep for the removed technology name, case-insensitive.**
   Grep src, package.json, package-lock.json AND docs for `uplot|uPlot`-style terms.
   A dep removed from package.json can linger in package-lock.json (grep the lock
   separately). `$renderer`/`initRenderer`/`setRenderer`/env-var (`VITE_RENDERER`)/
   localStorage-key (`stm.renderer.v1`) refs all need individual greps — one grep
   for the store symbol does not cover the config/env surface.
2. **Gitignored scratch files are not findings.** `.local/TESTBED.md` still said
   "uPlot" but `git ls-files` + `git check-ignore -v` proved it untracked. Confirm
   tracked status before flagging any doc hit.
3. **Diff the deleted implementation vs the surviving one** (`git show HEAD:<deleted>`
   side-by-side with the merged file). The merge silently DROPPED the per-graph
   connection-status empty-state overlay ("waiting for samples…", "connecting…",
   "stream closed") that the old uPlot component drove from `$connectionStatus` +
   `hasData`. A bound-but-empty panel now renders a blank canvas. This is the
   classic "deleted functionality accidentally still required" regression: state it
   as LOW/cosmetic when connection state still shows in the app header.
4. **Orphaned-export hunt after removing a feature's only consumer.** The uPlot
   overlay plugin was the sole consumer of `annotationMarkers`/`MARKER_LABELS`/
   `AnnotationMarker` (graph-data.ts); they became dead exports. Stores written but
   never read (`$revision`, `$annotations`) are the store-level version. To
   distinguish ACCIDENTAL orphans from INTENTIONAL retention, grep tests: a helper
   still covered by tests (`visibleIntervals`) is intentionally kept for a
   documented follow-up; one with zero test+app references is cleanup debt.
5. **Validate identity-based perf optimizations against store semantics.** The new
   component's `useMemo` claims "unchanged buffers retain identity across flushes"
   so only THIS panel's data rebuilds rows. Read the store's update path:
   `appendSample` (ws/buffer.ts) returns a NEW buffer object on accept and the
   original only on reject → identity claim is sound. Do not accept the comment's
   authority; the optimization depends on immutable-replacement semantics.
6. **Behavioral parity of shared code paths.** History backfill invocation
   (`fetchGraphHistory` → `promoteSeriesWindow`/`applyHistorySamples` args) must be
   argument-identical old-vs-new; dedupe/last-write-wins lives in the shared store
   and is out of scope unless the invocation changed.
7. **Stale docs inside files the diff DID touch.** The edited web/README.md updated
   the intro and continuity sections but left line 35 ("occasional dropped ticks (so
   stale bands are visible)") claiming a removed feature. Grep edited doc files for
   the pre-removal vocabulary, not just untouched files.
8. **Independently re-run typecheck + tests.** Parent claims (98 tests, build green)
   are context, not proof — `npm run typecheck` + `npm test` cost ~10s and catch
   broken imports the diff review can miss.
9. **Respect the intended-removal boundary.** Renderer selector UI, preference
   store/localStorage, and dep removal are user-decided and must NOT be flagged.
   Flag only what the consolidation dropped by accident, and only if docs falsely
   claim the removed feature still exists (the known-limitation comment in the
   component header is the correct place for it — don't flag what it discloses).

## Deliverable shape for this class

Severity + file:line for every finding; an explicit "no blockers" statement when
true; a short verified-clean list (no lingering refs, deps clean, imports resolve,
parity holds) so the parent knows each claimed check was actually run.

## Concrete findings from the worked case (as severity/examples)

- LOW — `web/README.md:35` stale "stale bands are visible" claim in an edited file.
- LOW — `traffic-graph.tsx:206-298` dropped connection-status empty-state overlay.
- LOW — `graph-data.ts:448-461` dead `annotationMarkers`/`MARKER_LABELS`/
  `AnnotationMarker` exports; `$revision`/`$annotations` written but unread.
