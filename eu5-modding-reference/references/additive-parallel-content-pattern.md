# Additive Parallel Content Pattern

## When to Use

When you need to give specific nations access to mechanics that are gated behind
institutions or conditions they can't meet, but you can't modify vanilla files
(due to compatibility requirements or INJECT's sub-block limitation).

## The Problem

Vanilla EU5 has institution-gated advances that create hard locks for certain nations:

**Example: Iron Working Chain**
```
mining_advance -> metallurgy -> iron_working (requires feudalism)
```

American nations can't embrace feudalism (it only spawns in Europe), so they
can never research iron_working, even if they have iron provinces.

**Why INJECT Doesn't Work Here:**
- INJECT only works on top-level blocks
- You can't INJECT into the `allow = { }` sub-block of an existing advance
- REPLACE would break compatibility with other mods

## The Solution: Parallel Content

Create **new** advances/institutions that achieve the same goal through different
conditions. American nations use the parallel path; European nations keep vanilla.

### Pattern Structure

```
# Vanilla path (unchanged):
mining_advance -> metallurgy -> iron_working (requires feudalism)

# Parallel path (new):
mining_advance -> american_metalworking (requires american_trade_network)
```

### Implementation

1. **Create new institution** that can spawn in your target region:
```
american_trade_network = {
    age = age_1_traditions
    can_spawn = {
        continent = continent:america  # Different from feudalism
        has_owner = yes
    }
    # ... spread mechanics
}
```

2. **Create parallel advance** with same benefits but different gate:
```
american_metalworking = {
    age = age_1_traditions
    requires = metallurgy  # Same prerequisite as iron_working
    allow = {
        has_embraced_institution = institution:american_trade_network  # Different gate
    }
    can_extract_iron = yes  # Same benefits as iron_working
    unlock_building = bog_iron_smelter
}
```

3. **Gate units/buildings** behind the new institution:
```
a_cahokia_moundbuilders = {
    copy_from = a_age_2_renaissance_heavy_infantry  # Reuse vanilla template
    country_potential = {
        has_embraced_institution = institution:american_trade_network
        culture_definition = cahokia_culture
    }
}
```

## Key Benefits

1. **Zero vanilla modification** - completely compatible with other mods
2. **Uses vanilla assets** - `copy_from` for units, vanilla building templates
3. **Region-specific gating** - institutions spawn where you need them
4. **Cultural flavor** - can add cultural-specific variants

## Vanilla Advance Tree Reference (Age 1)

```
mining_advance (no requirements)
  -> metallurgy (no requirements)
    -> iron_working (requires feudalism)
    -> advanced_mining (requires iron_working)
    -> local_smelters (requires iron_working)
    -> faster_levy_recruitment (requires iron_working)
    -> unlock_footmen (requires iron_working)
      -> unlock_archers (requires unlock_footmen)

windmills_advance (no requirements)
  -> ranching (requires feudalism OR horses in market OR Europe/Asia/Africa)
    -> horse_riding (requires ranching, same conditions)
      -> feudalism_advance (requires horse_riding)
```

**American nations are locked out of:**
- Iron working (requires feudalism)
- Ranching/horse riding (requires feudalism or horses)
- Footmen/archers (require iron_working)
- Cavalry (requires horse_riding)

## Example Mod: Indigenous Advancement

Full implementation at: `~/eu5-mods/indigenous_advancement/`

**Files created:**
- `zz_indigenous_metalworking.txt` - Parallel metalworking advances
- `zz_american_institutions.txt` - American Trade Network institution
- `zz_high_american_units.txt` - Cultural unit types (Cahokia, Aztec, Inca)
- `zz_indigenous_buildings.txt` - Vanilla-based buildings
- `zz_indigenous_advancement_l_english.yml` - Localization

**Testing commands:**
```
embrace_institution american_trade_network
tech 5
tag CHK  # Switch to Cahokia
```

## Pitfalls

1. **Institution spread** - Make sure your institution can actually spread to
   target regions. Test spread mechanics thoroughly.

2. **Advance prerequisites** - Your parallel advance must share the same
   prerequisite chain as vanilla (e.g., both require metallurgy).

3. **Unit templates** - When using `copy_from`, ensure the source template
   exists in vanilla. Check `common/unit_types/` for available templates.

4. **Building categories** - Use existing vanilla categories (government_category,
   trade_category, military_category) to avoid UI issues.

5. **Localization** - All new content needs `_desc` variants for tooltips.

## Government Reforms and Laws Pattern

### Adding Government Reforms

Government reforms go in `in_game/common/government_reforms/`. For tribal nations:

```
# File: zz_indigenous_government_reforms.txt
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
        local_production_efficiency = 0.1
    }
    years = 10
}
```

**Key fields:**
- `unique = yes` - Only one country can have this
- `potential` - When reform appears (culture, institution checks)
- `government = tribe` - Restrict to tribal government type
- `country_modifier` - Bonuses when active
- `years` - Cooldown before changing

**Vanilla tribal reforms to reference:**
- `haudenosaunee_clan_mothers` - Matrilineal succession
- `iro_reforged_law_of_peace` - Great Law of Peace
- `iro_council_of_the_fifty` - Grand Council

### Adding Tribal Laws

Tribal laws go in `in_game/common/laws/`. Create new law groups:

```
# File: zz_indigenous_confederation_laws.txt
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
        }
        estate_preferences = {
            peasants_estate
            burghers_estate
        }
        years = 5
    }
}
```

**Key fields:**
- `law_category` - administrative, diplomatic, economic, military, religious
- `potential` - When law group appears
- `allow` - When laws can be selected
- `country_modifier` - Bonuses when active
- `estate_preferences` - Which estates prefer this option
- `years` - Cooldown before changing

**Vanilla tribal laws to reference:**
- `tribal_organization_law` - centralized_tribe, federal_tribe, clan_council
- `tribal_cultural_identity_law` - dynastic_lineage, rule_by_the_public, tribal_identity
- `tribal_modernization_law` - modernize_into_monarchy/republic/theocracy

### Modernization Paths

Vanilla tribes can upgrade to:
- `modernize_into_monarchy_policy` - Requires `dynastic_lineage_policy`
- `modernize_into_republic_policy` - Requires `rule_by_the_public_policy`
- `modernize_into_theocracy_policy` - Requires `state_of_faith_policy`

All cost 100 gold and reduce tribal cohesion by -1.

**For indigenous nations**, consider adding:
- Confederacy government type (distinct from European republic)
- Cultural-specific reforms (Mississippian, Haudenosaunee, Plains, etc.)
- Enhanced tribal mechanics that scale with institutions
