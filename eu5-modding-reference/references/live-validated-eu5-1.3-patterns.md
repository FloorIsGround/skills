# Live-Validated EU5 1.3 Patterns

These patterns were verified against Europa Universalis V 1.3.11 (Pavia) using
the game's own startup parser and active plus rotated `error*.log` files on a
Linux/Proton installation. Prefer these over generic Clausewitz assumptions.

## Verification workflow on a Linux desktop

1. Make source and installed-mod copies byte-identical and preserve UTF-8 BOM.
2. Run `scripts/eu5_mod_validator.py` for structure and reference preflight.
3. Launch or restart EU5 manually.
4. Inspect `error.log` **and** rotated `error.1.log` through `error.5.log`; early
   parser errors often rotate out of the active file during a heavily modded
   startup.
5. Filter by the mod's namespace, IDs, and filenames. An empty active log alone
   is not proof of a clean load.
6. Do not automate or capture the EU5 window during verification unless the user
   explicitly requests it. Use process state and log timestamps for readiness.

The Python validator is intentionally basic. Engine logs are the semantic
authority for scopes, effects, database references, and orphan detection.

## Metadata registration

EU5 1.3.11 requires `game_custom_data` even when empty:

```json
"relationships": [],
"game_custom_data": {}
```

Without it, `error.log` reports:

```text
Mod metadata read error. Error: Expected member (game_custom_data)
```

and the mod is omitted from the in-game list. Metadata and script/localization
files should use UTF-8 BOM unless a specific setup file requires otherwise.

## Event firing and hidden-event metadata

Use EU5's real event effects:

```txt
trigger_event_non_silently = my_namespace.1
trigger_event_non_silently = { id = my_namespace.1 days = 30 }
trigger_event_silently = { id = my_namespace.2 days = 30 }
```

Do **not** use `country_event = { id = ... }`; EU5 reports `Unknown effect
country_event`, then marks downstream events orphaned.

Hidden events still need complete metadata:

```txt
type = country_event
title = empty_text
desc = empty_text
outcome = neutral
hidden = yes
```

Missing title/desc remains a parser error even when hidden.

For conditional titles/descriptions, use the vanilla pattern:

```txt
title = {
  first_valid = {
    triggered_desc = { trigger = { tag = CHK } desc = my_event.title.chk }
    triggered_desc = { trigger = { always = yes } desc = my_event.title }
  }
}
```

## Additive on-action registration

On-action blocks and their lists merge across files/mods. Register narrow
sub-pulses instead of appending visible events directly to broad global lists:

```txt
monthly_country_pulse = {
  on_actions = { my_monthly_pulse }
}

my_monthly_pulse = {
  trigger = { ...cheap outer checks... }
  random_events = {
    100 = my_namespace.40
    chance_to_happen = 8
  }
}
```

A timed cooldown can use an expiring variable:

```txt
set_variable = { name = my_cooldown value = yes months = 2 }
```

For institution follow-ups, the hardcoded hook has `root = country` and
`scope:target = institution`:

```txt
on_institution_embraced = {
  on_actions = { my_institution_pulse }
}

my_institution_pulse = {
  trigger = { scope:target = institution:my_institution }
  events = { my_namespace.2 }
}
```

## Institution birth modifier and localization

A custom institution expects a location-scoped static modifier named exactly:

```txt
<institution_key>_birth = {
  game_data = { category = location }
  local_tribal_promotion = 5.0
}
```

Its player-facing name uses:

```yml
STATIC_MODIFIER_NAME_<institution_key>_birth: "Birthplace of $<institution_key>$"
```

A plain `<institution_key>_birth:` localization key is not the correct static
modifier localization shape.

`promote_chance` is a value calculation and supports owner-aware conditions:

```txt
if = {
  limit = { owner = { is_ai = no } }
  add = 0.35
}
```

Use `owner = { culture = { is_culture_native_american = yes } }` in
`can_spawn` when only native-owned American locations should qualify.

## Institution progress testing

The working console command requires an internal location key:

```text
add_institution_progress american_trade_network cahokia 100
```

It changes one location's progress. Repeat for enough owned locations, then
embrace through the Institutions UI. There is no verified direct
`embrace_institution` command in this workflow.

## EU5-specific field and scope corrections

Common EU4-style leftovers that EU5 rejects:

- Unit `army_initiative` -> unit field `initiative`
- Unit terrain `plains`/`farmlands` -> `flatland` where appropriate
- Country unit culture check -> `culture = culture:cahokia_culture`
- Building `location_potential` country trigger -> scope through
  `owner ?= { ... }`
- Fort strength -> `raw_modifier = { fort_level = 1 }`
- `global_trade_power` -> usually `global_merchant_power`
- `trade_efficiency` -> choose a real semantic equivalent such as
  `trade_income` or `selling_efficiency`
- `vassal_income` -> `subject_income_modifier`
- `reinforce_speed` -> `regiment_reinforcement_speed`
- `attrition_losses` -> `land_unit_attrition`
- `levy_size` -> `global_levy_size_modifier`
- `recruitment_speed` -> `regiment_recruit_speed`

Always confirm replacements in
`main_menu/common/modifier_type_definitions/00_modifier_types.txt` and compare
the complete vanilla system file, not only the field that raised the error.

## Population, income, and resource event effects

A small pop using a saved neighboring country scope:

```txt
capital = {
  add_pop = {
    culture = scope:trade_partner.culture
    religion = scope:trade_partner.religion
    type = pop_type:tribesmen
    size = 0.05
  }
}
```

Monthly-income-scaled gold supports clamps:

```txt
add_gold = {
  value = root.monthly_income_trade_and_tax
  min = 5
  max = 100
}
```

Raw materials can be changed by event:

```txt
change_raw_material = goods:tobacco
change_max_raw_material_workers = 1
```

Natural harbor quality can be improved with the location modifier type:

```txt
natural_harbor_suitability = 0.25
```

## Event override caution

EU5 events do not support normal database `INJECT`/`REPLACE`. The established
approach is an early-loading `0000_` event file that re-declares the namespace
and event. Treat every new override as **unverified until a fresh engine startup
confirms which duplicate definition wins**. Expect duplicate-definition noise
and inspect all rotated logs before claiming success.
