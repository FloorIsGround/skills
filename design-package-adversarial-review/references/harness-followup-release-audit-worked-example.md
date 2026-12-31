# Systems-test harness / companion mod final follow-up release audit (after the M2–4 BLOCK verdict)

Worked case: final read-only follow-up of a JVM game-mod systems-test harness
+ companion simulation mod
after the BLOCK verdict recorded in `harness-release-gate-audit-worked-example.md`
(ModArtifact id path traversal + stale harness jar/docs + missing rich parity JSON
integration). All fixes arrived as **uncommitted working-tree changes** — `git status
--short` on both repos, and read the untracked files (ParityExecutionSuite,
BenchmarkExecutionSuite, CompanionHarnessRegistration, CompanionGameTests) in full.

Outcome: **BLOCK (narrow)** — criteria 1–3 verified fixed, criterion 4 (stale docs)
only partially corrected, with three exact remaining lines. One unmet criterion in a
stated audit list = BLOCK even when every other criterion and all live evidence pass.

## Pattern A — constructor-funnel traversal fix (criterion 1)

- Strict id regex lives in the record constructor: `ModArtifact.java:9`
  `id.matches("[a-z][a-z0-9_-]{1,63}")` — no `/ \ . ..` possible.
- Verify **every** construction path funnels through that constructor: object form
  (`HarnessConfigLoader.java:172-187`) AND plain-string form (`:166-168`, id derived
  from a sanitized filename at `:335-343`). `IllegalArgumentException` → `ConfigException`
  at `:82-84`.
- Path uses are then provably single-element: `modsDirectory.resolve(id + "--" +
  cleanName)` with cleanName sanitized + `.jar` enforced, and `cache.resolve(id + "-" +
  sha512 + ".jar")` with sha512 validated 128-hex.
- Schema regex must equal code regex (`schemas/profile.schema.json:21` and `:31`), and a
  dedicated test must exist (`HarnessConfigLoaderTest.rejectsPathTraversalInModArtifactId`).
- Edge: uppercase-initial local filenames produce derived ids that fail the regex →
  profile rejected. Safe-by-fail, not a traversal; report as a non-blocking note.

## Pattern B — sidecar must not move the pass/fail signal (criterion 2)

Claim: "ParityExecutionSuite writes structured mismatches; GameTestXmlReportConverter
merges them into authoritative failures.json without a sidecar causing false PASS."
Four things to verify, in order:

1. The in-game writer FAILS the authoritative test whenever the detail list is
   non-empty: `ParityExecutionSuite.java:34` `context.assertTrue(failures.isEmpty(), …)`
   → XML failure ⟺ real mismatches.
2. The merge fires ONLY when the authoritative report already carries a failure for the
   matching suite (`GameTestXmlReportConverter.java:99`), enriched with `putIfAbsent`,
   consumed once (`:110`); otherwise the plain XML failure is recorded.
3. The `failed` count derives solely from authoritative XML failures (`:128-129`) — the
   sidecar can neither inject failures without an XML failure nor zero one out.
4. Malformed/oversized sidecar throws IOException → conversion fails loudly
   (fail-closed): bounded SafeConstructor YAML, 1 MiB cap, no aliases, nesting limit.

Prove the suite-name mapping against ONE real emitted report before trusting it: Fabric
XML `name="parityexecutionsuite.registered_parity_checks" classname="fabric-gametest-
api-v1:empty"` → `logicalSuite` yields `parityexecutionsuite`. Read the actual
`gametest-results.xml` from a live run, don't assume the format.

## Pattern C — defaults keyed on the requested task, verified at both layers (criterion 3)

"Promotion defaults to a fresh full authoritative benchmark when the documented command
omits `<harness>.benchmarkMode`" is a two-layer claim:

- Gradle layer: `build.gradle.kts:130-135` — `defaultBenchmarkMode = "full"` when
  `requestedTaskNames` contains `promoteBenchmarkBaseline`, then
  `providers.gradleProperty("<harness>.benchmarkMode").orElse(defaultBenchmarkMode)`;
  `:136-140` authoritative defaults to `mode == "full"`.
- Promotion CLI layer (defense in depth): `BenchmarkBaselinePromotion.java:35-48`
  re-validates on the OUTPUT report — status PASS, mode "full", authoritative true,
  non-empty results/environment/settings; create-only + name-escape guard `:52-57`.
- Freshness: the run task deletes report+run dirs (`prepareGameTestReports`, wired via
  runGametest deps) → every promotion re-runs from clean state.

## Pattern D — stale-docs re-hunt across ALL repos in the change set (criterion 4)

After a docs-correction pass, re-grep every repo, not just the "fixed" one:

- Vocabulary grep: `stub|staged|placeholder|later|not implemented|unimplemented` over
  all `.md` files in both repos.
- Same-file internal contradiction is the fastest staleness proof: companion mod
  `README.md:60` says integration is "staged in `<mod>-tests/`" while its own milestone
  checklist at `:68-69` marks live parity verification DONE. The file refutes itself —
  no external authority needed.
- Module-map staleness: `AGENTS.md:54` "CompanionSuiteRegistration stub" while the class is
  now a pure catalog (stub Javadoc removed in the diff).
- Status-line staleness: `docs/compatibility.md:31` "(stubs until `<mod>-fabric` produces
  jars)" while the jar exists and all six profiles passed the matrix.
- Harness side came back clean (grep zero hits) — the misses were all in the companion mod repo.

## Evidence discipline (read-only, no long tasks allowed)

- Use on-disk artifacts instead of re-running: `build/test-results/test/TEST-*.xml`
  (check mtime postdates the fixes; testcase `name=` attributes prove the fix-specific
  tests exist and pass), jar listings + mtimes, retained run logs.
- Matrix archive `/tmp/<harness>-matrix-final.tar.gz` → extract to `/tmp` and
  read: matrix-summary.json (6/6 profiles PASS, exit 0, missingSuites []), logs showing
  a fresh single-use Gradle daemon + fresh MC 1.21.1 server per profile,
  environment.json proving `<harness>` + `<companion-mod>` both loaded (declared 1 mod,
  47 loaded).
- Jar freshness cross-check: harness jar contains ParityExecutionSuite/
  BenchmarkExecutionSuite; companion mod jar contains CompanionGameTests/CompanionHarnessRegistration
  and does NOT bundle the harness SPI (compileOnly — 0 harness entries).

## Pitfalls hit this session

- Oversized shell one-liners (loops + greps + pipes) trip the terminal's hardline
  parser blocklist mid-audit; the command is saved to
  `<agent-cache>/blocked-scripts/` and must not be retried inline. Keep terminal
  commands small; put multi-step logic in execute_code.
- Verdict shape: lead with SHIP/BLOCK, then per-criterion file:line evidence, a
  confirmed-resolved list (so the reader knows checks actually ran), and make the
  remaining block trivially actionable (three doc lines here).
