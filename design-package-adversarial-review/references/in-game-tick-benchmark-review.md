# In-game tick-level measurement audits (worked case: tps-mspt-measurement design review)

Worked case: adversarial review of a design for a Spark-backed raw-tick (MSPT/TPS) benchmark
in a JVM game-mod systems-test harness (MC 1.21.1 Fabric, Spark 1.10.109). Deliverable was
ranked findings + concrete acceptance checks. No edits.

## Why this is a distinct audit shape

The design's own cross-validation ("compare raw tick timing against Spark's rolling MSPT")
looks strong but is **structurally blind** to anything that lands inside BOTH measurements —
the two share the same START/END_SERVER_TICK boundaries. The adversarial job is to find the
polluters and boundary conditions that inflate both sides equally, plus the paths where the
measurement silently measures nothing.

## Verification moves that settled claims (reuse these)

1. **Disassemble the actual Minecraft jar for lifecycle claims** — extract
   `net/minecraft/server/MinecraftServer.class` from the yarn-mapped merged jar under
   `~/.gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-merged/<ver>/...`
   and `javap -c -p` it (JDK under `~/.gradle/jdks/<name>/bin/`). Proved: TestManager.tick
   ordering vs ServerWorld.tick, `SharedConstants.isDevelopment` gate, autosave interval
   constant `max(300, 100*tickRate)` and its position inside `tick()`, the `tickTimes[100]`
   ring buffer, sprint mechanics.
2. **Pull the provider's real API contract** (`spark.lucko.me/docs/Developer-API` + pinned
   jar inspection), not the design's paraphrase. Caught: `SparkProvider.get()` throws
   (`IllegalStateException`) rather than returning null; CPU is a windowed average (no
   snapshot semantics); GC is cumulative-since-start; `mspt()/tps()` return null on
   unsupported platforms.
3. **Diff the design's env-gate requirements against the actual comparator fields** —
   `BenchmarkEnvironment.FIELDS` was a strict subset (no artifact hashes, JVM flags, seed,
   CPU model, sim/view distance). Also trace how profile `jvm:` args reach the JVM: only the
   matrix runner forwards them, so the design's direct-run command silently skips them.
4. **Check workload actually does work**: executor calls `setAiDisabled(true)` (zero
   pathfinding), spawn grid 3×3 + `maxEntityCramming=24` (most mobs die), sim-distance 2
   (outer mobs frozen), unpinned `level-seed` (per-replicate random worlds).

## Finding categories that recur in tick-level measurement designs

- **In-window pollution invisible to cross-validation**: autosave (every 2000 ticks at 20
  TPS in 1.21.1), GC pauses, chunk gen. Both measurement channels share boundaries → the
  "they agree" check passes while absolute numbers lie. Fix: suppress/account for the
  polluter and assert its absence in-window.
- **Boundary misalignment**: arm/disarm driven by an in-tick callback (GameTest `runAtTick`
  fires after the world tick and after START_SERVER_TICK) → partial first sample and a
  one-tick lag between scheduled actions and world effect. Fix: arm/disarm on the server-tick
  events; assert sample count == policy exactly; fix the tick-index convention once.
- **Window population mismatch**: time-windowed rolling aggregates (Spark 10s/1m/5m) vs an
  N-tick exact window compare different sample populations; partial windows must be labeled.
- **Constant-overhead dilution**: fixed per-tick framework/provider overhead biases
  candidate/reference ratios toward 1.0 (masks regressions). Demand a sensitivity check —
  injected known-delay must move MSPT by the injected amount — not just a no-op noise floor.
- **Fail-closed surface too narrow**: designs that null-check a provider that throws;
  truncation (sample count < policy) silently producing stats; baselines promotable without
  Spark presence / sample count / scenario identity.
- **Environment-gate drift**: design §gates list fields the comparator never compares, and
  configuration paths (profile jvm args) that differ between invocation styles without being
  recorded.

## Acceptance-check deliverable shape

Group checks by focus area (boundaries/lifecycle · materialization/env · reporting/baseline ·
testability), each phrased as a falsifiable assertion ("recorded sample count exactly equals
policy.measuredTicks, else INVALID"), e.g.:

- A1 arm on END_SERVER_TICK of last warmup tick; sample count == measuredTicks else INVALID;
  first/last samples full ticks.
- A3 injected known-delay workload raises raw median AND Spark MSPT by the expected order of
  magnitude (sensitivity guard against dilution).
- B1 autosave suppressed in-window and zero `saveAll` asserted; B2 `level-seed` pinned and
  recorded; B4 direct runs apply profile `jvm:` args (or matrix-only).
- C1 p99 + MAD with the same percentile method as p95; C2 Spark cross-check like-for-like
  (same wall-clock tail) with window coverage stated; C4 baseline promotion refuses on sample
  count / Spark absence / env gate / scenario identity / failed replicate and stores median +
  p95 + miss fraction.
- D1 pure-JVM tests for stats, arm/disarm state machine (injected event times), provider
  fail-closed shapes, promotion refusal matrix; D3 live counters > 0 (path requests) and live
  count == spawned count in-window.
