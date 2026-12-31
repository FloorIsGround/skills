---
name: minecraft-mod-load-testing
description: Measure a Fabric mod's server cost against vanilla.
version: 0.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, fabric, performance, mspt, jfr, load-testing]
    related_skills: [minecraft-fabric-mod-dev]
---

# Minecraft Mod Load Testing

Proves whether a Fabric mod is cheap enough for a busy server or modpack. It runs a headless dedicated server per
scenario with fake players and scripted entity counts, and compares MSPT against a vanilla
baseline with the mod disabled. It also profiles hotspots with JFR. The pattern was built for
Beeings; its harness (`loadtest/` in that repo) is the reference implementation to copy.

## When to Use

- Before a release, or after any change to tick-path code, scheduling or entity queries.
- When someone asks "will this lag a big server?" Answer with numbers, not reasoning.
- Don't use for: client FPS (use a client GameTest with a timer), or correctness (use GameTests).

## Harness shape (copy from Beeings)

- A `loadtest` Gradle source set that is its own Fabric mod (`<modid>-loadtest`). It is only on
  the dev classpath and never in the release jar. `check` depends on compiling it.
- Mixins that only read: counters and accessors. The mod's behaviour is unchanged. Inject
  counters at the real effect site (for example the `PUTFIELD` that stores a directive), not at
  method HEAD where rejected calls also count.
- A `loom.runs.serverLoadTest` entry with a separate `runDir`. The scenario is passed as
  `-Ploadtest.args="bees=200,layout=dense,players=2,model=12m,rain=0,jfr=0"`.
- The driver forces gamerules (cramming 0, `ADVANCE_TIME` false), spawns entities, adds
  `FakePlayer`s, warms up (400 ticks), then measures (1200 ticks) from
  `MinecraftServer.getTickTimes()`. It writes `results.json` and an optional `.jfr`.
- `run-all.sh` creates a fresh run dir from `template/` for each scenario. It supports
  `quick` and `only <names>`; baseline rows are the same scenarios with `enabled=false` in the
  mod config. `aggregate.py` builds the
  markdown table and `analyze-jfr.py` lists the top frames.

## Procedure

1. **Check the machine is quiet.** Load average must be under about 1 before starting, and the
   run aborts if it climbs. Other games, builds or agents running at the same time made the
   early numbers meaningless. *Done when* the watchdog logs the load average
   alongside each scenario.
2. **Run the quick smoke** (3 runs, about 4 min) before the full matrix (about 2 h). *Done when*
   the smoke shows nonzero mod counters.
3. **Check every scenario actually ran.** Entity count at the end of the window equals the
   count spawned; fake players are online; the mod's counters (observations, jobs, effects) are
   above 0; rain scenarios report rain on the entities. *Done when* no row in the aggregate table
   has a zero counter or missing entities (Beeings checked this by eye; make `aggregate.py` flag it).
4. **Compare against the baseline.** Report the mod's added MSPT (mean, p95) per scenario and the
   share of the server thread from JFR, not raw MSPT alone. *Done when* each row has a delta and
   noisy rows are rerun.
5. **Supervise long runs with a shell watchdog**, not an agent check-in. Cron or a
   background loop watches the runlog's mtime, the process (`pgrep -f "^bash \./loadtest/run-all\.sh"`)
   and the load average, and alerts if any stall. *Done when* the watchdog fired correctly in a
   deliberate stall test, or has run for the whole matrix.
6. **Record the results** in `loadtest/RESULTS.md` with the date, commit, machine state and
   scenario list, and commit them. *Done when* the table is committed next to the code it measured.

## Pitfalls

- **`pause-when-empty-seconds`** must be `0` in the template. Otherwise a server whose only
  players are fake pauses, and the matrix stalls (1h45m lost).
- **Entity cramming** (gamerule 24 by default) kills dense herds. Set `MAX_ENTITY_CRAMMING` to 0.
- **Weather needs sky access.** A glass roof blocked rain. Run rain scenarios on an open layout.
- **Fake players** must be added only via `world.onPlayerConnected(player)`.
- **Boolean args**: accept `1/true/yes/on`. A parser that only took `true` silently turned
  `rain=1` and `jfr=1` off.
- **Watchdog false alarms**:
  - A "crash" regex matched the `fabric-crash-report` module name.
  - `pgrep -f` matched its own parent's command line.
  - A stale runlog from an earlier run was read.
  Anchor every pattern and key on the current run ID.
- **Never `pkill -f`** broad patterns. It killed the calling shell (exit 144). Kill exact PIDs.
- **Two test runs in one checkout** (yours and a subagent's) corrupt `run/` and the results.
  Use one runner per checkout, or separate worktrees.

## Verification

- `loadtest/RESULTS.md` has a dated table from a quiet machine, with nonzero counters in every
  row and baseline deltas.
- The JFR top frames show where the mod's time goes. For Beeings after the scheduler rewrite,
  the mod was about 1% of the server thread.
