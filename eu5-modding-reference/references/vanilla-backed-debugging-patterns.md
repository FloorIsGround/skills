# Vanilla-Backed EU5 1.3.x Debugging Patterns

Validated against Europa Universalis V 1.3.11 and a clean in-game debug-mode startup. Use this when a mod parses as JSON but gameplay files emit Jomini database, scope, modifier, or token errors.

## Source of Truth

Do not translate EU4 names by intuition. Compare each failing block against the live vanilla game files:

- Modifier names and scopes: `main_menu/common/modifier_type_definitions/00_modifier_types.txt`
- Building structures: `in_game/common/building_types/`
- Unit fields and terrain vocabulary: `in_game/common/unit_types/readme.txt` plus nearby vanilla units
- Culture groups: `in_game/common/culture_groups/00_culture_groups.txt`
- Heir selections: `in_game/common/heir_selections/`
- Static institution birth modifiers: `main_menu/common/static_modifiers/institutions.txt`

Use the closest complete vanilla equivalent, not isolated field substitutions, when a block's structure is wrong.

## Confirmed Metadata and Encoding

- `.metadata/metadata.json` requires `game_custom_data` in EU5 1.3.11, even when empty: `"game_custom_data": {}`.
- Metadata and generated mod text/localization files use UTF-8 BOM unless a specific setup format says otherwise.
- A missing `game_custom_data` produces `Expected member (game_custom_data)` and omits the mod from the in-game list.

## Building Patterns

- `location_potential` is location-scoped. Country-only triggers must be placed in `country_potential` or reached through `owner ?= { ... }`.
- Use optional scope comparisons such as `government_type ?= government_type:tribe` when the scope may be unset.
- Valid early military building fields include:
  - `employment_size = manpower_employment`
  - `build_time = medium_soldier_building` or `soldier_building`
  - `construction_demand = early_soldier_building_construction` or `soldier_building_construction`
- Fort-like buildings should follow `stockade`/`castle` patterns:
  - `category = defense_category`
  - a valid fort employment/build-time/construction demand
  - `fort_level` inside `raw_modifier`, not `local_fort_level`
- Market-center effects belong in `market_center_modifier` where vanilla uses that block.
- Goods keys must be live EU5 keys. For example, `lumber` is valid where `wood` is not.
- Every custom production-method key should receive a direct localization key, e.g. `my_building_maintenance: "My Building Maintenance"`.

## Unit Patterns

- Land-unit initiative is `initiative`, not the country modifier `army_initiative`.
- A country culture comparison uses `culture = culture:<key>`; a location comparison commonly uses `dominant_culture = culture:<key>`.
- Terrain keys in `combat`/`impact` must match EU5 vocabulary. Confirmed examples include `flatland`, `hills`, `plateau`, `mountains`, `forest`, `woods`, `wetlands`, `jungle`, `desert`, `arid`, `arctic`, `inland`, `coastal`, and `river`.
- `plains` and `farmlands` are not valid unit combat keys in EU5 1.3.11; use a semantically appropriate live key such as `flatland`.

## Common EU4-to-EU5 Modifier Replacements

Always verify against the live modifier database before applying these:

| Invalid/legacy name | Confirmed EU5 concept |
|---|---|
| `global_trade_power` | `global_merchant_power` |
| `trade_efficiency` | `trade_income` or `selling_efficiency`, depending on intent |
| `defensive_advantage` | `global_defensive` |
| `trade_steering` | `global_merchant_capacity_modifier` or another explicit trade mechanic |
| `local_tax_modifier` | `tax_income_efficiency` |
| `local_build_cost` | `global_build_buildings_efficiency` for country-wide construction efficiency |
| `vassal_income` / `global_vassal_tax_modifier` | `subject_income_modifier` |
| `tribute_income` | `tribute_payment_received_modifier` |
| `reinforce_speed` | `regiment_reinforcement_speed` or `army_reinforce_efficiency` |
| `attrition_losses` | `land_unit_attrition` |
| `levy_size` | `global_levy_size_modifier` or an estate-specific levy modifier |
| `recruitment_speed` | `regiment_recruit_speed` or `global_levy_recruitment_speed_modifier` |

If there is no faithful equivalent, remove the field rather than inventing a misleading mechanic.

## Confirmed North American Database IDs

Examples validated in EU5 1.3.11:

- Culture groups: `dhegiha_group`, `dakota_group`, `anishinabe_group`, `nahua_group`, `haudenosaunee_group`, `andean_group`
- Heir selections: `tribal_oldest_male`, `tribal_matrilineal`
- Native culture trigger: `culture = { is_culture_native_american = yes }`
- North America scope: `sub_continent = sub_continent:north_america`

## Institution Birth Modifier Pattern

An institution `<key>` expects a static location modifier named `<key>_birth`:

```txt
american_trade_network_birth = {
    game_data = { category = location }
    local_tribal_promotion = 5.0
}
```

Vanilla localizes its display name with:

```yaml
STATIC_MODIFIER_NAME_american_trade_network_birth: "Birthplace of $american_trade_network$"
```

Vanilla birth modifiers generally do not require a `STATIC_MODIFIER_DESC_*` key.

## Institution Testing Command

`add_institution_progress` requires the internal location key:

```txt
add_institution_progress american_trade_network cahokia 100
```

It changes one location. Repeat for enough owned locations, then embrace through the Institutions UI.

## Verification Loop

1. Build a red check from the exact current `error.log` messages.
2. Compare every failing field and database ID against vanilla.
3. Apply one subsystem fix at a time.
4. Verify UTF-8 BOM, brace balance, and source/install byte equality.
5. Run the local Python validator for structural checks.
6. Start a fresh debug-mode game session so `error.log` rotates and the engine reparses all files.
7. Filter the fresh log by mod filenames and identifiers. Zero matching parser/database errors is the authoritative green result.
8. Separate unrelated playset/save-setting errors from errors caused by the target mod.

The Python validator is useful for structure but does not replace the game's semantic parser.
