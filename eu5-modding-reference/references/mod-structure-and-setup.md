# Mod Structure and Setup

## Folder Structure

EU5 mods mirror the base game's `game/` folder. Three top-level folders control
load order:

```
mod/YourMod/
  .metadata/
    metadata.json          # UTF-8 BOM required
    thumbnail.png          # <1MB, 512x512 recommended
  in_game/                 # Gameplay data (loaded last)
    common/
    events/
    setup/
  main_menu/               # Menu UI, static modifiers, localization (loaded 2nd)
    common/
    localization/
  loading_screen/          # Boot screen data (loaded 1st)
    common/
      defines/             # Engine defines go here
```

### Path Rules
- Paths start from `in_game/`, `main_menu/`, or `loading_screen/` - NOT `game/`
- Misspelled folders **silently fail** with no error
- Events can have arbitrary subfolders for organization
- Example correct: `mod/MyMod/in_game/events/my_events.txt`
- Example WRONG: `mod/MyMod/game/in_game/events/my_events.txt` (extra `game/`)

### Top Folder Loading Order
1. `loading_screen` - boot logos, defines
2. `main_menu` - menu UI, static modifiers, modifier type definitions, localization
3. `in_game` - all gameplay systems

## metadata.json

```json
{
  "name": "My Mod",
  "id": "my_mod_id",
  "version": "1.0",
  "supported_game_version": "1.3.*",
  "short_description": "Description for workshop.",
  "tags": ["Gameplay", "Events"],
  "relationships": [
    {
      "rel_type": "dependency",
      "id": "other_mod_id",
      "display_name": "Other Mod",
      "resource_type": "mod",
      "version": "1.0.*"
    }
  ],
  "game_custom_data": {
    "replace_paths": ["common/advances"]
  }
}
```

Key fields:
- `id` - internal mod ID, used for dependency resolution (NOT the workshop folder number)
- `supported_game_version` - use `*` or `x` for wildcards
- `relationships[].rel_type` - only `"dependency"` is supported
- `game_custom_data` - required by EU5 1.3.11 even when empty; use `{}` if no custom data is needed
- `replace_paths` - REPLACES entire folders, breaks compat with other mods

If `game_custom_data` is omitted, `logs/error.log` reports
`Mod metadata read error. Error: Expected member (game_custom_data)` and the
mod is omitted from the in-game list.

**Encoding**: UTF-8 with BOM (`\xEF\xBB\xBF`). Parse with
`encoding="utf-8-sig"` in Python.

## Setup Modding

Setup files create the game's starting state. They live under `setup/` in the
appropriate top folder.

### Country Definitions
Location: `in_game/setup/countries/` (UTF-8 BOM)

```
YEM = {
  color = color_culture_yemeni
  color2 = rgb { 16 41 202 }
  culture_definition = yemeni_culture
  religion_definition = sunni
}
```

### Country Setup (Starting History)
Location: `main_menu/setup/start/` (UTF-8 WITHOUT BOM)

```
countries = {
  countries = {
    SKE = {
      own_control_core = {
        varberg halmstad kungsbacka
        ronneby bregne solvesborg
      }
      our_cores_conquered_by_others = { laholm asbo }
      capital = lund
      include = "catholic_monarchy"
      include = "expl_scandinavia"
      country_rank = rank_kingdom
      government = {
        ruler = swe_magnus_eriksson
        ruler_term = {
          character = swe_magnus_eriksson
          start_date = 1332.6.19
          regnal_number = 1
        }
      }
    }
  }
}
```

### Setup Templates
Location: `main_menu/setup/templates/`

Templates are reusable setup blocks referenced via `include = "template_name"`
in country setup. Common templates: `catholic_monarchy`, `expl_scandinavia`.

### Setup Managers (Additive)
Most setup managers are additive - adding to vanilla is easy, removing requires
replacing entire files. Managers include:
- Institution manager
- Religion manager
- Market manager
- Dynasty manager
- Character DB
- Location setup (pops, buildings, modifiers)
- Road network
- Diplomacy manager
- Building manager
- War manager
- Disease outbreak manager

### Location Setup
```
location_name = {
  owner = TAG
  pop = {
    pop_type = peasants
    size = 100
  }
  building = {
    type = farmland
    level = 2
  }
  institutions = {
    institution_name = 0.5  # spread percentage
  }
}
```

## Linux/Proton Paths

```
~/.steam/debian-installation/steamapps/compatdata/3450310/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/Europa Universalis V/mod/
```

Create `mod/` if it doesn't exist. Extract mod folders directly into it.
Each mod = its own subfolder with `in_game/` and/or `main_menu/` inside.

Steam Workshop downloads: `Steam/steamapps/workshop/content/3450310/`

### Extracting Workshop Mods
Workshop zips often bundle multiple mods by subscription ID:
```
unzip -l workshop.zip              # list contents first
unzip -o workshop.zip "target_mod/*" -d /tmp/extract
cp -r /tmp/extract/target_mod "$MOD_DIR/mod/"
```

## Tools

- **Arcanum** - official modding tool
- **PDX DeepL** - localization translation
- **PDX Flag Builder** - custom flag generation
- **PDX Workshop Manager** - workshop upload management
- **Community Mod Toolkit** - community tools
- **Debug mode** - add `-debug_mode` to Steam launch options
