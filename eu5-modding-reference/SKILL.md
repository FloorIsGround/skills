---
name: eu5-modding-reference
description: EU5 modding reference for gameplay and alt-history mods.
version: 0.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [EU5, Modding, Paradox, Clausewitz, AltHistory, Gameplay]
---

# EU5 Modding Reference

Knowledge base for creating Europa Universalis V mods. Covers the Clausewitz
scripting language, mod folder structure, and every major gameplay system:
events, missions, advances, buildings, laws, estates, religion, culture, pops,
war, diplomacy, diseases, disasters, and more. Focused on **gameplay mechanics
and alt-history content**, not historical accuracy. Written for a Linux/Proton
setup.

This skill does NOT duplicate the `paradox-mod-compatibility` skill, which
covers INJECT/REPLACE compatibility patching between mods. Load that skill
when you need multi-mod compat work.

## When to Use

- Creating a new EU5 mod or adding content to an existing one
- Needing the correct file path, syntax, or structure for any game system
- Writing events, missions, decisions, or scripted effects
- Understanding how scopes, triggers, and effects work together
- Modding the economy, government, religion, culture, or military
- Debugging mod errors or using console commands
- Setting up a mod on Linux/Proton

## Prerequisites

- EU5 installed via Steam (Proton on Linux)
- Game version 1.3.x (current)
- Text editor (VS Code recommended, use UTF-8 BOM for generated files)
- Debug mode enabled: add `-debug_mode` to Steam launch options

## Linux/Proton Mod Directory

```
~/.steam/debian-installation/steamapps/compatdata/3450310/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/Europa Universalis V/mod/
```

Game IDs: EU5 = `3450310`, Vic3 = `1347030`.

## Quick Reference: File Paths

| System | Path under `in_game/` | Top folder |
|---|---|---|
| Events | `events/` (subfolders ok) | in_game |
| Advances | `common/advances/` | in_game |
| Buildings | `common/building_types/` | in_game |
| Laws | `common/laws/` | in_game |
| Missions | `common/missions/` | in_game |
| Religion | `common/religions/` | in_game |
| Culture | `common/cultures/` | in_game |
| Culture groups | `common/culture_groups/` | in_game |
| Estates | `common/estates/` | in_game |
| Goods | `common/goods/` | in_game |
| Goods demand | `common/goods_demand/` | in_game |
| Pops | `common/pop_types/` | in_game |
| Traits | `common/traits/` | in_game |
| Units | `common/unit_types/` | in_game |
| Institutions | `common/institution/` | in_game |
| Diseases | `common/diseases/` | in_game |
| Disasters | `common/disasters/` | in_game |
| Situations | `common/situations/` | in_game |
| CB/Wargoals | `common/casus_belli/` | in_game |
| Static modifiers | `common/static_modifiers/` | main_menu |
| Modifier types | `common/modifier_type_definitions/` | main_menu |
| Defines | `common/defines/` | loading_screen |
| Setup (countries) | `setup/countries/` | in_game |
| Setup (start) | `setup/start/` | main_menu |
| Setup (templates) | `setup/templates/` | main_menu |
| Localization | `localization/<lang>/` | main_menu |
| Script values | `common/script_values/` | in_game |
| On actions | `common/on_action/` | in_game |
| Character interactions | `common/character_interactions/` | in_game |
| Actions (generic) | `common/actions/` | in_game |

## Core Modding Concepts

### File Loading Order
- Files load in **ASCII order** regardless of source (base game or mod)
- Subfolders load after parent files
- Playlist order: mod lower in playlist overrides mod higher up
- File overwrite = same filename + same path = last loaded wins

### Three Top Folders
1. `loading_screen` - loaded first (boot logos)
2. `main_menu` - loaded second (menu UI, static modifiers, localization)
3. `in_game` - loaded third (all gameplay data)

### Metadata
Every mod needs `.metadata/metadata.json` (UTF-8 BOM) with `name`, `id`,
`version`, `supported_game_version`, `tags`, `relationships`, and
`game_custom_data`. EU5 1.3.11 rejects metadata when `game_custom_data` is
absent; use an empty object (`"game_custom_data": {}`) when no custom data is
needed. `game_custom_data.replace_paths` is optional. Also needs
`.metadata/thumbnail.png` (<1MB, 512x512 recommended).

### Database Entry Modes (INJECT/REPLACE)
See `paradox-mod-compatibility` skill for full details. Quick summary:
- `INJECT:` / `REPLACE:` - errors if target missing
- `TRY_INJECT:` / `TRY_REPLACE:` - safe, no error if missing
- `INJECT_OR_CREATE:` / `REPLACE_OR_CREATE:` - creates if missing
- Only works on **top-level blocks**, not nested sub-blocks
- Does NOT work on scripted effects/triggers (overwrites instead)

## Reference Files

Load on demand with `skill_view(name="eu5-modding-reference", file_path="references/<file>")`:

| File | Load when... |
|---|---|
| `references/mod-structure-and-setup.md` | Setting up a new mod, folder structure, metadata, setup modding |
| `references/scripting-fundamentals.md` | Writing any script: scopes, triggers, effects, scope links, variables |
| `references/events-and-missions.md` | Creating events, missions, DHEs, or scripted content |
| `references/economy-and-buildings.md` | Modding buildings, goods, markets, or economic mechanics |
| `references/government-and-laws.md` | Laws, estates, governments, country definitions |
| `references/diplomacy-and-war.md` | Casus belli, wargoals, peace treaties, actions, diplomacy |
| `references/culture-and-society.md` | Culture, religion, pops, characters, traits |
| `references/technology-and-institutions.md` | Advances (tech tree), institutions, scripted values |
| `references/crisis-systems.md` | Disasters, situations, diseases, events for crises |
| `references/modifiers-and-defines.md` | Modifier types, static modifiers, auto modifiers, defines |
| `references/debugging-and-console.md` | Console commands, debug mode, error troubleshooting |
| `references/workshop-compat-tooling.md` | RL compat tools, workshop repo structure, additive/full conversion patterns |
| `references/workshop-mod-patterns.md` | Reusable patterns from 29 Workshop mods (CMF, situations, automation, etc.) |

## Pitfalls

- **UTF-8 BOM**: metadata.json and generated files MUST use UTF-8 BOM
  (`encoding="utf-8-sig"`). Files in `setup/start/` use UTF-8 WITHOUT BOM.
- **Spelled folders**: Misspelled folder names silently fail with no error.
  Double-check every path.
- **Namespace required**: Every event file needs `namespace = <name>` at top.
  Event IDs format: `namespace.integer` (integer > 0, < 10000).
- **INJECT scope limit**: INJECT only works on top-level blocks. You cannot
  INJECT into a sub-block of a building, law, or event.
- **File overwrite risk**: Direct file overwrites (same name+path) are
  discouraged. Use INJECT/REPLACE for compatibility.
- **replace_paths**: Using `game_custom_data.replace_paths` REPLACES that
  entire folder, breaking compatibility with other mods touching same content.
- **Setup encoding**: Country definitions and templates = UTF-8 BOM. Start
  setup files = UTF-8 without BOM.
