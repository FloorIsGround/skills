# Regional Modding Pitfalls: Americas Institutional Gates

## The Problem

Vanilla EU5's advance tree has institutional gates that hard-lock non-European
nations out of critical early-game technology. This is the single biggest
barrier to making native American nations playable.

### Specific Example: Iron and Horses

The `iron_working` advance (in `0_age_of_traditions.txt`) requires:
```
allow = { has_embraced_institution = institution:feudalism }
```

The `horse_riding` advance requires:
```
allow = {
    OR = {
        has_embraced_institution = institution:feudalism
        original_capital ?= { continent = continent:europe }
        original_capital ?= { continent = continent:asia }
        original_capital ?= { sub_continent = sub_continent:north_africa }
        original_capital ?= { sub_continent = sub_continent:west_africa }
        original_capital ?= {
            market ?= {
                OR = {
                    is_produced_in_market = goods:horses
                    is_traded_in_market = goods:horses
                }
            }
        }
    }
}
```

**Feudalism institution** (in `age_1_traditions_institutions.txt`) can only spawn:
```
can_spawn = {
    continent = continent:europe
    has_owner = yes
    num_pop_type:nobles > 0.1
}
```

**Result for North American nations (e.g. Cahokia/CHK):**
- Start at technology level 0 (from `american_east_coast_tribe.txt` template)
- Cannot embrace feudalism (Europe-only spawn)
- Not in Europe/Asia/Africa
- No horses in market (horses not produced in the Americas)
- Cannot research iron_working or horse_riding
- Cannot build footmen (basic military unit requires iron_working)
- Cannot get cavalry (requires horse_riding)

This is not a bug but a design oversight - the vanilla game assumes all nations
follow a European progression curve.

## Investigation Approach

When modding non-European nations, trace institutional gates systematically:

1. **Find critical advances**: Look in `common/advances/0_age_of_traditions.txt`
   and `2_army_unlocks.txt` for the earliest military/economic techs.

2. **Check allow conditions**: Search for `has_embraced_institution` or
   `requires` blocks that gate access.

3. **Trace institution spawns**: Look in `common/institution/` for
   `can_spawn` conditions - check continent requirements, pop type
   requirements, and spread mechanics.

4. **Check goods availability**: Search for `is_produced_in_market` or
   `is_traded_in_market` conditions - verify the required goods actually
   exist in the target region.

5. **Verify starting tech**: Check `main_menu/setup/templates/` for the
   nation's template - different regions have different starting tech levels.

### Key Files to Check

| What | Where |
|---|---|
| Iron working advance | `in_game/common/advances/0_age_of_traditions.txt` |
| Horse riding advance | `in_game/common/advances/0_age_of_traditions.txt` |
| Footmen unlock | `in_game/common/advances/2_army_unlocks.txt` |
| Feudalism institution | `in_game/common/institution/age_1_traditions_institutions.txt` |
| Nation templates | `main_menu/setup/templates/american_east_coast_tribe.txt` |
| Country setup | `in_game/setup/countries/eastcoast.txt` (for CHK/Cahokia) |

### grep Commands for Investigation

```bash
# Find advances requiring institutions
grep -B5 -A15 "has_embraced_institution" in_game/common/advances/*.txt

# Find institution spawn conditions
grep -B5 -A20 "can_spawn" in_game/common/institution/*.txt

# Find goods production requirements
grep -B5 -A15 "is_produced_in_market\|is_traded_in_market" in_game/common/advances/*.txt

# Check starting tech levels for a region
grep -A30 "TAG" main_menu/setup/templates/american_*.txt
```

## Solution Patterns

### Pattern 1: Alternate Unlock Conditions (Recommended)

Modify the advance's `allow` block to add region-specific alternatives:

```
allow = {
    OR = {
        has_embraced_institution = institution:feudalism
        continent = continent:americas  # Or specific cultures/governments
    }
}
```

This keeps the vanilla behavior for European nations while giving American
nations an alternative path.

### Pattern 2: Custom Institutions

Create region-specific institutions that spread through indigenous networks:

- **Mound Builder Culture** - spreads through Mississippi River trade
- **Haudenosaunee Confederacy** - spreads through diplomacy/alliance networks
- **Mesoamerican Calendar** - for Aztec/Inca equivalents

Gate advances behind these instead of feudalism.

### Pattern 3: Custom Unit Types

Create "High American" unit types under `common/unit_types/` with better stats
than vanilla native units. Gate them behind custom institutions/advances.

### Pattern 4: Starting Tech Override

Use country setup files to give American nations higher starting tech levels
or pre-researched advances:

```
starting_technology = 2  # Instead of 0
```

Or in the country setup file:
```
advances = {
    iron_working = yes
    horse_riding = yes
}
```


## Cultural-Specific Government Reforms

Vanilla has limited cultural government forms (Haudenosaunee Clan Mothers,
Great Law of Peace, Grand Council). Most nations get generic monarchy/
republic/theocracy paths.

### Vanilla Haudenosaunee Content (Already Exists)
- `haudenosaunee_clan_mothers` - matrilineal succession, estate satisfaction
- `iro_reforged_law_of_peace` - government reform slots, tribal cohesion
- `iro_council_of_the_fifty` - cabinet efficiency, estate satisfaction

### Pattern: Additive Government Reforms

Add culturally-specific reforms in `common/government_reforms/`:

```
mississippian_confederacy_reform = {
    unique = yes
    potential = {
        culture = { has_culture_group = culture_group:cahokia_culture_group }
        has_embraced_institution = institution:american_trade_network
    }
    government = tribe
    country_modifier = {
        government_reform_slots = 1
        monthly_tribal_cohesion = 0.15
        # ... culture-specific bonuses
    }
    years = 10
}
```

**Key principles**:
1. Use `unique = yes` for one-per-game reforms
2. Gate behind culture AND institution
3. Set `government = tribe` to restrict to tribal governments
4. Provide meaningful bonuses that reflect the culture's strengths

### Cultural Reform Examples

| Culture Group | Reform Name | Focus |
|---|---|---|
| Cahokia | Mississippian Confederacy | Trade, cultural influence |
| Plains tribes | Plains Warrior Society | Military, mobility |
| Anishinaabe | Anishinaabe Council | Diplomacy, stability |
| Haudenosaunee | Great Law (enhanced) | Governance, cohesion |
| Nahuatl | Aztec Triple Alliance | Military, tribute |
| Andean | Inca Socialism | Economy, development |

## Enhanced Tribal Confederation Path

Tribes can modernize into monarchy/republic/theocracy via
`tribal_modernization_law`, but these are generic European-style governments.
Create enhanced tribal laws that make tribes competitive without requiring
government type change.

### Pattern: Confederation Laws

Add new law groups in `common/laws/`:

```
confederation_governance_law = {
    law_category = administrative
    potential = { 
        has_tribal_government = yes
        has_embraced_institution = institution:american_trade_network
    }
    allow = { 
        has_tribal_government = yes
        has_embraced_institution = institution:american_trade_network
    }
    
    grand_council_policy = {
        country_modifier = {
            country_cabinet_efficiency = 0.1
            monthly_tribal_cohesion = 0.25
            diplomatic_reputation = 0.5
        }
        estate_preferences = { peasants_estate burghers_estate }
        years = 5
    }
}
```

**Law categories to consider**:
- Administrative: governance, councils, clan systems
- Diplomatic: wampum belts, trade alliances, defense pacts
- Economic: trade networks, land management, tribute
- Military: warrior societies, guerrilla warfare, levies

### Key Law Files

| File | Purpose |
|---|---|
| `00_tribes.txt` | Vanilla tribal laws (organization, migration, modernization) |
| `01_common.txt` | Shared laws across government types |
| `zz_indigenous_confederation_laws.txt` | Custom confederation laws (mod) |

## Vanilla Asset Reuse

Avoid creating custom assets when vanilla templates exist.

### Unit Types
- Use `copy_from = a_age_2_renaissance_*` to inherit base stats
- Modify with additional modifiers (combat bonuses, damage reduction)
- Set `gfx_tags` to reuse vanilla graphics
- Example: `a_war_party` copies from `a_age_2_renaissance_light_infantry`

### Buildings
- Base on vanilla templates (council_hall, trading_hub, forts)
- Use same `pop_type`, `employment_size`, `construction_demand`
- Modify `modifier` and `country_modifier` for unique effects
- Example: Mound Complex based on `council_hall`

### Localization
- Reuse vanilla icon codes and formatting
- Follow vanilla naming conventions (e.g., `unit_name: "Display Name"`)
- Use `l_english:` YAML format with UTF-8 BOM

## Verification

After implementing fixes, verify with console commands:

1. Start a game as Cahokia (tag CHK)
2. Open console (`~` key)
3. Use `debug_mode` to see province IDs
4. Check if iron_working is now researchable
5. Test that the mod doesn't break European nations' progression

## References

- Skill: `eu5-modding-reference` (main skill file)
- Vanilla files: `~/.steam/debian-installation/steamapps/common/Europa Universalis V/game/in_game/`
- Mod directory: `~/.steam/debian-installation/steamapps/compatdata/3450310/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/Europa Universalis V/mod/`
