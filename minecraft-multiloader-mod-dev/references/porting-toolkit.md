# Porting toolkit

## Yarn → Mojang names

1. Run `./gradlew migrateMappings --mappings "net.minecraft:mappings:<mc>" --overrideInputsIHaveABackup`
   on a branch. Repeat with `--input <dir>` for **every** source set: without `--input` it only does
   `src/main/java`. Run it per directory for client, gametest, test and extra sets.
2. Then switch the mappings line to `loom.officialMojangMappings()` and compile everything.
3. Known misses:
   - It invents bogus same-package imports (`import BeeingsConfig;`). Delete every
     `^import [A-Za-z_]+;$`.
   - It skips names inside lambdas whose parameter types it can't resolve, which hits client
     GameTests the hardest. Fix those by lookup.
   - Mixin `method = "..."` strings were remapped correctly, but re-check them anyway.
4. Lookup table: join Loom's two cached tiny files on intermediary names:
   `~/.gradle/caches/fabric-loom/<mc>/net.fabricmc.yarn.*/mappings.tiny` (Yarn) and
   `.../loom.mappings.*/mappings.tiny` (Mojang). The header is `tiny 2 0 official intermediary named`,
   so strip the newline before indexing. Beeings' 40-line script: query `getEntityWorld` → `level`, etc.

## Finding the real API of a version

Use `javap -cp <jar> <class>` (add `-p` for private members, `-c` for bodies). Jars:

- Fabric/Loom (Mojang-named): `<project>/.gradle/loom-cache/minecraftMaven/net/minecraft/minecraft-merged-*/<mc>-loom.mappings*/...jar`;
  for 26.x, `~/.gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-merged-deobf/<mc>/...jar`.
- Fabric API modules: `~/.gradle/caches/modules-2/files-2.1/net.fabricmc.fabric-api/<module>/<ver>/...jar`.
- NeoForge: `~/.gradle/caches/modules-2/files-2.1/net.neoforged/neoforge/<ver>/*/neoforge-<ver>-universal.jar`.
- Forge: `<project>/.gradle/mavenizer/repo/net/minecraftforge/forge/<mc>-<ver>/forge-<mc>-<ver>.jar`.
- Forge MDK (`build.gradle`, `gradle.properties`) is the truth for build flags such as merge-source-sets
  and the eventbus validator version.

To find a renamed member, extract the classes (`unzip`) and use `grep -rla <oldName>`, or javap the
likely owner and grep for related words.

## Runtime smoke (`tools/smoke.py <target>` in Beeings)

- Dev server: RCON on 25575, port 25570, offline mode, flat world, `pause-when-empty-seconds=0`,
  `white-list=false`, run dir `run/<loader>-<mc>-server`.
- Dev client: `:<target>:runClient -PclientArgs="--quickPlayMultiplayer 127.0.0.1:25570 --username Smoke"`
  (all three build scripts append `clientArgs`). Write `options.txt` to skip onboarding, the
  multiplayer warning and sound.
- RCON drives the test: tp the player, summon `NoAI` bees in view,
  `damage <bee> 1 minecraft:player_attack by Smoke`, give a flower. Then capture with
  `xwd -id <window owned by the client PID>` | `ffmpeg -pix_fmt rgb24`.
- Error scan: mixin apply/injection errors, `VerifyError`, `NoSuchMethodError`, missing `minVersion`,
  crash reports. Look at the image; a clean log alone is not proof the feature rendered.
- Popping game windows: tell the user before a batch; a run takes about 2–3 minutes per target.
