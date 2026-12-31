---
name: paradox-mod-compatibility
description: Use when patching Paradox EU5/Vic3 mods for compatibility.
version: 1.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [paradox, eu5, victoria3, modding, compatibility, inject, advances, steam-workshop]

---

# Paradox Mod Compatibility

## Overview

Building compatibility patches so several Paradox-game mods work together, or
so one mod's mechanic (e.g. a roguelite layer) carries over to the other mods'
content without breaking them. Written from a real EU5 (Europa Universalis V,
1.3.x) session; the injection system is shared with Victoria 3 and other
Clausewitz-engine games.

## When to Use

- A user hands you a zip of Steam Workshop mod archives and wants them
  compatible with each other or with one specific mod (often the one that
  ships the generator scripts).
- You need to graft one mod's per-item behavior onto another mod's content
  (advances, buildings, static modifiers) without altering that content.
- You need to understand or extend a mod author's own `scripts/` generators.
- You need to install mods on Linux (Proton-based) EU5/Vic3 setups.

## EU5 Mod Archive Structure (Steam Workshop)

A workshop mod folder contains:

- `in_game/` — runtime data: `common/advances`, `common/scripted_effects`,
  `common/scripted_triggers`, `common/on_action`, `events/`, plus
  `common/building_types`, `common/goods_demand`, `common/town_rights`, etc.
- `main_menu/` — menu-side data: `common/static_modifiers`,
  `common/modifier_type_definitions`, `localization/<lang>/*.yml`.
- `.metadata/metadata.json` — **UTF-8 BOM**; parse with
  `encoding="utf-8-sig"`. Fields: `name`, `id` (internal mod id, e.g.
  `moveably.cheese`), `version`, `supported_game_version`, `tags`,
  `relationships` (dependencies), `game_custom_data.replace_paths`.
- `scripts/` — the author's own generators (often `advance_parser.py`,
  `script.py`, CSVs). Reuse these functions by importing the module rather
  than reimplementing.

`replace_paths` (e.g. `["common/advances"]`) means the mod REPLACES that
folder wholesale — the reason mods adding the same content type conflict.

## Linux/Proton Mod Folder Location

On Linux, EU5 runs through Proton. The local mod directory is inside the
Proton prefix, not a native Linux path:

```
~/.steam/debian-installation/steamapps/compatdata/<game_id>/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/Europa Universalis V/mod/
```

Game IDs (from Steam):
- EU5: `3450310`
- Vic3: `1347030`

Create the `mod/` folder if it doesn't exist. Extract mod folders directly
into it. Each mod should have its own subfolder with `in_game/` and/or
`main_menu/` inside.

**Extracting specific mods from multi-mod Workshop zips:**
Steam Workshop downloads often bundle multiple mods in one zip (by
subscription ID). List contents with `unzip -l`, find the target folder,
then extract selectively:

```bash
unzip -o workshop.zip "patches/additive/merged/*" -d /tmp/extract
cp -r /tmp/extract/patches/additive/merged "$MOD_DIR/mod/"
```

Check `.metadata/metadata.json` (with `utf-8-sig` encoding) to identify
mod names and dependencies before installing.

## The Injection System (official semantics)

From https://eu5.paradoxwikis.com/Mod_compatibility — verify against the wiki
before assuming behavior:

| Keyword | Behavior |
|---|---|
| `INJECT:name = { ... }` | Appends injected script to end of existing entry. **Errors if entry missing.** |
| `REPLACE:name = { ... }` | Replaces existing entry. Errors if missing. |
| `TRY_INJECT:` / `TRY_REPLACE:` | Same but **no error** if target missing — safe to leave enabled. |
| `INJECT_OR_CREATE:` / `REPLACE_OR_CREATE:` | Same but creates if missing. |

Hard rules:
- **INJECT works only on top-level blocks** in a file, not nested sub-blocks.
- **INJECT does NOT work on scripted effects / scripted triggers** — it
  silently behaves like REPLACE (overwrites). Cannot append `random_list`
  entries or event options this way.
- Most trigger/effect blocks already defined on the target cannot be
  re-injected.
- Files load in **ASCII order**; subfolders load after parent files.
  Name your inject file `zz_...txt` so it loads LAST (required for INJECT to
  resolve against earlier files).
- Same-path files across mods: playlist order decides; lower in playlist wins.

## Two Compat Strategies

### 1. Additive (preferred, non-destructive)

Keep the other mod's content 100% intact; inject a marker so the host mod's
mechanic triggers on it. Example (RL research-counter):

```
TRY_INJECT:<advance> = {
    rl_roll_mtd = 1
}
```

- Only adds a field; never strips modifiers/unlocks/effects.
- `TRY_` guard = patch never errors if the mod is absent or renamed.
- For mods that `INJECT:` unlocks onto EXISTING advances, also route the
  unlocks into the host's `dummy_<advance>` block so they still apply when
  the host mechanic grants the dummy.
- Caveat: injected content triggers the host mechanic but is NOT itself
  offered as an option in the host's pick pool (needs full conversion).
- Default preference: **prefer purely additive compat over
  stripping** other mods' content. Offer additive first; full conversion only
  on explicit request.

### 2. Full conversion (destructive, regenerates)

Re-run the host mod's generator over (vanilla + mod) advances to produce
replacement generated files. Only viable when the generator is present
(`scripts/advance_parser.py`), and it changes how the mod's content behaves
(modifiers stripped into static modifiers, research converted to picks).
Indices inside `rl_rand_se` ↔ `rl_events.1` options form ONE shared number
space — appending mod advances requires offset indices, and the two files
must be shipped as full replacements (they are name-keyed, not mergeable).

## Pitfalls

- **`scripts/combined.txt` ≠ current vanilla.** A bundled `combined.txt` may
  be an older corpus (2381 vs 2566 shipped roll indices in the RL session).
  The SHIPPED generated files (`in_game/...`) are ground truth for what the
  mod currently covers — parse those for base names, not the scripts folder.
- **The author's parser mis-reads `INJECT:` blocks** as plain advances named
  after the target (its block regex sees `university_advance = {` after the
  colon). Scan INJECT blocks separately with a brace-balanced regex.
- **metadata.json dependency `id`** must be the covered mod's INTERNAL id
  (`moveably.cheese`), not its workshop folder number — launcher resolution.
  Some mods ship an empty `id`; infer from the author's convention.
- **A stale host mod misses new vanilla content.** Advances added by a game
  update don't exist in the host's generated base — an INJECT patch on them
  is a no-op until the author regenerates against the live game. Tell the
  user to re-run the author's parser on their Windows install
  (`parse_advances.py <game>/in_game/common/advances --loc-dir <game>/main_menu/localization/english`).
- **Encoding:** all generated files are UTF-8 with BOM; match it.
- **Multi-mod zips:** Workshop subscriptions can bundle multiple mods in one
  zip file named by subscription ID. Don't assume the zip filename matches
  the mod name. List contents first, check metadata, extract selectively.
- Validate output: brace balance, every `TRY_INJECT:` target resolves to a
  name defined/injected by the source mod, merged patch = deduped union
  (shared names like `town_rights_enable` appear once).

## Verification Checklist

- [ ] Zip moved/extracted under a workspace dir (`/bulk/`-style), not left on Desktop.
- [ ] Each mod's `.metadata/metadata.json` read with `utf-8-sig`.
- [ ] Host mod's generated files parsed as ground truth (advances, rand list count).
- [ ] Every INJECT/TRY_INJECT target verified to exist in the source mod.
- [ ] Braces balanced; `zz_` prefix on inject files; BOM on output.
- [ ] Merged patch deduped; metadata declares RL + covered mod deps.
- [ ] README explains load order (host → covered mods → compat patch).
- [ ] On Linux: mod installed to Proton prefix path, not a native Linux path.

## Reference Files

- `references/roguelike-universalis-eu5.md` — full case study: RL 2.0.0 architecture, generated-vs-handwritten files, additive patch generation runbook, validation script patterns.