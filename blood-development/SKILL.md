---
name: blood-development
description: "Build, test, and manage Blood projects and toolchains."
version: 0.4.0
author: FloorIsGround
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [blood, toolchain, lifecycle, marrow, packages]
    related_skills: [practical-shipping, source-built-app-updates]
---

# Blood Development & Lifecycle

Build, verify, and maintain Blood language projects while keeping pace with fast-moving `0.0.x` compiler releases and downstream ecosystems such as Marrow. Default to tracking the latest Blood toolchain for general projects, and pin a compiler version only when a host runtime or framework explicitly requires it.

## When to Use

- Creating, editing, debugging, or testing a Blood package or workspace (`package.blood`, `workspace.blood`, `*.blood`).
- Upgrading Blood (`blood update`), switching toolchains (`blood toolchain`), or updating `.Blood` dependencies (`blood pkg update`).
- Managing downstream ecosystems (such as Marrow Minecraft mods) that temporarily require a pinned Blood version or are waiting on upstream primitives.
- Don't use for: non-Blood toolchains or host-only Java/TypeScript work unrelated to Blood packages.

## Prerequisites

- **Blood CLI:** Installed under `~/.blood/bin/blood` (managed by `blood update` and `blood toolchain`). Verify with `blood --version` and `blood toolchain list`.
- **C linker / Clang 16+:** Required by `blood build` and `blood test`. When system `clang` is missing or too old, point `BLOOD_CC` at a Clang 16+ wrapper (for example `BLOOD_CC="$HOME/.local/bin/clang-blood"`).
- **Live compiler reference:** Blood evolves rapidly; treat `blood guide <topic>` from the active binary as the source of truth over memorized syntax (`blood guide list` shows all 15 topics: `overview`, `std`, `language`, `ownership`, `effects`, `bytes`, `packages`, `concurrency`, `testing`, `ui`, `perf`, `ffi`, `style`, `naming`, `traps`).

## Where to Find More Information

- **Blood language & stdlib (live binary first):** `blood guide <topic>`, `blood show <sym> --sig`, `blood map --sig`, and upstream `https://github.com/anomalyco/blood` (`docs/`, `skills/blood/`, `std/`, `pkg/`).
- **Marrow CLI & SDK (live binary first):** `marrow skill`, `marrow docs --symbol <sym>`, `marrow doctor`, local SDK at `~/.local/share/marrow/sdk/`, and LLM-friendly Markdown docs index at `https://marrowmc.com/docs/llms.txt` (`https://marrowmc.com/docs/llms-full.txt`).
- **Reference Marrow toolkit & example mods:**
  - `<blood-marrow-repo>` — working `Library` / `Kit` / `Mod` / `Pack` examples, scaffold/build/pack/smoke scripts (`tools/`), CI templates, and `docs/sharing-and-kits.md`.
  - `<mod-repo>` — published `MarrowMC/registry` mod example (off-thread `on_job`, `Assets.read_asset_range`, `Gpu.world_text_draw_outlined`, release CI).
  - `<example-mod-repo>` — example using `PortBus`, `service_bus` IPC, `MTLV`+`MSAV1` zero-NBT saves, and headless `mc-driver` scenarios.
- **Detailed skill references:**
  - [Lifecycle, Marrow Pinning, and Upstream Tracking](references/lifecycle-and-marrow.md)
  - [Marrow Ecosystem, Core-Mod Contracts, and Packaging](references/marrow-ecosystem-and-packaging.md)

## Quick Reference

```sh
# Live language & stdlib reference (matches active compiler)
blood guide overview
blood guide list
blood guide <topic>            # std | language | ownership | effects | packages | ffi | traps

# Everyday dev loop
blood check                    # typecheck & ownership
blood test                     # run tests (-k SUB, --list, --show-output)
blood test --db "$TMP_DB"      # isolated DB for concurrent/parallel runs
blood lint                     # soundness, style & dead-code lints
blood build <entry> -o <out>   # compile binary or --cdylib

# Toolchain & dependency lifecycle
blood update --check           # check stable.json (0=current, 1=available, 2=error)
blood update                   # install latest Blood (SHA-256 verified)
blood toolchain list           # show installed versions (* = active)
blood toolchain default X.Y.Z  # set default ~/.blood/bin/blood target
blood toolchain use X.Y.Z      # write toolchain pin in workspace.blood or package.blood
blood pkg update && blood pkg lock
```

## Lifecycle Policy: Latest by Default, Pin Only by Exception

Blood is early (`0.0.x`) and improves daily. Apply two distinct rules instead of one blanket policy:

1. **General Blood projects track latest:** Keep `~/.blood/bin/blood` on the latest release via `blood update` and `blood toolchain default <latest>`. Omit `toolchain:` from `workspace.blood` / `package.blood` so projects automatically pick up improvements, and run `blood pkg update && blood pkg lock` after bumping so `.Blood` deps re-align to the new `vX.Y.Z` tag.
2. **Ecosystem-constrained projects pin narrowly (and re-test periodically):** When a host runtime requires a specific compiler (for example Marrow's `.bmod`/`.clot` ABI and SDK), record `toolchain: "X.Y.Z"` in that repo's `workspace.blood` or `package.blood` via `blood toolchain use X.Y.Z`. Blood auto-switches per directory without downgrading your global default. Whenever the host releases a new version, probe compatibility against latest Blood using `BLOOD_TOOLCHAIN=local blood check && BLOOD_TOOLCHAIN=local blood test` and drop or advance the pin as soon as upstream catches up.

See [Lifecycle, Marrow Pinning, and Upstream Tracking](references/lifecycle-and-marrow.md) for upgrade runbooks and upstream tracking, and [Marrow Ecosystem, Core-Mod Contracts, and Packaging](references/marrow-ecosystem-and-packaging.md) for Marrow's 4 package kinds (`Mod`/`Library`/`Kit`/`Pack`), JEI/EMI/EBI/Echo/ModMenu reuse rules, links to canonical Marrow docs, and 3-tier headless verification (`marrow test`, `marrow fuzz`, `marrow mc-driver`, `marrow pack`).

## Procedure

1. **Bind the intended compiler and verify `BLOOD_CC`.** Run `blood --version` and `blood toolchain list` inside the project root so any workspace pin takes effect. Confirm Clang 16+ is reachable (`clang --version` or `$BLOOD_CC --version`). *Done when:* the active compiler version matches either latest (unpinned repo) or the repo's declared pin.
2. **Consult the active compiler's `blood guide` before guessing.** Run `blood guide overview` or `blood guide <topic>` (and `blood show <sym> --sig` / `blood map --sig`) whenever an API, stdlib method, or syntax rule is uncertain. *Done when:* signatures and language rules are verified against the live toolchain, not stale assumptions.
3. **Keep pure Blood separate from host adapters.** Put domain logic, parsers, math, and state machines in pure-Blood modules with zero host-SDK imports; isolate Marrow or FFI bindings in a thin adapter layer. *Done when:* core tests pass with plain `blood test` without booting a host runtime.
4. **Write idiomatic Blood obeying the 5 core laws.**
   - Params borrow by default; mark mutations and transfers explicitly at call sites (`f(mut x)`, `f(move x)`). `let` is mutable by default (never write `let mut`).
   - Use `.len()` (method, not field), `.` paths (not `::`), `//` comments (no `/* */`), explicit `pub`/`priv`, and `.to_u64()`/`.to_i64()` conversions (no `as`).
   - Declare effects and failures explicitly (`needs { S } fails { E }`); wire `provide { std.sys.Host } { ... }` at roots.
   - Prefer zero-clone views (`get_view`, `v[i]`, `view str`, `append_move`) over cloning helpers (`Vec.get`, `Map.get`, `append_cloned`).
   *Done when:* `blood check` and `blood lint` report zero errors.
5. **Stop, file, and park when blocked on an upstream primitive.** Do not build fragile workarounds or redistribute third-party assets to paper over a missing compiler or Marrow SDK capability. Audit upstream `main` and open issues first, file one clean minimal upstream issue, record it in the repo's upstream wait list, and pause only the blocked slice until upstream ships it. *Done when:* the blocker is tracked against an exact upstream issue URL and no brittle shim is committed.
6. **Upgrade intentionally and verify end-to-end.** When updating Blood (`blood update`) or bumping a pinned downstream repo: update the pin (or remove it), run `blood pkg update && blood pkg lock` if `.Blood` deps exist, run `blood check && blood test && blood lint`, and run the host's verification gate (for example `marrow check && marrow test` + headless E2E for Marrow mods). *Done when:* all core and host checks pass cleanly on the target version.

## Pitfalls

- **Concurrent DB lock contention:** Parallel `blood` invocations sharing the default project DB can contend or fail; pass a unique `--db <temp-dir>` on concurrent `blood check`/`test`/`build` runs.
- **Stale `.Blood` dependency locks after upgrading Blood:** First-party `.Blood` packages resolve to the compiler's `vX.Y.Z` tag. Upgrading Blood without running `blood pkg update` causes lock or std mismatches.
- **Hidden clones in hot paths:** `Vec.get(i)`, `Map.get(k)`, `std.json.Value.get`, and `append_cloned` clone values. Use `get_view` / `at_view` / `v[i]` / `append_move` and guard critical loops with `@budget(max_heap_allocs: 0)` in tests.
- **Wrapping integer casts vs trapping arithmetic:** `+`, `-`, `*`, and shifts trap on overflow unless `@overflow(wrap)` is set, while `.to_u64()`/`.to_u8()` wrap silently on out-of-range values—clamp before narrowing.
- **Assuming Marrow `latest` matches your installed SDK:** Marrow ships fast patch releases (`0.3.x`); always compare your local `marrow --version` and SDK against `MarrowMC/marrow` `main` and open issues before building workarounds or filing upstream issues.
- **Older x86-64 CPUs (`SIGILL` on `blsi`/AVX2):** Blood defaults to `x86-64-v3` on x86-64. When targeting pre-Haswell CPUs (for example Ivy Bridge Xeons without AVX2/BMI), set `BLOOD_CPU=x86-64-v2` (and pass `-march=x86-64-v2` through `BLOOD_CC` for any C sources).
- **Marrow packaging & sandbox traps:** `marrow.blood` `id` must use hyphens (`[a-z][a-z0-9-]{1,62}`) for `marrow pack` while `package.blood` `name`/namespaces use underscores; `provides` tokens forbid colons `:`; `--sandbox` rejects nested `package.blood`, `.json` outside `assets/`/`data/` (use `.json.txt` for E2E scenarios), and git-worktree `.git` pointer files; inside a Blood `Workspace`, `package.blood` `unloaded` entries are workspace-root-relative; close linear `marrow.sim_new()` handles with `marrow.sim_close(move s)`. Reuse `kits/vanilla` + `layout` + `Ui.slot_ex` + `marrow:ghost_set` + `include_c_tags: true` instead of hand-rolling UI or bypassing JEI/EMI/EBI.

## Verification

Done means: active compiler version verified (`blood --version`), `BLOOD_CC` resolved when building native binaries, `blood check` + `blood test` + `blood lint` pass (using unique `--db` for parallel runs), `package.lock` matches the active toolchain after any upgrade, and any pinned or blocked downstream host requirement is explicitly documented with its upstream issue/version.
