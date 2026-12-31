# Multi-loader lessons log

Add a dated entry for each port: the source and target (loader and version), what broke,
the seam added, how long it took, and which tags in `version-boundaries.md` it promoted to
[verified]. When a lesson recurs, promote it into `SKILL.md`.

## 2026-11-19 Starting point (Beeings)

- Beeings is Fabric-only, MC 1.21.11, Yarn names.
- The engine, mind and brain packages (~1,180 lines) have zero Minecraft or loader imports,
  so they are ready to become `core`.
- Scope was decided as 1.21.4+, all three loaders, with 1.21.1 as an optional backport.
  1.20.x was dropped to avoid Java 17 and the pre-1.20.5/pre-1.21.2 API changes.
- The loader- and version-bound parts are: the `BeeingsServer` and `BeeingsClient` entrypoints;
  the tick and networking registration; `BeePayloads`; the bubble renderer and its two renderer
  mixins; and three server mixins (bee, beehive, server world).

## 2026-11-19 Beeings port: 12 targets in one day

- **Order that worked:**
  1. Migrate to Mojang names in the single-loader build, then re-run tests.
  2. Add a loader seam (`BeeingsPlatform` plus hooks), still single-loader, then re-run tests and the load smoke.
  3. Convert to Stonecutter with Fabric and NeoForge on 1.21.11.
  4. Add the other versions.
  5. Add Forge.

  Committing at each step kept regressions attributable.
- **Compile errors per new version, before fixes:** 1.21.8 had 80 and 1.21.4 had 87, mostly the bee
  package move. 26.3 had 38: renames, plus three NeoForge changes. Three string swaps cleared most of
  1.21.8 and 1.21.4.
- **Smoke runs found what compiling could not:**
  - the Forge classloader split (merge-source-sets);
  - Forge's missing mixin `minVersion`;
  - the 26.x dev-server whitelist;
  - MDG `--args` replacing the main class;
  - invalid resource paths from model files under `assets/`.
- **Delegation:** a parallel research probe for Forge ran alongside the
  Fabric/NeoForge work in a separate scratch directory. It returned verified APIs, evidence logs and
  a build script, which saved hours. Its note about merge-source-sets was missed at first; read
  delegated reports fully before wiring things in.
- **Window capture once grabbed a browser tab** because of a title match; that image was deleted.
  Always match by PID.
- **Wrapper upgrade:** the old `distributionSha256Sum` stays in `gradle-wrapper.properties`. Take the
  new checksum from `services.gradle.org/.../*.sha256` and never trust the downloaded file's hash.

## 2026-11-19 Client fallback on disabled servers

- **Symptom:** on NeoForge and Forge, a server with Beeings *disabled* still advertised the hello
  channel, so clients showed no bubbles at all.
- **Fix:** the server announces Beeings per connection only when it's enabled. The client keys
  "server mode" to the connection object, so it needs no disconnect hooks.
- **The new disabled-mode smoke run exposed two more problems:**
  - Fallback bubbles are short-lived and appear quickly, so a single late capture missed them.
    The smoke now takes three captures.
  - Forge's client tick listener fired once and then never again. Moved to a vanilla mixin.
- **Debugging pattern that worked:** temporary `LoggerFactory` lines at schedule, finish and tick,
  run one smoke, read `run/<target>/logs/latest.log`, then restore the file from a backup copy. Log
  "first call" and a counter, not a game-time modulo: a modulo can hide whether the code ran at all.

## 2026-11-19: Beeings load tests on NeoForge and Forge

- Made the Fabric-only harness loader-free: a vanilla `MinecraftServer.tickServer` mixin, a vanilla
  `ServerPlayer` bot and per-loader descriptors only. Re-measured Fabric too, so all loaders ran the same code.
- ForgeGradle 7 cannot launch a custom-named run. The `server` run switches modes when `runServerLoadTest` is requested.
- Identical 200-bee runs varied by up to 0.8 ms of server tick time. A single run per side made Forge look
  +0.9 ms; three repeats per side reduced that to within noise. Always run baseline repeats before
  reporting a per-loader difference, and average them rather than taking the first file (the old aggregator
  took the first file, and a stale `-r2` run had sorted first).
