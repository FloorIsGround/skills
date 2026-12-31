# Build setup (verified Nov 2026 on Beeings)

These pins worked together on 2026-11-18. Always re-query them for a new project.

```properties
minecraft_version=1.21.11
yarn_mappings=1.21.11+build.6
loader_version=0.20.1
loom_version=1.14.10
fabric_api_version=0.141.6+1.21.11
```

- Gradle 9.2.1 wrapper, JDK 21 toolchain, `options.release = 21`.
- The plugin is `id 'net.fabricmc.fabric-loom-remap' version "${loom_version}"` (Yarn mappings).
- Use `loom { splitEnvironmentSourceSets() }`, with the client code in `src/client/java` and a
  mod entry containing both the main and client source sets.
- Extra dev-only mods (load tests, scouts) get their own source set and their own
  `fabric.mod.json` and mod ID. Register them under `loom.mods` and give them a dedicated
  `loom.runs` entry. They are not part of `jar`.
- Make `check` depend on compiling extra source sets, so `./gradlew build` catches breakage in them.
- `processResources` expands `${version}`, `${minecraft_version}` and similar placeholders
  into `fabric.mod.json`.

## Yarn vs Mojang names

Yarn ends at 1.21.11. 26.1+ is unobfuscated, Mojang names only, plugin `net.fabricmc.fabric-loom`
(Loom 1.15+, Gradle 9.4+). Write new code in Mojang names if it may go multi-loader
(`minecraft-multiloader-mod-dev`).

Code written with Mojang mapping names won't compile against Yarn. When a symbol is
"not found", check the Yarn name in the decompiled sources (`./gradlew genSources`), or with
`javap` on the mapped jar in `.gradle/loom-cache`, before assuming a dependency problem.

Examples on 1.21.11:
- `ServerWorld` (not `ServerLevel`)
- `BeeEntity.hasAngerTime()`
- `ChunkSectionPos.asLong`
- `LightmapTextureManager.applyEmission`
- `TextRenderer.drawWithOutline`
- `GameRules.MAX_ENTITY_CRAMMING` and `GameRules.ADVANCE_TIME` with `setValue(rule, value, server)`

## Rendering (1.21.9+ render-state pipeline)

- Entity extras render through the render state. Add fields to the state, fill them in
  `updateRenderState`, and submit text with `submitText(...)`.
- A nonzero outline colour routes to the glow-ink outline path, which reads well without a
  background plate.
- Clamp light with `applyEmission(light, 9)` so labels stay readable at night.
- The label height is `state.height + offset`. Add the name-tag offset only when a display name
  is actually present.
