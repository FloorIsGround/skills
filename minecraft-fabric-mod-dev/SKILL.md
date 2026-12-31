---
name: minecraft-fabric-mod-dev
description: Build, test and release Fabric Minecraft mods.
version: 0.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, fabric, mod-development, gametest, modrinth, multiplayer]
    related_skills: [minecraft-multiloader-mod-dev, minecraft-mod-load-testing]
---

# Fabric Mod Development

The playbook for building a gameplay Fabric mod end to end: architecture that stays cheap on big
servers, fast client GameTests, the multiplayer matrix, playtest worlds and a Modrinth release.
Every rule here came from a real mistake on a shipped mod (Beeings, MC 1.21.11); the
dated record is `references/lessons-log.md`. Load-testing method lives in
`minecraft-mod-load-testing`.

## When to Use

- Starting, extending or debugging a Fabric mod that adds behaviour to vanilla entities, blocks or worlds.
- Writing client GameTests or screenshot tests, or speeding up a slow test suite.
- Testing a mod with dedicated servers, vanilla clients or vanilla servers.
- Preparing a Modrinth (or GitHub) release.
- Porting to NeoForge/Forge or other versions: load `minecraft-multiloader-mod-dev` too (targeting
  all three loaders on 1.21.4+).
- Don't use for: server admin of modpacks (`gaming-automation-workflows`), live in-game inspection
  (`minecraft-interactive-lab`), MSPT/load measurement (`minecraft-mod-load-testing`).

## Prerequisites

- JDK 21 (e.g., `JAVA_HOME=$HOME/.jdks/temurin-21.<patch>`).
- Versions are queried, never remembered: Fabric meta (`https://meta.fabricmc.net/v2/versions/loader`,
  `/v2/versions/yarn/<mc>`), Fabric API maven metadata, Loom plugin portal. The Beeings pins
  (1.21.11) are in `references/build-setup.md`.
- Prism Launcher (Flatpak) for playtests. See `references/playtest-and-multiplayer.md`.

## Procedure

1. **Settle identity before writing code.** Mod ID, display name, package, license, author string
   and contact URL go into `fabric.mod.json`, the package root and the mixin config names in the first
   commit. *Done when* a rename would touch zero files. Beeings started as BeeChat, and the rename
   touched packages, mixin JSON, test outputs and the repo folder.
2. **Write the authority table.** For each piece of vanilla state the mod touches (anger, AI goals,
   inventory), record who owns it: vanilla, the mod, or the mod's flavour layer. Flavour must never
   overwrite vanilla-owned state or escalate it. *Done when* every state write in the design has an owner
   and a guard. Missing this caused the "angry bee turns happy" bug.
3. **Design the scheduler around players, not entities** (`references/performance-patterns.md`).
   No per-entity tick mixins for discretionary work. Sweep near each player on a staggered interval,
   use typed queries plus a spatial grid, and spend from a token budget prioritised by distance.
   *Done when* the worst-case cost is bounded by players × budget, not by entity count.
4. **Treat async results as stale until revalidated.** Anything computed off-thread (inference, path
   search) re-checks the world in its `finish` step: is the entity alive, is its state the same, is a
   player still near? *Done when* each async completion path has a revalidation guard and a test.
5. **Make networking optional on both sides.** Register receivers only when the mod is enabled and
   unregister them on server stop. A client must work against a vanilla server through a fallback
   that shares the server's pacing code or constants. *Done when* all four rows of the multiplayer
   matrix pass.
6. **Add fast client GameTests early** (`references/gametests-and-screenshots.md`). Turn off vsync,
   raise the FPS cap and lift the inactivity limit. Capture screenshots for every visual option.
   *Done when* the full suite runs in about a minute and each regression test was seen failing without its fix.
7. **Show visual choices as real screenshots** of the candidates side by side at noon, at midnight,
   with the HUD and with a name tag, before choosing a default. Add particles and motion last, and
   only if asked.
8. **Playtest in ready-made worlds.** Scout seeds for the target feature, then save worlds with time,
   weather and gamerules preset (`references/playtest-and-multiplayer.md`).
9. **Release** with `references/release-checklist.md`. *Done when* every checklist line is ticked
   or explicitly deferred by the user.
10. **Record lessons.** At the end of a project or a painful bug, add a dated entry to
    `references/lessons-log.md`. When a lesson recurs, promote it into the Procedure or Pitfalls and
    remove the duplicate wording.

## Pitfalls

- **Pausing an empty dedicated server.** Recent versions pause when no players are online
  (`pause-when-empty-seconds`). Fake-player tests and unattended servers need `=0`.
- **Gamerules quietly break scenarios.** Entity cramming kills packed mobs, a glass roof stops rain,
  and `doDaylightCycle`/`advance_time` changes the light. Assert the scenario really happened
  (counts > 0) before reading any metric.
- **Fabric `FakePlayer`.** Add it with `world.onPlayerConnected(player)` only. Calling `spawnEntity`
  first makes a duplicate that gets discarded, so player-centred logic sees nobody.
- **Async replies are fast enough to race HARD events.** A calm reply finishing after the bee was hit
  will overwrite the anger unless step 4's guard exists.
- **A client-only fallback drifts.** Beeings' fallback had no budget and was chatty on vanilla servers.
  Port pacing changes to both paths in the same commit.
- **1.21.11 Loom plugin ID is `net.fabricmc.fabric-loom-remap`** for Yarn projects. Client
  GameTests on 1.21.11 need `fabric.client.gametest.disableNetworkSynchronizer`, or they stall while joining a world.
- **Unknown CLIs are not probes.** Never run `<tool> --help` on a GUI or recorder app (for example
  `lapse`) to learn its flags: it launched the app and a screen recorder. Read its source,
  `--help` docs online or the man page first.
- **`pkill -f pattern` can match your own shell.** Kill by PID or by an anchored `pgrep -f "^bash \./..."`.

## Verification

- `./gradlew build` passes, including unit tests and compilation of every extra source set.
- `./gradlew runClientGameTest` passes in about a minute; screenshots are written under `build/`.
- Multiplayer matrix: modded server with modded client, vanilla client on the modded server, and
  modded client on a vanilla server have each been joined by a human.
- The release checklist is complete, and `references/lessons-log.md` has an entry for this project.
