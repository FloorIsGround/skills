# Modifiers and Defines

## Modifier Types

Modifier types are the individual values that can be applied to game objects.
They appear on the left side of modifier blocks throughout the game.

### Common Modifier Types

**Economy:**
- `global_tax_modifier` - affects tax income
- `local_production_efficiency` - local production
- `build_buildings_cost` - building cost
- `trade_income_modifier` - trade income
- `monthly_treasury` - direct treasury gain

**Military:**
- `military_tactics` - damage reduction
- `discipline` - damage dealt
- `land_morale_modifier` - morale
- `army_initiative` - combat initiative
- `siege_effectiveness` - siege speed

**Diplomacy:**
- `diplomatic_reputation` - reputation
- `improve_relation_impact` - relation improvement
- `peace_offer_fairness` - peace deal value
- `monthly_prestige` - prestige gain

**Government:**
- `country_cabinet_efficiency` - cabinet effectiveness
- `legislative_efficiency` - law passing
- `stability_cost` - stability changes
- `monthly_legitimacy` - legitimacy gain
- `monthly_stability` - stability changes

**Population:**
- `local_cultural_tradition` - cultural tradition
- `local_cultural_influence` - cultural influence
- `local_crown_estate_power` - crown power
- `local_population_growth` - pop growth

**Religion:**
- `monthly_religious_influence` - religious influence
- `maximum_religious_influence` - cap on influence

Full reference: https://eu5.paradoxwikis.com/Modifier_types

## Static Modifiers

Dynamic modifiers applied during gameplay via effects.

### File Location
```
main_menu/common/static_modifiers/my_modifiers.txt
```

### Structure
```
my_modifier = {
  # Modifier types
  country_cabinet_efficiency = 0.1
  auto_conquer_at_war = yes
  
  # Game data (determines scope)
  game_data = {
    category = country                 # or location, character, unit, etc.
    decaying = yes                     # Optional: linear decay over time
  }
}
```

### Categories
- `character` - applied to characters
- `country` - applied to countries
- `international_organization` - applied to IOs
- `location` - applied to locations
- `mercenary` - applied to mercenary companies
- `province` - applied to provinces
- `rebel` - applied to rebels
- `religion` - applied to religions
- `unit` - applied to military units

### Applying/Removing Modifiers
```
# Add
add_country_modifier = {
  name = my_modifier
  duration = 365                      # Days (-1 = permanent)
}

# Remove
remove_country_modifier = my_modifier
```

### Decaying Modifiers
When `decaying = yes`, modifier strength decreases linearly over time.
At 50% remaining duration, modifier is at 50% strength.

### Static Value Requirement
Modifier values in static modifiers MUST be static (no dynamic calculations):
```
# WORKS
my_modifier = {
  monthly_prestige = 0.05
}

# WORKS (static script value)
test_value = 0.2
my_modifier = {
  monthly_prestige = test_value
}

# DOES NOT WORK (dynamic value)
test_value = {
  value = 0.1
  multiply = war_exhaustion
}
my_modifier = {
  monthly_prestige = test_value       # ERROR
}
```

## Auto Modifiers

Modifiers that automatically apply based on conditions, without explicit
add/remove effects.

### Structure
```
my_auto_modifier = {
  game_data = {
    category = country
  }
  
  potential_trigger = { ... }
  
  scale = {
    value = 1
    add = { value = some_variable }
  }
  
  modifier_type_1 = 0.1
  modifier_type_2 = 0.05
}
```

## Defines

Engine variables that regulate basic game behaviors. Static and global.

### File Location
```
loading_screen/common/defines/00_defines.txt        # Base game
<mod>/loading_screen/common/defines/01_mod_defines.txt  # Your mod
```

### Structure
```
NCountry = {
  COUNTRIES_GETTING_SCORE = 12
}

NDiplomacy = {
  CALL_FOR_PEACE_THRESHOLD_MONTHS = 120
}

NEconomy = {
  BASE_TAX_RATE = 0.1
}
```

### Key Define Sections

**AI:**
- `AI_MIN_SCORE_TO_BE Interested` - AI interest threshold
- Various AI behavior weights

**Country:**
- `COUNTRIES_GETTING_SCORE` - top countries gaining score
- Country ranking parameters

**Diplomacy:**
- `CALL_FOR_PEACE_THRESHOLD_MONTHS` - peace threshold
- Alliance limits

**Economy:**
- `BASE_TAX_RATE` - base taxation
- Trade parameters

**Estate:**
- Estate threshold values
- Power calculations

**War:**
- War score parameters
- Siege values

**Pop:**
- Population growth parameters
- Promotion rates

### Modding Defines
Create a new file in your mod's `loading_screen/common/defines/` that loads
after base game files (e.g., `01_mod_defines.txt`). Only include the defines
you want to change:

```
NCountry = {
  COUNTRIES_GETTING_SCORE = 15    # Base game: 8
}
```

In multiple mods, last-loaded filename wins for each define.

### Hardcoded Defines
Some defines cannot be changed by modding. These regulate core engine behavior
like camera FOV, estate thresholds, and UI parameters.

Full define reference: https://eu5.paradoxwikis.com/Defines
