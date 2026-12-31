# Roguelike Universalis (EU5) — Compatibility Case Study

Session: Aug 2026, workspace `<workspace>/steam-workshop-3599735023/`
(26-mod Steam Workshop zip, `3599735023.zip`; host mod = `3769273432`
Roguelike Universalis v2.0.0, id `zurc.roguelike_universalis`, game EU5 1.3.x).

## RL architecture (why compat breaks)

Roguelike Universalis is a roguelite layer over EU5 advances: researching an
advance no longer gives its normal modifiers — instead the player picks 1 of 3
random upgrade offers (`rl_events.1`). Files split into:

**Hand-written core (never regenerated):**
- `in_game/common/on_action/rl_on_action.txt` — `rl_monthly_action` pulse:
  compares `modifier:rl_roll_mtd` against `var:num_advances`; when it grows
  (a research happened) fires `rl_do_roll`. Also battle/new-age roll sources.
- `in_game/common/scripted_effects/rl_manual_effects.txt` — `rl_do_roll`,
  `rl_pick_three`, `rl_ensure_vars` (baseline sync), curses, synergy.
- `in_game/common/scripted_triggers/rl_manual_triggers.txt` — `rl_enabled_*`.
- `in_game/events/rl_manual_events.txt` — `rl_status.*` (status window,
  hidden redraw helper `rl_status.2`).
- `main_menu/common/modifier_type_definitions/rl_mtd.txt` — defines the
  `rl_roll_mtd` country modifier (decimals=0).
- `main_menu/common/static_modifiers/rl_*_modifiers.txt` (artifact/curse/set).

**Generated (produced by `scripts/advance_parser.py` from vanilla advances):**
- `in_game/common/advances/rl_advances.txt` — every advance stripped of
  modifiers/unlocks/ai_weight, with `rl_roll_mtd = 1` injected; plus
  `dummy_parent_advance` and `dummy_<advance>` blocks that carry the stripped
  unlock_* lines (granted on pick via `research_advance`).
- `in_game/common/scripted_effects/rl_scripted_effects.txt` — `rl_rand_se`,
  a giant `random_list`: `1 = { trigger = { NOT = { has_variable = var_X } }
  set_variable = { name = rl_event_$v$ value = <i> } }` — one entry per
  advance, index i.
- `in_game/events/rl_events.txt` — `rl_events.1` with an option pair (pick +
  banish) per index i, gated on `var:rl_event_N = i`; grants
  `modifier_<advance>` (static), sets `var_<advance>`, applies curse/synergy.
- `main_menu/common/static_modifiers/rl_modifiers.txt` — `modifier_<advance>`
  static blocks (the stripped modifiers, grantable at scale).
- `main_menu/localization/english/rl_generated_loc_l_english.yml`.

**Key invariant:** `rl_rand_se` indices and `rl_events.1` option indices are
ONE shared number space (shipped base = 2566). Any compat that adds pickable
content must keep base indices byte-identical and append at 2566+.

## Why "rewrite RL to INJECT" does not work

- INJECT is **additive-only** — it cannot REMOVE modifiers from an advance.
  RL's core design (strip → static modifier → scaled grant) requires removal,
  hence `replace_paths = ["common/advances"]`.
- INJECT **does not work on scripted effects or events** — `rl_rand_se` and
  `rl_events.1` cannot be extended by another file; they can only be replaced
  wholesale (name-keyed). This is the hard constraint that forces either
  additive markers (rolls fire, mod advance not pickable) or full
  regeneration (mod advance pickable).

## Additive patch generation runbook (what was built)

Per covered mod (10 mods with advances; 15 others don't touch
`common/advances` and need nothing), generate a workshop-style patch:

```
<slug>/
  .metadata/metadata.json          # BOM; deps = RL id + covered mod's internal id
  in_game/common/advances/zz_rl_compat_<slug>.txt
```

The advance file contains, for every advance the mod defines (parser-derived,
traditions included):

```
TRY_INJECT:<advance> = {
    rl_roll_mtd = 1
}
```

And for INJECT-style unlock grafts (`INJECT:university_advance = {...}` in
the source mod — e.g. The Idea Variation 2), additionally:

```
TRY_INJECT:dummy_<advance> = {
    unlock_building = <line copied verbatim>
    ...
}
```

So unlocks grafted onto existing advances still apply when the RL pick grants
the dummy. Dedupe unlock lines per target (first wins).

Merged patch = structural union of all mods' names + injects, deduped
(`town_rights_enable` is defined by three Just-* mods → one block).

### Validation (ran clean, all 11 patches)

1. Brace balance per file (`{` count == `}` count).
2. Every `TRY_INJECT:<name>` target ∈ (defined ∪ inject targets) of the
   source mod — parse the mod's own advances dir and diff.
3. No duplicate TRY_INJECT blocks per file.
4. Merged real-target set == union of individual real-target sets; dummies
   deduped too.
5. metadata.json: `id` unique, `relationships` list RL + covered mods with
   INTERNAL ids (`moveably.cheese`, not the workshop folder number).

Counts (session): individual patches 1–5,753 advances each; merged = 5,866
real targets + 25 dummy routes. Zip: `RL_additive_compat_patches.zip`.

## Reusable generator

`tools/additive_compat.py` in the session workspace. Structure worth copying:
- `load_base_names()` — parse the SHIPPED `rl_advances.txt` (ground truth),
  not `scripts/combined.txt` (older corpus: 2381 vs 2566 roll indices).
- `define_names_and_injects(adv_dir)` — author's parser for plain defs +
  brace-balanced regex scan for `INJECT:` blocks (the parser mis-reads them
  as plain advances named after the target).
- `render_content(names, injects)` — sorted TRY_INJECT blocks, dummies after.
- `metadata_for(...)` — deps with internal ids.
