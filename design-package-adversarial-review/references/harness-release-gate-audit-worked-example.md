# Game-Mod Systems Test Harness — M2–4 final release-gate re-audit

Worked case: `<harness-repo>`, feature branch, uncommitted Milestones 2–4 after an
adversarial fix round. Task shape: read-only gate; confirm prior critical/high
findings are resolved; report only blocker/high regressions with exact file:line;
return SHIP/BLOCK. Prior review reports were treated as context, not proof — every
claim was re-derived from the working tree.

## Confirmed resolved (with evidence)

- **Matrix declared-vs-loaded gates** — `orchestration/CompatibilityMatrixRunner.java:159-168`:
  profile fails unless `summary.json==PASS` AND all declared suites appear in
  `gametest-results.xml` (lowercased prefix before first `.`, `:163-165`) AND all
  declared mod ids appear in `environment.json` `loadedMods` (`:160-162`,
  key written by `env/EnvironmentRecord.java:68`). Children routed into the matrix
  tree via `-P<harness>.profileKey` (`build.gradle.kts:69-70`); fresh run enforced by
  `prepareGameTestReports` deleting report+run dirs (`build.gradle.kts:169-185`).
  Locked in by `CompatibilityMatrixRunnerTest` (missing-mod → FAIL, missing-suite,
  unknown-profile, multi-scenario rejection).
- **Artifact SSRF / cache** — HTTPS-only + no user-info (`ProfileMaterializer.java:155-157,
  236-242`), non-public address block incl. loopback/link-local/site-local/ULA/CGNAT
  (`:243-258`), per-hop redirect re-validation with `setInstanceFollowRedirects(false)`
  (`:213-234`), 512 MiB cap (`:42, 178-191`), SHA-512-pinned cache with re-verification
  (`:162-169, 197-201`), jar validation incl. `fabric.mod.json` id match (`:261-283`).
  Tested in `ProfileMaterializerTest` (private-endpoint rejection).
- **Benchmark promotion + env/settings gates** — promotion requires
  `status==PASS && mode==full && authoritative==true && results && environment &&
  settings` nonempty (`BenchmarkBaselinePromotion.java:35-48`), safe name, no overwrite,
  atomic move (`:18, 51-66`). Baseline comparisons gated on environment AND settings
  equality (`BenchmarkEnvironment.java:10-40`; enforced `BenchmarkExecutionSuite.java:54-59`).
  `benchmarkMinecraft` gradle gate checks PASS + nonempty results (`build.gradle.kts:325-333`).
- **Parity checks executing** — `gametest/ParityExecutionSuite.java:22-34` iterates every
  registered check and fails the GameTest on any mismatch; suites wired in
  `src/main/resources/fabric.mod.json`.
- **Trace rules** — partial output deleted on recorder failure (`trace/TraceRecorder.java:186-198`);
  zero-event traces cannot be promoted (`trace/TraceRegressionStore.java:46-48`);
  `<harness>:` namespace reserved (`api/SuiteRegistry.java:69`); deterministic JSONL via
  sorted-map normalization (`trace/TraceValues.java:71-91`) + ordered `JsonWriter`;
  contiguous sequence/tick/caps/alias/dup-key enforcement (`TraceCodec.java:112-127`).
- **Fast suite**: `./gradlew test --offline` → 47/47 passed, 0 skipped/failed.

## Surviving HIGH (blocked the gate) — unsanitized mod `id` → path escape

- `orchestration/ProfileMaterializer.java:83` — `modsDirectory.resolve(artifact.id() + "--" + cleanName)`
  (copy target) and `:162` — `cache.resolve(artifact.id() + "-" + artifact.sha512() + ".jar")`.
- `id` is only null/blank-checked: `config/ModArtifact.java:9` and
  `config/HarnessConfigLoader.java:166`. Every sibling name type IS sanitized
  (profile name `HarnessConfigLoader.java:74`, baseline `BenchmarkBaselinePromotion.java:18`,
  regression `TraceRegressionStore.java:22`) — classic validation-asymmetry grep catch.
- **Empirical probe** (scratch Java compiled against `build/classes/java/main` + snakeyaml
  from `~/.gradle/caches`; run in /tmp, deleted after): profile declaring
  `id: ../../escape` with a jar whose `fabric.mod.json` id is also `../../escape`
  (satisfies the `validateModJar` id-match gate at `ProfileMaterializer.java:278-281`)
  installed to `work/mods/../../escape--probe.jar` → file landed **outside** the
  isolated mods dir (the unnormalized `installed` path string looked contained;
  normalizing proves the escape). Enables arbitrary jar-copy placement relative to
  run/cache dirs, cross-profile mods-dir writes, and `REPLACE_EXISTING` overwrites of
  files matching the `<id>--<jar>.jar` pattern. Fix: validate mod id against
  `[A-Za-z0-9._-]` in `ModArtifact`'s constructor.

## Non-blocking observations

- `-P<harness>.matrixChild=true` (`CompatibilityMatrixRunner.java:120`) is emitted but never
  consumed anywhere.
- Stale build dir `build/reports/.../matrix/` contained child results + a log showing
  `BUILD SUCCESSFUL` but **no `matrix-summary.json`** — the last live `testMatrix` run
  never completed (interrupted before the parent wrote its summary). Worth a clean
  re-run before merge; snapshot evidence, not current-tree proof.
- Replay of a header-only (zero-event) trace returns PASS with `replayed=0`
  (`trace/TraceReplayRunner.java:92-94`); the zero-event rule lives only at promotion —
  consistent with `docs/traces.md` but surprising if replay is expected to reject empty.
- `api/SuiteRegistry.java:30-43` — `registerSuite`/`registerScenario`/`registerParityCheck`
  lack the null/duplicate guards that benchmarks/channels/executors have.

## Reusable probe recipe (prove, don't assert)

```bash
ls ~/.gradle/jdks/                                  # JDK Gradle downloaded (system javac often absent)
JAVAC=~/.gradle/jdks/<jdk>/bin/javac
JAVA=~/.gradle/jdks/<jdk>/bin/java
SNAKE=$(find ~/.gradle/caches -name "snakeyaml-2.6.jar" | head -1)
$JAVAC -cp "build/classes/java/main:$SNAKE" -d /tmp/probe /tmp/probe/Probe.java
$JAVA -cp "/tmp/probe:build/classes/java/main:$SNAKE" Probe
# check the RESOLVED path (toAbsolutePath().normalize()) for escape, not the raw string
rm -rf /tmp/probe
```
