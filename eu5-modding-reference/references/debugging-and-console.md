# Debugging and Console

## Debug Mode

### Enabling Debug Mode

**Steam (Linux/Proton):**
1. Right-click EU5 in Steam library
2. Properties > Launch Options
3. Add: `-debug_mode`
4. Launch game

**Without Steam (Windows):**
1. Navigate to `binaries/` folder
2. Create shortcut for `eu5.exe`
3. Add `-debug_mode` to shortcut target
4. Launch via shortcut

### Debug Mode Features
- Console Window (Shift+2, Alt+2+1, Shift+3, ~, `, etc.)
- Debug Menus (GUI Editor, Script Explorer)
- Debug Info tooltips on map
- Ctrl+click country = take control
- Ctrl+Alt+click state = take state
- File watcher: auto-reloads changed files (including mods)

### Disabling Debug Mode
Remove `-debug_mode` from launch options. Re-enable achievements after
removing all mods and verifying checksum.

## Console Commands

Open console with Shift+2, Alt+2+1, ~, or ` (varies by keyboard).

### Essential Commands for Modding

**Testing:**
```
debug_mode                    # Toggle debug info tooltips
tag TAG                       # Switch to play as country TAG
cash 10000                    # Add treasury
stability 100                 # Set stability
prestige 100                  # Set prestige
legitimacy 100                # Set legitimacy
tech 5                        # Set technology level
```

**Spawning:**
```
spawn_unit TAG location unit_type count  # Spawn units
spawn_rebels TAG rebel_type count       # Spawn rebels
```

**Events:**
```
event my_events.1              # Fire event for current country
event my_events.1 TAG          # Fire event for specific country
```

**Diplomacy:**
```
alliance TAG TAG               # Create alliance
war TAG TAG                    # Start war between countries
peace TAG                      # End all wars for country
```

**Modifiers:**
```
add_modifier TAG modifier_name duration  # Add modifier
remove_modifier TAG modifier_name        # Remove modifier
```

**Institutions:**
```
add_institution_progress <institution> <location> <amount>
# Verified example:
add_institution_progress american_trade_network cahokia 100
```
`add_institution_progress` requires an internal **location key**, not a country
tag. It changes one location's progress and does not directly embrace the
institution for the country. Repeat it for enough owned locations, then embrace
the institution through the Institutions UI.

**Setup:**
```
reload_all                    # Reload all mod files
reload events                 # Reload event files
reload common                 # Reload common files
reload setup                  # Reload setup files
```

**Debug:**
```
debugtooltip                  # Toggle detailed tooltips
debug_shapes                  # Toggle shape rendering
debug_mode_save               # Save with debug info
```

### Console Tips
- Press Up/Down arrow to traverse command history
- Tab for autocomplete
- Many commands can be toggled by repeating
- Some require save reload to take effect
- Console output goes to `logs/error.log`

## Error Log

### Location
```
Documents/Paradox Interactive/Europa Universalis V/logs/error.log
```

### Common Errors
- `Could not find [key]` - missing localization key
- `Unknown identifier` - typo in script
- `Could not locate file` - wrong file path
- `Duplicate definition` - name already used
- `Missing namespace` - event file missing namespace declaration

### Reading Error Log
Errors include file path, line number, and context. Fix the script at the
indicated location.

## File Watcher

Debug mode enables automatic file reloading:
- Modified files are detected and reloaded
- Works for events, common files, localization
- Some changes require game restart
- Save and reload for setup changes

## Checksum

The checksum in the bottom-right of the main menu indicates mod status:
- Correct checksum = no mods active (achievements enabled)
- Different checksum = mods active (achievements disabled)

## Console Commands Reference

Full list: https://eu5.paradoxwikis.com/Console_commands

### Useful Modding Commands
```
oos_prompt                     # Show out-of-sync window
oos_dump                       # Dump OOS info
print_randomlog                # Print random log
force_oos                      # Force desync
```

## Troubleshooting

### Mod Not Loading
1. Check metadata.json exists and is valid JSON
2. Verify folder structure (in_game/, main_menu/)
3. Check file encoding (UTF-8 BOM for most files)
4. Enable debug mode and check error.log

### Event Not Firing
1. Verify namespace declaration
2. Check event ID format (namespace.number)
3. Verify trigger conditions are met
4. Check mean_time_to_happen isn't too high
5. Look for errors in error.log

### Modifier Not Working
1. Verify modifier type name is correct
2. Check scope (country modifier vs location modifier)
3. Ensure values are numbers/booleans
4. Static modifiers can't use dynamic script values

### Building Not Appearing
1. Check country_potential and allow triggers
2. Verify pop_type is correct
3. Check building category exists
4. Ensure prerequisite buildings exist

### INJECT/REPLACE Not Working
1. Only works on top-level blocks
2. Does NOT work on scripted effects/triggers
3. File must load AFTER target (use zz_ prefix)
4. Target must exist in loaded files
