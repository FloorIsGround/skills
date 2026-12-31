---
name: minecraft-multiloader-mod-dev
description: Ship one mod on Fabric, NeoForge and Forge, 1.21.4+.
version: 0.2.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, fabric, neoforge, forge, multiloader, multiversion, stonecutter]
    related_skills: [minecraft-fabric-mod-dev, minecraft-mod-load-testing]
---

# Multi-Loader, Multi-Version Mods

Target policy: every mod supports Fabric, NeoForge and Forge on Minecraft
**1.21.4 and later**, from one source tree. Beeings was ported this way on 2026-11-19: 12 targets,
all built, unit-tested and smoke-tested in game. Claims are tagged **[verified]** (built and run by
us) or **[research]** (sourced only). Log every port in `references/lessons-log.md`. For
single-loader basics (scheduler, GameTests, release), see `minecraft-fabric-mod-dev`.

## When to Use

- Porting a mod to another loader or Minecraft version, or starting a mod meant to be multi-loader.
- Adding a new Minecraft version to an existing Stonecutter project.
- Deciding which versions and loaders a release will cover.
- Don't use for: modpack or server admin (`gaming-automation-workflows`).

## Target policy

| Anchor | Loaders | Why |
|---|---|---|
| 1.21.4 | Fabric, NeoForge, Forge | Floor of the range; entity render states exist [verified] |
| 1.21.8 | Fabric, NeoForge, Forge | Last version before submit-based rendering [verified] |
| 1.21.11 | Fabric, NeoForge, Forge | Last obfuscated release |
| Latest 26.x (26.3 now) | Fabric, NeoForge, Forge | Unobfuscated, Mojang names, Java 25 [verified] |

Add a patch version in between only when an existing jar already works on it, or a user asks.
A 1.21.1 backport (main NeoForge modpack line) is optional, only if users ask; it needs a
pre-render-state bubble variant. 1.20.x is out of scope. Every metadata file (`fabric.mod.json`,
`neoforge.mods.toml`, `mods.toml`) and the Modrinth version must state exactly the tested range.

## Layout (Beeings is the reference: github.com/FloorIsGround/beeings, branch `multiloader`)

- One `src/main` tree; Stonecutter 0.10 builds subprojects `versions/<mc>-<loader>` with
  `build.fabric.gradle.kts` (Loom via `dev.kikugie.loom-back-compat`), `build.neoforge.gradle.kts`
  (ModDevGradle 2.0.x) and `build.forge.gradle.kts` (ForgeGradle 7.0.40). Per-target versions go in
  `stonecutter.properties.toml`. The start was the official template
  `stonecutter-versioning/stonecutter-template-multiloader` plus a ForgeGradle 7 script.
- Shared logic calls loader-free hooks (`BeeingsServer.levelTickEnd(...)`, `BeeingsClient.tick(...)`)
  and a tiny `BeeingsPlatform` interface (config dir, can-send, send). Each loader's entrypoint
  package (`fabric/`, `neoforge/`, `forge/`) is wrapped in `//? if <loader> {` and only forwards
  events. *Done when* `grep -r "net.fabricmc\|net.neoforged\|net.minecraftforge"` hits nothing outside
  those packages.
- Prefer vanilla over loader APIs wherever possible: for example, a mixin-added field on the render
  state instead of Fabric's `RenderStateDataKey`, and `chunkMap.getPlayers(chunkPos, false)` instead
  of `PlayerLookup.tracking`.
- Version differences: simple renames become Stonecutter `replacements { string(cond) { replace(old, new) } }`
  in `stonecutter.gradle.kts`. Real API changes go behind `//? if >=X {` in a few seam files
  (`compat/Anger`, the bubble render method, loader adapters).

## Procedure (each new target or port)

1. Get the newest builds from the official sources (Fabric meta and maven, NeoForge maven metadata,
   Forge `promotions_slim.json`), add `match("<mc>", loaders...)` and its property sections, then
   compile only that target (`./gradlew :<mc>-<loader>:compileJava`). *Done when* it configures and
   dependencies resolve.
2. Group compile errors by symbol, and look up each replacement in the real jars with `javap`
   (`references/porting-toolkit.md`), never from memory. Use renames for one-to-one swaps and
   conditionals for shape changes. *Done when* every target compiles.
3. Edit an inactive loader's code by switching the active project first ("Set active project to
   <target>"). Write normal `//? if` code, then switch back to the default target before committing.
   *Done when* `head -1 stonecutter.gradle.kts` shows the default active target.
4. `./gradlew build`: every jar plus unit tests on every target. Then the primary GameTests
   (Fabric 1.21.11). *Done when* all of them pass.
5. Run `python3 tools/smoke.py <target>` for **every** target. It starts the dev server with RCON,
   joins the dev client, spawns and hurts bees, captures the game window and scans both logs.
   Look at every screenshot. *Done when* each target reports OK and its screenshot shows the feature.
6. Promote tags here, and add a dated lessons-log entry.

## Pitfalls

- **Compiling proves nothing about mixins.** Wrong targets, classloader splits and missing
  `minVersion` only show at runtime. Two of the three Forge failures appeared only in the smoke run.
- **Gradle must run on Java 25** for Stonecutter 0.10; toolchains still compile 1.21.x for Java 21.
- **Forge dev runs need `net.minecraftforge.gradle.merge-source-sets=true`.** Without it, FML loads
  the mod's classes outside the game layer and mixins fail with
  `VerifyError: X is not assignable to Goal`. [verified]
- **Forge mixins:** declare configs in the jar manifest (`MixinConfigs`) and with `--mixin.config=`
  run args; no refmap. Keep `compatibilityLevel` at `JAVA_21` even on 26.x (Mixin 0.8.7), and
  include `"minVersion"`. [verified]
- **Forge EventBus 6 (1.21.4) vs 7 (1.21.8+)**, and the cancellable-bus lambda ambiguity:
  `references/version-boundaries.md`.
- **Prefer vanilla hooks for per-tick client work.** Forge 1.21.11's client tick event fired only once for
  us, and nothing errored, so only a disabled-server smoke run revealed it. Use a `Minecraft.tick` mixin, and
  use an explicit server→client announcement rather than channel presence for "server runs the mod". [verified]
- **ForgeGradle 7 only launches runs named like its userdev configs** (`client`, `server`, `data`,
  `gameTestServer`). A custom run such as `serverLoadTest` fails with "no value for mainClass", and
  copying the main class doesn't help, because the Slime Launcher classpath is missing. Instead, switch
  the `server` run into another mode when the alias task is requested
  (`gradle.startParameter.taskNames`), and put the extra source set on `runtimeOnly`; calling
  `classpath(...)` on the run replaces the launcher. [verified]
- **Dev-only harness mods across loaders:** keep the harness loader-free. Drive it with a vanilla
  `MinecraftServer.tickServer` mixin and a vanilla `ServerPlayer` bot with a channel-less
  connection. Each loader then adds only a descriptor (`fabric.mod.json` / `neoforge.mods.toml` /
  `mods.toml`) plus an empty `@Mod` class. Loaders' "can send?" checks read the netty channel, so
  wrap the platform so bots count as vanilla clients. [verified]
- **ModDevGradle `runClient --args` replaces the main class.** Pass extra game args through a
  `-PclientArgs` property that each build script appends to its client run. [verified]
- **26.x dev servers enable the whitelist by default.** Set `white-list=false` for automated joins. [verified]
- **Keep non-resource files out of `assets/`.** Uppercase names such as model files get logged as
  invalid resource paths on every loader. Beeings ships them under `beeings/models/`. [verified]
- **Window captures:** find the game window by the client's PID, never by title (a browser tab
  titled "...Minecraft..." got captured once). Convert with `-pix_fmt rgb24`, or the 3D world comes
  out transparent or white. [verified]

## Verification

- `./gradlew build` produces one jar per target, and unit tests pass on all targets.
- `build/smoke/<target>.txt` says OK for every target, and each screenshot shows the feature.
- Metadata ranges equal the tested versions; the lessons log and tags are updated.
