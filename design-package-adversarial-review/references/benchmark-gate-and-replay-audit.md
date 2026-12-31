# Benchmark, gate, and record-replay infrastructure audits

Worked case: adversarial review of Milestone 3 (sampled benchmark engine + baseline
promotion/gates) and Milestone 4 (bounded versioned JSONL trace recorder/codec/replay/
regressions) in a Minecraft systems-test harness (branch feat/milestones-1-4-agent-workflow).
Read-only; deliverable was severity-ranked file:line findings plus explicit false-green and
flaky-timing identification. Review method: read implementation, then unit tests, then
Gradle/task wiring, then **live build artifacts** (report JSONs, recorded traces, XML) to prove
which pipelines had ever actually executed.

## False-green checklist (each pattern is a real catch from the worked case)

1. **Promotion gates check only status, not authority.** `promote()` required `status=="PASS"`
   + non-empty results but ignored the report's `authoritative` (default false) and `mode`
   (`"smoke"`). Result: a 7-sample laptop run becomes an immutable CI gate. Fix: require
   `authoritative && mode=="full"` (or explicit opt-out) and embed settings into the artifact
   so later comparisons can verify compatibility.
2. **Cross-mode baseline comparisons.** Current-run median vs baseline median using the
   *current* run's `maxRegressionRatio`, with no check of the baseline's own settings.
   opsPerSample mismatch (smoke 100 vs full 1000) makes ratio ≈ 0.1 → always PASS (or the
   inverse → spurious FAIL). Also: baseline entries with no matching current result are
   silently skipped — fail on missing baseline keys instead.
3. **Authority config unreachable from the CLI.** Runtime reads `<harness>.benchmarkMode`/
   `<harness>.benchmarkAuthoritative`/sample props; the Gradle run config forwards only
   `benchmarkBaseline`, leaving an undocumented `-PjvmArgs` split on `\u001f` as the only
   escape hatch. Grep the build/task layer for every property the code reads. Net effect:
   every real run is smoke + non-authoritative, and promotion (pattern 1) still accepts it.
4. **Gates that cannot fail + pipelines never exercised.** The only registered benchmark had a
   fixed 4:1 reference:candidate work ratio → ratio ≈ 0.25, always inside gates. Live
   artifacts proved the killer: `benchmarks.json` was a `{}` placeholder — the benchmark
   GameTest only ever ran with its enable flag off (it early-completes when the flag is
   absent). Gradle `doLast` checks that the file *exists*, so the placeholder passes the
   whole task = hard false green. Fix: assert `status=="PASS"` + non-empty content in the
   task, and run the pipeline once as acceptance proof.
5. **Self-referential oracles in record/replay.** `expected` = the *same handler's* actual
   output at record time → replay detects only drift in that handler, never a bug.
   Tautological channels: `expected==input` with handler returning input; benchmark replay
   registers a handler that returns `expected` → status PASS by construction. Fix/document
   honestly: record expected from a reference implementation, or make handlers assert real
   world state (e.g. entity counts actually present).
6. **Cap-violation leaves promotable partial artifacts.** Byte/event-cap breach poisons the
   writer but never deletes the file → the partial trace is still contiguous and
   codec-valid, passes validation, and can be promoted as a "regression". Fix: delete on
   failure or append a poison trailer the codec rejects; add cap-failure tests (none
   existed). Related: header-only (zero-event) traces are valid and promotable → trivial
   empty regressions replay PASS. Require ≥1 event.
7. **Timing contracts.**
   - `tickLimit` does NOT bound synchronous work: the benchmark blocks the server thread,
     game time never advances, the tick counter never trips → a runaway benchmark hangs the
     server until external timeout instead of failing cleanly. Enforce a wall-clock deadline
     inside the measured loop.
   - Redundant/inconsistent gates: `minSpeedup=0.95` ⟺ ratio ≤ 1.0526, *tighter* than the
     documented `maxRegressionRatio=1.10`; smoke mode flips which gate binds. Pick one
     metric or align defaults; document the effective gate per mode.
   - p95 degenerates to max for small samples (index `min(size-1, ceil(size*0.95)-1)`; n=7 →
     p95==max). Report percentile rank or require n≥20.
   - No GC suppression/outlier trimming → median gates robust, p95/mean noisy. Acceptable
     for a scaffold; say so.
8. **Determinism claims vs actual ordering.** "Byte-identical across runs" holds only if
   callers pass ordered maps. `Map.copyOf(new LinkedHashMap<>(…))` discards insertion order
   (hash-ordered iteration — stable per-JDK but JDK-version-sensitive). Sort keys during
   normalization or keep `Collections.unmodifiableMap(new LinkedHashMap<>(…))`.
9. **Infrastructure-level.**
   - Reserved channel/namespace collisions: the suite force-re-adds built-in channels, so a
     target registering a reserved name turns replay into ERROR with a confusing
     duplicate-channel message. Validate reserved names at registration.
   - Platform line-ending byte accounting: counts `"\n"` while `BufferedWriter.newLine()`
     emits the platform separator → off-by-one on Windows. Use explicit `write("\n")`.
   - No task replays the whole regression corpus → stale regressions rot silently; docs
     punting to "CI/agents should enumerate" is an operational gap, not a mechanism.
   - Weak artifact identity: `traceId` derived from filename → same filename for different
     scenarios yields the same id.

## Evidence technique

- Read live build artifacts (report JSONs, recorded traces, GameTest XML) to prove what was
  *actually* exercised: real trace + replay + timing samples vs a `{}` placeholder report
  tells you which pipeline paths have ever run end-to-end.
- Cross-check docs claims against implementation: docs said promotion "accepts only a PASS
  report" (true) but omitted that authoritative/mode were unchecked — that omission was the
  actual hole.
- Grep for each system property the runtime reads; verify the task layer forwards it.
