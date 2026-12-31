# Modifier Scope and UI Location

This document explains how modifier scopes work in EU5 and WHERE modifiers appear in the game UI.

## Overview

Modifiers in EU5 have different **scopes** that determine where they are applied and where they appear in the game interface. Understanding this distinction is critical for debugging why a modifier doesn't seem to be working.

## Modifier Scopes

### Country-level modifiers
These apply to the entire country, affecting all pops of the relevant type across all locations.

**Examples:**
- `global_peasants_pop_growth` - affects peasant growth in ALL locations
- `global_tax_modifier` - affects tax income nationwide
- `global_manpower_modifier` - affects manpower across all provinces

**Where to find them in the UI:**
- **Country View** → National Modifiers list (top of the country panel)
- Hover over your country flag/name to see national modifiers in tooltip
- Do NOT appear in individual pop tooltips or location views

### Location-level modifiers
These apply to specific provinces/locations.

**Examples:**
- `local_population_growth` - affects pop growth in that specific location
- `local_production_efficiency` - affects production in that location
- `local_tax_modifier` - affects tax in that location

**Where to find them in the UI:**
- **Location View** → Demographics tab (for population modifiers)
- **Location View** → Economy tab (for economic modifiers)
- Appear in location tooltips when hovering over provinces

### Pop-level modifiers
These apply to individual pops.

**Examples:**
- Pop satisfaction modifiers
- Pop promotion/demotion factors
- Pop-specific growth modifiers

**Where to find them in the UI:**
- **Pop tooltips** when hovering over specific pops in the Population tab
- Individual pop details in the Demographics view

## Common Debugging Scenarios

### "My modifier isn't showing up where I expected"

**Check 1: Is it the right scope?**
- If you added `global_peasants_pop_growth`, it appears in Country View, NOT in individual pop tooltips
- If you want to see the effect on specific pops, check the Demographics tab for each location

**Check 2: Is the modifier actually defined?**
- Verify the modifier exists in `common/modifier_type_definitions/`
- Check spelling carefully - misspelled modifiers fail silently

**Check 3: Is the modifier being applied?**
- For static modifiers: check `add_country_modifier` or `add_location_modifier` effects
- For auto modifiers: check the `potential_trigger` conditions
- Use debug mode (`-debug_mode`) to see active modifiers

### Example: global_peasants_pop_growth

This modifier is defined as:
- **Category:** country
- **Scope:** percent
- **Type:** good (positive)

When you set `global_peasants_pop_growth = 0.01` (1%), it:
1. Applies to ALL peasant pops across your entire country
2. Appears in Country View → National Modifiers
3. Does NOT appear in individual peasant pop tooltips
4. Affects the growth rate calculation for every peasant pop in every location

To verify it's working:
1. Open Country View and check National Modifiers list
2. Click on a location with peasants and check Demographics tab
3. Compare peasant growth with and without the modifier active

## Related Files

- `references/modifiers-and-defines.md` - Modifier types and static modifiers
- `references/culture-and-society.md` - Pop modding and social classes
- `references/debugging-and-console.md` - Debug mode and console commands
