# EU5 Live Validation and Regional Event Patterns

Validated against Europa Universalis V 1.3.11 (Pavia) on Linux/Proton. Use this reference when a local mod is missing from the menu, produces semantic parser errors, or adds location-driven regional event chains.

## Authoritative validation loop

1. Keep a canonical source mod and the installed Proton-prefix copy synchronized.
2. Preserve UTF-8 BOM on metadata, script, and localization files.
3. Run the local Python validator for JSON, braces, encoding, and obvious references.
4. Treat that validator as a static preflight only. It can miss scope/type/database errors and may falsely request raw localization keys for on-actions or static modifiers.
5. Have the user launch or restart EU5 with `-debug_mode` so main-menu and in-game databases are rebuilt.
6. Confirm `logs/error.log` is newer than the edited files. A stale log or a running game that did not reload the file is not verification.
7. Filter the fresh log by exact mod filenames, namespaces, and identifiers. Separate mod errors from unrelated playset/save-setting errors.
8. Iterate until the fresh startup log has zero references to the edited mod files.

## Metadata requirements

EU5 1.3.11 rejects otherwise valid local metadata when `game_custom_data` is absent:

```text
Mod metadata read error. Error: Expected member (game_custom_data)
```

Use UTF-8 BOM and include at least:

```json
{
  "name": "Example",
  "id": "example",
  "version": "1.0.0",
  "supported_game_version": "1.3.*",
  "tags": [],
  "relationships": [],
  "game_custom_data": {}
}
```

## Institution testing command

`add_institution_progress` requires an institution key, an internal location key, and an amount:

```text
add_institution_progress american_trade_network cahokia 100
```

It changes one location. Repeat for enough owned locations, then embrace through the Institutions UI.

## Common EU4-to-EU5 corrections

### Buildings

- `location_potential` is location-scoped. Reach country state through `owner ?= { ... }` or move the condition to `country_potential`.
- Use `government_type ?= government_type:tribe` when the scope may not expose a government type.
- Use live vanilla building templates as complete structural references, not isolated fields.
- Valid examples:
  - soldiers: `employment_size = manpower_employment`
  - military time: `medium_soldier_building` or `soldier_building`
  - fort time: `small_fort_building`
  - levy: `local_levy_size_modifier`
  - fort level belongs in `raw_modifier = { fort_level = 1 }`
- Goods use live keys such as `lumber`, not assumed aliases such as `wood`.
- Market-center effects belong in `market_center_modifier` when following `trading_hub`.

### Units

- Unit initiative field: `initiative`, not country modifier `army_initiative`.
- Country culture trigger: `culture = culture:cahokia_culture`.
- Location culture trigger: `dominant_culture = culture:...`.
- Terrain keys include `flatland`, `hills`, `plateau`, `mountains`, `forest`, `woods`, `wetlands`, `jungle`, `desert`, `arid`, `arctic`, `inland`, `coastal`, and `river`.
- `plains` and `farmlands` are not valid unit `combat` keys in 1.3.11.

### Laws and reforms

Verify every modifier against `main_menu/common/modifier_type_definitions/00_modifier_types.txt`. Useful replacements include:

| Invalid/legacy | EU5 equivalent |
|---|---|
| `global_trade_power` | `global_merchant_power` |
| `trade_efficiency` | `trade_income` or `selling_efficiency` |
| `trade_steering` | `global_merchant_capacity_modifier` |
| `local_tax_modifier` | `tax_income_efficiency` |
| `local_build_cost` | `global_build_buildings_efficiency` |
| `vassal_income` | `subject_income_modifier` |
| `tribute_income` | `tribute_payment_received_modifier` |
| `defensive_advantage` | `global_defensive` |
| `reinforce_speed` | `regiment_reinforcement_speed` |
| `attrition_losses` | `land_unit_attrition` |
| `levy_size` | `global_levy_size_modifier` |
| `recruitment_speed` | `regiment_recruit_speed` or `global_levy_recruitment_speed_modifier` |

Do not force a misleading replacement when no semantic equivalent exists. Removing one bad modifier is better than silently changing the mechanic.

Validate culture groups and heir-selection IDs against their live databases. Confirmed North American examples include `dhegiha_group`, `dakota_group`, `anishinabe_group`, `nahua_group`, `haudenosaunee_group`, `andean_group`, `tribal_matrilineal`, and `tribal_oldest_male`.

## Localization conventions

- Static modifiers use `STATIC_MODIFIER_NAME_<modifier>`; vanilla birth modifiers do not require `STATIC_MODIFIER_DESC_*`.
- Production-method/maintenance blocks use their direct keys, such as `stockade_maintenance`.
- Preserve `$localization_reference$` literally when scripting verification commands; shell interpolation can corrupt checks.

## Additive on-action registration

EU5 on-action list fields merge across files and mods. Installed Workshop mods use direct additive definitions:

```text
yearly_country_pulse = {
  on_actions = { my_yearly_pulse }
}
```

`on_institution_embraced` is hardcoded with:

```text
# root = country, scope:target = institution
```

Register a sub-on-action and gate it with:

```text
on_institution_embraced = {
  on_actions = { my_institution_pulse }
}

my_institution_pulse = {
  trigger = { scope:target = institution:american_trade_network }
  events = { my_namespace.1 }
}
```

For narrow ownership checks, put a cheap country-level trigger on a yearly sub-pulse and dispatch at most one visible event per year. This avoids adding several expensive generic event triggers to the global yearly list.

## Regional restoration chain pattern

Use two explicit phases:

1. **Ownership/restoration event**
   - native-American culture gate
   - ownership of a real location key
   - optional prerequisite restored location to guide expansion
   - gold/time investment
   - `add_pop` with `root.culture` and `root.religion` to represent nearby communities joining
   - permanent location marker variable and geography/goods-based modifier

2. **Institution follow-up event**
   - fires from `on_institution_embraced`, or is scheduled immediately when a site is restored after the institution is already embraced
   - improves RGO worker capacity with `change_max_raw_material_workers`
   - may specialize a weak good through `change_raw_material = goods:<key>`
   - adds network/trade/harbor modifier and increments a country node counter

Useful permanent effect shapes:

```text
add_pop = {
  culture = root.culture
  religion = root.religion
  type = pop_type:tribesmen
  size = 0.15
}

change_max_raw_material_workers = 1
change_raw_material = goods:tobacco
add_location_modifier = { modifier = my_modifier years = -1 mode = add }
```

`natural_harbor_suitability` is a valid location modifier. Prefer improving a location that already has a plausible coastal/river-delta harbor rather than creating a harbor at an inland site.

## Validated Mississippi-to-Gulf spine

| Location | Geography | Starting good |
|---|---|---|
| `cahokia` | continental flatland/woods | maize |
| `pacaha` | subtropical wetlands/woods | lumber |
| `chucalissa` | subtropical flatland/woods | clay |
| `quizquiz` | subtropical flatland/woods | clay |
| `natchez` | subtropical flatland/forest | lumber |
| `bulbancha` | subtropical wetlands/forest, harbor 0.40 | legumes |

Balanced specialization example:

- Keep maize/lumber and add RGO capacity.
- Keep one clay center as a pottery specialization.
- Offer another clay center a tobacco conversion (`default_market_price = 3`).
- Offer Gulf wetlands a saltworks conversion (`default_market_price = 4`).
- Improve Bulbancha with `natural_harbor_suitability = 0.25` and trade modifiers.

## Completion checklist

- [ ] All location, culture, good, modifier, building, and heir-selection IDs resolve against the live game.
- [ ] Event namespace and IDs are unique.
- [ ] Every visible title, description, and option has localization.
- [ ] Every static modifier has `STATIC_MODIFIER_NAME_*` localization.
- [ ] BOM, brace balance, and source/install byte identity verified.
- [ ] Static validator reports no errors/warnings.
- [ ] User restarts EU5; fresh log has zero references to the new files.
- [ ] Test manually via `event <namespace>.<id>` only after parser validation.
