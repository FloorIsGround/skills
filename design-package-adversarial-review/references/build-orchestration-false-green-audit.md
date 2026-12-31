# Build/test orchestration false-green audit — worked case: JVM game-mod systems-test harness M2 matrix

Adversarial, read-only review of a "Milestone 2" implementation: compatibility
profiles (YAML), artifact materialization (local globs + HTTPS/SHA-512 remote
downloads into per-profile `mods/` dirs), and a fresh-JVM matrix runner (Gradle
child processes). Deliverable: severity-ranked findings with file:line and
concrete fixes; verify claims against code, not intent. The parent was running
the full matrix live during review — a live run is evidence, not an obstacle.

## System shape (context for the patterns)

- `./gradlew testMatrix -Pprofiles=all` → `CompatibilityMatrixRunner` (JavaExec
  in the parent build) spawns, per profile, a child
  `./gradlew --no-daemon testMinecraft -Pprofile=<abs-path> -P<harness>.profileKey=<name>
  -P<harness>.matrixChild=true [-P<harness>.jvmArgs=...]`.
- Each child wipes `run/profiles/<key>/` + its report dir (a `Delete` task),
  materializes mods, then launches a Loom GameTest dedicated server with that
  run dir. Fabric emits authoritative `gametest-results.xml`; a `finalizedBy`
  task converts it to `summary.json`/`failures.json` and throws on non-PASS
  (forcing a non-zero child exit).
- Parent PASS gate: `exitCode==0 && summary.status=="PASS" && requiredSuites ⊆
  observedSuites`, where observed = prefix before first `.` of each XML testcase
  `name`, lowercased. `cleanMatrixReports` (a dependency of testMatrix) deletes
  the whole matrix dir first → stale-report vector closed; verify such cleans
  exist before claiming a stale-file false-green.

## Findings (the concrete catches)

1. **HIGH — declared mods never verified loaded.** The gate never reads
   `environment.json`'s `loadedMods` (which the runtime does capture). A mod
   that fails to load *softly* — client-only `environment` (silently skipped on
   a dedicated server), missing `recommends` dep, non-fatal mixin error — still
   yields a green profile as long as the *other* mods' suites pass. Mods that
   register no GameTests (lithium, ferritecore, c2me) are never proven loaded at
   all. Fix: require every manifest `mods[].id` ∈ `loadedMods`, else FAIL.
2. **HIGH — matrix aborts on first infrastructure exception.** `runProfile`
   exceptions (ProcessBuilder start, IO) propagate out of `run()`; the summary
   is written only after the full loop → no `matrix-summary.json` at all and
   remaining profiles never run. Fix: per-profile try/catch → `ERROR/INFA`
   status with message, always write the summary, exit non-zero on any non-PASS.
3. **MED — profile `scenarios:`/`benchmarks:` are dead config in children.** The
   child command forwards no `-Pscenario`; the scenario suite `context.complete()`s
   immediately when `<harness>.scenarioFile` is unset; `<harness>.benchmark=false` for
   `testMinecraft` children, so the benchmark suite no-ops. Docs promise
   per-profile subsets that never run (docs-vs-behavior drift, partial
   false-green). Also `-P<harness>.matrixChild=true` has **zero readers** (grep the
   flag both directions — producer line only = dead-config finding).
4. **MED — timeout kill orphans the forked workload.** `process.destroy()` targets
   only the Gradle client; the MC server is a forked JavaExec child. On timeout
   the orphaned server keeps run-dir locks and RAM. Fix: kill the process group
   or `process.toHandle().descendants().forEach(ProcessHandle::destroy)`.
5. **MED — version-pinned local jar, no freshness check.** Profiles pin
   `<mod>-fabric-0.1.0.jar` (exact version, not the doc's `<mod>-fabric-*.jar` glob).
   After a sibling source change the old jar lingers in `build/libs` → matrix
   green against a stale artifact ("exercises the candidate currently being
   built" is false); a version bump hard-fails every profile instead. Fix: glob +
   record hash, and compare against the producing build's current output hash.
6. **LOW — HTTPS enforced on the initial URL only.** `setInstanceFollowRedirects(true)`
   permits https→http hops. Integrity holds (SHA-512 pin verified after
   download), confidentiality is downgraded. Fix: disable auto-redirects and
   re-validate the scheme per hop. Separate the two in the writeup.
7. **LOW — misc.** Manifest omits source paths despite docs promising "resolved
   paths and hashes"; `Files.readAllLines(log)` slurps a whole MC+Gradle log
   (use a tail reader); mod cache never evicts; `validateModJar` checks
   `fabric.mod.json` presence but not that its `id` matches the declared id.

## Verification techniques that worked

- **Live-process isolation proof:** `ps aux | grep -E "testMinecraft|KnotServer"`
  showed child gradle (pid A) → forked KnotServer (pid B) carrying the
  per-profile `-Dfabric-api.gametest.report-file=...` and `-Xmx2G` from profile
  jvm args. `ls run/profiles/<key>/mods/` showed exactly the declared jars.
- **Real-artifact suite-name check:** read the live profile's
  `gametest-results.xml` — testcase `name="modgametests.shadow_tracks_entity_lifecycle"`
  → prefix extraction matches profile suite `modgametests`. Never assume the
  naming; read one real emitted report.
- **Evidence that a check is *possible* makes its absence a finding:**
  `environment.json`'s `loadedMods` (73 mods for the c2me profile) is
  cross-checkable against manifest ids — so the missing cross-check is a real
  gap, not a hypothetical.
- **Grep flags both directions** (`grep -rn "matrixChild"` → only the producer
  line) to prove dead config.
- **Directory/ordering details matter:** profiles sort by file path, so
  `<mod>.yaml` runs *last* after the combined profiles — a mid-matrix kill skips
  the simplest profile. `-` sorts before `.`, so `<mod>-c2me.yaml` < `<mod>.yaml`.

## Domain notes (Gradle/Loom/Fabric gametest matrices)

- Fabric gametest XML: `<testcase classname="fabric-gametest-api-v1:empty"
  name="<lowercaseclass>.<method>" time="..."/>`, wrapped in nested
  `<testsuite><testsuite ...>`. The `name` attribute (not `classname`) carries
  the suite identity; suite prefix = lowercase class name.
- `finalizedBy` runs even when the finalized task FAILED — so the XML→JSON
  converter (which throws on non-PASS) reliably forces a non-zero child exit on
  any failure. That guarantee requires `finalizedBy`, not `dependsOn`.
- Loom run config ordering: `systemProperties.put(...)` then `vmArgs(...)` —
  later `-D` args on the final command line win, so profile-supplied jvm args
  can override harness system properties. Tampering vector, but it usually
  fails red (disabling gametest framework → no XML → ERROR), not green.
- Dev-run mods: the harness mod + fabric-api ride the classpath (loom `mods {}`
  block + `modImplementation`); the run dir's `mods/` folder holds only
  materialized artifacts → isolation is real and verifiable.
- Children share the parent's `build/` dir, `~/.gradle`, and loom caches
  (concurrent builds on one project dir). Works in practice but fragile: a
  mid-run edit means parent and child compile different sources; the child's
  recompile can delete class files the parent's JVM already loaded (safe) or
  race on project-cache locks (flaky).
- Presence-only suite checks: a suite whose tests all FAIL still appears
  "observed" in the XML — fine only because the XML status term carries the
  real behavior gate. Present-only checks are presentation; say so in the
  report rather than calling them the behavioral gate.
- The failure-demo suite runs in every matrix profile (opt-in flag controls
  whether it actually fails); profile runs include all harness suites, declared
  or not — the declared `suites:` list only drives the missing-suite check.
