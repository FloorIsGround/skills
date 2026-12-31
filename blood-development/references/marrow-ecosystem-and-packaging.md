# Marrow Ecosystem, Core-Mod Contracts, and Packaging Reference

Quick-reference guide for building idiomatic, cross-mod-friendly Marrow mods in Blood without reinventing or bypassing Marrow core primitives.

## 1. Authoritative Resources & Local Paths

- **MarrowMC Ecosystem Map & Ownership Rules:** https://github.com/MarrowMC/.github/blob/main/profile/README.md
- **Official Marrow Docs (LLM-friendly Markdown index):**
  - Full index: https://marrowmc.com/docs/llms.txt (all pages in one file: https://marrowmc.com/docs/llms-full.txt)
  - Key topic pages: `quickstart.md`, `first-mod.md`, `first-ui.md`, `first-machine.md`, `first-save-data.md`, `first-multiplayer-sync.md`, `coming-from.md`, `multi-tier-packages.md`, `resources-and-units.md`, `fuzzing.md`, `agents.md`, `sharing-and-kits.md`, `architecture.md`
  - Bundling, Kits, Libraries, Mods & Packs: https://marrowmc.com/docs/sharing-and-kits/ (local distillation: `<blood-marrow-repo>/docs/sharing-and-kits.md`)
- **Live CLI Docs & Diagnostics:** `marrow skill` (self-contained SDK v3 reference), `marrow docs --symbol <sym>` (extract `///` API docs), `marrow doctor`
- **Core Loader, SDK v3 & CLI:** https://github.com/MarrowMC/marrow (contributing: `CONTRIBUTING.md`; local installed SDK: `~/.local/share/marrow/sdk/`, runtime lib: `~/.local/share/marrow/lib/libmarrow.so`)
- **Public Registry & CI Rules:** https://github.com/MarrowMC/registry (feed: `https://marrowmc.com/registry/v1/index.json`, submit UI: https://marrowmc.com/submit/)
- **Core Mods & Libraries:**
  - **EMI** (live recipe viewer + `emi.api.v1` IPC): https://github.com/MarrowMC/emi
  - **JEI** (live recipe viewer; shares core contracts with future **EBI**): https://github.com/MarrowMC/jei
  - **Echo** (pure-Blood catalog, lessons & JSON block cards): https://github.com/MarrowMC/echo
  - **Vessel** (performance suite): https://github.com/MarrowMC/vessel
  - **Bloodstream** (shader UI/config): https://github.com/MarrowMC/bloodstream
  - **Ligament** (P2P multiplayer & signed shared-pack sync): https://github.com/MarrowMC/ligament
  - **Reference Storage/Tech Ports:** https://github.com/MarrowMC/functionalstorage, https://github.com/MarrowMC/refinedstorage, https://github.com/MarrowMC/theoneprobe, https://github.com/MarrowMC/mekanism
- **Reference Marrow Toolkit & Example Projects:**
  - **Shared Toolkit & 4-Kind Reference Workspace:** `<blood-marrow-repo>` (`mods/{marrow_wire_lib,marrow_hud_kit,starter_mod,starter_pack}`, `tools/{build-mod,pack-mod,smoke-mod,new-package}.sh`, `.github/workflows/templates/`, `templates/`, `docs/{sharing-and-kits,existing-projects,mod-authoring-checklist}.md`)
  - **Published Mod Example (`MarrowMC/registry`):** `<mod-repo>` (`docs/marrow.md`, off-thread `on_job` GGUF inference, `Assets.read_asset_range`, `Gpu.world_text_draw_outlined`, `state_claim_server`/`client`, full CI/release)
  - **Logistics / IPC Mod Example:** `<example-mod-repo>` (`DESIGN.md`, pure-Blood `src/core/` + thin `src/marrow/`, open-domain `PortBus`, `service_bus` IPC, `MTLV`+`MSAV1` zero-NBT saves, multi-scenario headless `mc-driver` E2E)

## 2. Package Kinds, Naming, and `marrow pack` Rules

Marrow supports 4 `marrow.blood` manifest kinds: `Mod` (own runtime slot), `Library` (no slot, reusable pure Blood), `Kit` (no slot, composable UI/gameplay kit), and `Pack` (no slot, root modpack; cannot nest).

- **Hyphen vs. Underscore ID Rule (`marrow pack`):**
  - `marrow.blood` `id` **must** match `[a-z][a-z0-9-]{1,62}` (hyphens only, no underscores, e.g. `id: "marrow-freight"`).
  - `package.blood` `name`, Blood `namespace`, and Minecraft `namespaces: [...]` use underscores (e.g. `name: "marrow_freight"`).
- **Service `provides` Token Rule (`marrow fuse`):**
  - `provides` tokens allow `[A-Za-z0-9_.-]` and `/` — **no colons `:`** (use `"my_mod.logistics"`, not `"my_mod:logistics"`). Add `has_services: true` and list public constants in `exports: [...]`.
- **Registry CI & License:**
  - Always include a root `LICENSE` file matching an exact SPDX ID in `marrow.blood` (`marrow pack` bundles root `LICENSE*` automatically).
  - A standalone `Mod` with an isolated pure-Blood `src/core/` and zero external required `deps` gets automatic trusted CI `.clot` builds in `MarrowMC/registry`.
- **Sandbox Policy & Multi-Package Gotchas (`marrow check` / `marrow fuse --sandbox`):**
  - No nested `package.blood` or `marrow.blood` inside a mod directory.
  - No `.json` files outside `assets/` and `data/` (name E2E scenario JSONs `*.json.txt` under `tests/e2e/scenarios/` and pass `--scenario`).
  - Inside a `git worktree`, `.git` is a regular file rather than a directory and triggers `forbidden_file` in `--sandbox`; stage a clean temp copy excluding `.git` to test `--sandbox` inside a worktree.
  - In Marrow `v0.3.9`, `marrow check <dir>` hardcodes built-in `Kit` names (`kit_studio`, `kit_vanilla`) and only resolves SDK deps for standalone dirs. Validate third-party `Kit`s and cross-sibling `package.blood` deps via a staged Blood+SDK workspace (`blood check` / `blood test`) + `marrow tree` + `marrow fuse --compile` (automated by `<blood-marrow-repo>/tools/build-mod.sh`).
  - Inside a Blood `Workspace`, `package.blood` `unloaded: [...]` paths must be workspace-root-relative (e.g. `unloaded: ["mods/my_mod/marrow.blood"]`), whereas standalone packages use `unloaded: ["marrow.blood"]`.
  - `marrow.sim_new()` returns a linear `Shared<Mutex<SimState>>`; always close it with `marrow.sim_close(move s)` before scope exit in `SimHost` tests.

## 3. Core-Mod & SDK Reuse Checklist (Don't Bruteforce!)

Before writing custom UI, storage, config, or cross-mod plumbing, check whether Marrow core already provides it:

| Need | Use Marrow's Built-In / Core-Mod Contract | Avoid |
| --- | --- | --- |
| **Container / Terminal UI** | `kits/vanilla` (`sdk_widgets.blood`) + `kits/studio` + `packages/engine/layout` | Hand-rolling beveled panels/buttons on raw `Ui.surface` |
| **JEI / EMI / EBI Compatibility** | `Ui.slot_ex` (publishes `MenuScreenInfo` + `Ui.hovered_ingredient()`), `SLOT_FLAG_GHOST` + `marrow:ghost_set` for drag-and-drop filters, soft `Core.service_exists("emi.api.v1")` for info cards & exclusion rects | `Ui.item` alone (hides EMI/JEI sidebars and breaks `R`/`U` hover lookups) |
| **Crafting Recipes** | `include_c_tags: true` in `marrow.blood` + `data/<ns>/recipe/*.json` using `#c:*` tags (compiles to `MRC2`) | Hardcoding vanilla-only ingredient lists or skipping recipes |
| **Cross-Mod Resource I/O** | Open `u64` `PortBus` domains (`.PortIo`, `PORT_FLAG_DYNAMIC`) — works across `Item (0)`, `Fluid (1)`, `Energy (2)`, `Chemical (3)`, and arbitrary `xxh64("mod:domain")` `u64` domains | Closed resource enums or hardcoded mod-specific pipes/fluids |
| **Dynamic Discovery** | `Data.registry_ids`, `Data.entry_tags`, `Data.tag_name`, `Core.mod_name_for_namespace`, `Data.list_data_resources` / `read_data_resource` + `Data.data_revision()` + `.ConfigReload` | Hardcoded item/fluid/mod/tag tables |
| **Cross-Mod IPC & Inspection** | `Core.service_call` (`on_service_call`, versioned header + `service_caller_has_cap` checks); expose read-only position inspection for Echo / The One Probe | Fragile cross-mod state coupling |
| **Echo Guide Integration** | Ship pure JSON block cards under `assets/<ns>/echo/*.json` (`block`, `page: { title, text, keywords }`, `detail`) | Hard-depending on preview `echo` before `service_bus` binding lands |
| **ModMenu Config Screen** | `has_config_screen: true` + `.ScreenLifecycle` (`SCREEN_EVENT_OPEN_CONFIG`) + `marrow.Save` | Custom chat-only config commands |
| **Zero-NBT Storage & Drops** | `marrow.Save` (`save.encode_blob` `MSAV1` + `MTLV`), compact `MCP1` `VaultToken` drops + `ITEM_NO_CONTAINER_WHEN_META` + `PUSH_IMMOVEABLE` + `.ItemTooltip`, cold `MCP1` arenas via `WorldRead.component_export` | Dumping inventories into chunk NBT or spilling thousands of item entities |
| **Grid Search** | `storage.parse_query` (`@mod`, `#tag`, `$tooltip`, `-negate`, `|`) + `text.TrigramIndex` + `storage.sort_and_filter_page` | Unpaginated full-inventory network syncs |

## 4. Three-Tier Headless Verification Workflow

```sh
export PATH="$HOME/.blood/bin:$HOME/.local/bin:$PATH"
export BLOOD_CC="$HOME/.local/bin/clang-blood"
export MARROW_LIB="$HOME/.local/share/marrow/lib/libmarrow.so"

# Tier 1: Sandbox, DAG, unit & SimHost matrix
marrow check . --sandbox
marrow test .
marrow pack . -o /tmp/pack_check --json

# Tier 2: Compiled .clot + native black-box conservation fuzzing
marrow fuse . -o /tmp/mod.clot --compile --sandbox
marrow inspect /tmp/mod.clot
marrow fuzz --clot /tmp/mod.clot --runs 40 --steps 40 --fault-rate 0.1

# Tier 3: Offline scenario validation + headless live Minecraft 26.4.1 (JDK 25)
# On NVIDIA Linux hosts, SDL's offscreen video driver crashes inside NVIDIA EGL; pass
# SDL_VIDEO_DRIVER=offscreen ALSOFT_DRIVERS=null VK_DRIVER_FILES=/usr/share/vulkan/icd.d/{radeon,intel,lvp}_icd.json
# (or run `<blood-marrow-repo>/tools/smoke-mod.sh <clot> <scenario>`).
marrow e2e --scenario tests/e2e/scenarios/01.json.txt --validate --strict-input
marrow mc-driver --mc 26.4.1 \
  --java "$HOME/.jdks/jdk-25.0.5.1+2/bin/java" \
  --prism "$HOME/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher" \
  --clot /tmp/mod.clot --dll "$MARROW_LIB" \
  --agent-jar "$HOME/.local/share/marrow/lib/marrow-agent-core.jar" \
  --scenario tests/e2e/scenarios/01.json.txt \
  --headless --strict-input --strict-logs --out-dir /tmp/e2e_out
```
