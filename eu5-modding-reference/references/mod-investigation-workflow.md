# Mod Investigation Workflow

When debugging why a modifier or feature isn't working in a mod, follow this workflow to investigate the mod files.

## Finding Mod Files

### Steam Workshop Location (Linux/Proton)
```
~/.steam/debian-installation/steamapps/workshop/content/3450310/<mod_id>/
```

### Finding the Mod ID
1. Check `playsets.json` in the EU5 user directory:
   ```
   ~/.steam/debian-installation/steamapps/compatdata/3450310/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/Europa Universalis V/playsets.json
   ```
2. Look for the mod path: `S:/steamapps/workshop/content/3450310/<mod_id>/`

### Getting Mod Metadata
```
<mod_dir>/.metadata/metadata.json
```
Contains: name, id, version, supported_game_version, tags

## Investigation Steps

### 1. Find the Modifier Definition
Search for the modifier name in the mod's `main_menu/common/static_modifiers/` folder:
```bash
grep -r "modifier_name" <mod_dir>/main_menu/common/static_modifiers/
```

### 2. Check the Scope
Look for `game_data = { category = ... }` in the modifier definition:
- `category = country` → Country-level modifier (appears in Country View)
- `category = location` → Location-level modifier (appears in Location View)
- `category = character` → Character-level modifier

### 3. Verify Application
Check how the modifier is applied in generic actions:
```bash
grep -r "add_country_modifier\|add_location_modifier" <mod_dir>/in_game/common/generic_actions/
```

### 4. Check Localization
Look for the modifier's name and description in localization files:
```bash
grep -r "STATIC_MODIFIER_NAME_<modifier>" <mod_dir>/main_menu/localization/
grep -r "STATIC_MODIFIER_DESC_<modifier>" <mod_dir>/main_menu/localization/
```

**Common Issue:** Empty description (`""`) means no tooltip text explaining the modifier.

### 5. Check for Conflicts
Search other enabled mods for the same modifier:
```bash
for mod_id in <list_of_mod_ids>; do
  grep -r "modifier_name" ~/.steam/debian-installation/steamapps/workshop/content/3450310/$mod_id/ 2>/dev/null
done
```

## Example: global_peasants_pop_growth Investigation

1. **Found in:** `01_IV2_dynamic_national_ideas_adm.txt`
2. **Scope:** `game_data = { category = country }` (country-level)
3. **Values:** 0.0025, 0.005, 0.0075, 0.01 (0.25% to 1%)
4. **Application:** Via `add_country_modifier` in generic actions
5. **Localization:** Description was empty (`""`)
6. **Conclusion:** Modifier works correctly, but:
   - It's country-level, not pop-level
   - Empty description means no tooltip explanation
   - Need to check Country View, not individual pop tooltips

## Related Files

- `references/modifier-scope-and-ui.md` - Where modifiers appear in UI
- `references/modifiers-and-defines.md` - Modifier types and definitions
- `references/debugging-and-console.md` - Debug mode commands
