# Blood Toolchain Lifecycle, Marrow Pinning, and Upstream Tracking

Detailed runbook for managing multiple fast-moving Blood projects alongside downstream hosts (such as Marrow) that occasionally require compiler or SDK pins.

## 0. Authoritative Blood References & Local Paths

- **Live compiler docs (source of truth for active version):** `blood guide list` (`overview`, `std`, `language`, `ownership`, `effects`, `bytes`, `packages`, `concurrency`, `testing`, `ui`, `perf`, `ffi`, `style`, `naming`, `traps`), `blood show <sym> --sig`, `blood map --sig`.
- **Upstream Blood repo & specs:** https://github.com/anomalyco/blood
  - `docs/blood-defaults.md`, `docs/invariants.md`, `docs/style.md`, `docs/compiler-workflow.md`, `docs/targets.md`
  - Upstream Blood skill: `skills/blood/` in `anomalyco/blood`
  - Standard library & first-party packages: `std/` and `pkg/`
- **Local toolchain & linker paths:** `~/.blood/bin/blood` (symlinked via `~/.blood/default` -> `~/.blood/toolchains/vX.Y.Z`), Clang 16+ wrapper at `~/.local/bin/clang-blood` (`BLOOD_CC`).

## 1. Blood Toolchain Lifecycle (Latest-First)

Blood installs toolchains under `~/.blood/toolchains/vX.Y.Z` with `~/.blood/bin/blood` symlinked through `~/.blood/default`.

### Keep global Blood on latest
```sh
blood update --check     # exit 0 = current, 1 = update available, 2 = error
blood update             # downloads from anomalyco/blood GitHub Releases + SHA-256 check
blood toolchain list     # confirms newest version is active (*)
```

- **Unpinned projects (default):** Do not set `toolchain:` in `workspace.blood` or `package.blood`. Every `blood check`, `blood test`, and `blood build` automatically runs the current default release.
- **After upgrading Blood on a project with `.Blood` deps:** First-party packages (`regex`, `http`, `math`, `verify`, etc.) resolve to the compiler's exact `vX.Y.Z` release tag. Run:
  ```sh
  blood pkg update
  blood pkg lock
  blood check && blood test && blood lint
  ```
- **Testing before promoting a new release globally:** Install without changing default, then test one repo with an override:
  ```sh
  blood toolchain install X.Y.Z
  BLOOD_TOOLCHAIN=X.Y.Z blood check && BLOOD_TOOLCHAIN=X.Y.Z blood test
  blood toolchain default X.Y.Z
  ```

### Per-repo compiler pin (only when required)
When a downstream runtime requires an older or exact Blood compiler:
```sh
blood toolchain use X.Y.Z    # writes toolchain: "X.Y.Z" into workspace.blood or package.blood
```
- `blood` walks up from the current directory, reads `toolchain: "X.Y.Z"`, downloads `vX.Y.Z` into `~/.blood/toolchains/` if missing, and dispatches it transparently—without changing `~/.blood/default` for your other projects.
- To check whether the pin can be bumped or removed once the downstream runtime updates:
  ```sh
  BLOOD_TOOLCHAIN=local blood check
  BLOOD_TOOLCHAIN=local blood test
  ```
- Offline / CI enforcement: set `BLOOD_TOOLCHAIN_AUTO=0` or `BLOOD_OFFLINE=1` so a missing toolchain fails loudly instead of downloading mid-build.

## 2. Managing Marrow & Other Pinned Downstream Ecosystems

Marrow (`MarrowMC/marrow`) targets standalone vanilla Minecraft (currently `26.4.1`, JDK 25 FFM) and moves in rapid patch releases (`0.3.x`), decoupling its SDK version (`v0.3.x`) from Minecraft's version while pinning a tested Blood compiler release per Marrow release.

### Architecture rule: isolate the Marrow seam
Split every Marrow mod into two clean halves inside the package:
- **Pure Blood core** (data structures, parsers, simulation, AI/inference, config, scheduling): zero `marrow.*` imports. Compiles and tests directly against latest Blood via `blood test` in milliseconds.
- **Thin Marrow adapter** (`lib.blood`, hooks, rendering, net, directives): the only files importing `marrow.*`. Tested via `marrow.SimHost` (`marrow test`) and live headless `marrow mc-driver`.

When Marrow releases a new SDK or bumps its required Blood version, only the thin adapter layer needs attention.

### Marrow upgrade & compatibility checklist
1. Check Marrow's latest release tag and required Blood version (`gh release list --repo MarrowMC/marrow --limit 5` and Marrow's `README.md` / `CHANGELOG.md`).
2. Check ABI compatibility: Marrow maintains a table of backward-compatible `SDK_SCHEMA_HASH` values within an ABI major version, so stable mods do **not** need immediate rebuilds on every patch release unless they want newly added SDK primitives.
3. Keep `marrow.blood` + `package.blood` aligned with the installed Marrow SDK version (`marrow --version`, `marrow skill`), and verify with:
   ```sh
   marrow check .
   marrow test
   marrow fuse --compile ...
   ```
4. Never commit extracted Mojang or third-party non-permissive assets (such as vanilla font bitmaps) as workarounds for missing host primitives.

## 3. "Stop, File, Park" for Missing Upstream Primitives

When a downstream project hits a missing Blood language/stdlib feature or Marrow SDK/host primitive:

1. **Audit upstream `main` and open issues first** (`anomalyco/blood` or `MarrowMC/marrow`)—fast-moving upstreams frequently ship the exact primitive between releases.
2. **File one minimal, actionable upstream issue** following the repo's `CONTRIBUTING.md` and `.github/ISSUE_TEMPLATE/*.yml` (exact version/commit inspected, concrete mod use case, minimal proposed API, no em dashes or model IDs for Marrow).
3. **Park the blocked slice explicitly** in a small `UPSTREAM.md` (or GitHub issue) in the downstream repo (example from Beeings' earlier `v0.3.6` -> `v0.3.8` cycle):
   ```markdown
   | Feature | Blocked On | Upstream Issue | Target Release | Status |
   | --- | --- | --- | --- | --- |
   | 3D outlined text, stateful jobs, mob nav | Marrow SDK primitives | MarrowMC/marrow#592 | >= v0.3.8 | Shipped in v0.3.8 |
   ```
4. **Automate wake-ups across projects:** Use a scheduled watcher (CI cron or `/schedule`) that checks tracked upstream issues (`gh issue view <N> --json state`) and latest releases (`gh release list`), then kicks off an upgrade pass only when a tracked issue closes or the target release ships.
5. **Reuse shared plumbing from `<blood-marrow-repo>`:** Pull common `BLOOD_CC`/SDK resolution (`tools/lib/marrow-env.sh`), build/test/fuse/pack/smoke scripts (`tools/`), CI/release workflow templates (`.github/workflows/templates/`), and reusable `Library`/`Kit` packages (`mods/marrow_wire_lib`, `mods/marrow_hud_kit`) instead of re-implementing them per mod repo.
