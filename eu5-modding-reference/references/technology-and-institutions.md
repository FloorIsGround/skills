# Technology and Institutions

## Advance Modding (Tech Tree)

Advances represent technological progress. They form a tree structure with
root advances branching to children.

### File Location
```
in_game/common/advances/my_advances.txt
```

### Advance Structure
```
my_advance = {
  icon = fla_cloth                     # Icon name
  age = age_5_absolutism               # Age tab this belongs to
  requires = prerequisite_advance_key  # Parent advance (creates tree)
  
  # Modifiers (applied when researched)
  global_alum_output_modifier = 0.1
  global_dyes_output_modifier = 0.1
  
  # Modifiers during research
  modifier_while_progressing = {
    scale = {
      value = 1
      add = {
        value = legitimacy
        divide = 100
      }
    }
    potential_trigger = {
      government_type = government_type:monarchy
    }
    monthly_prestige = 0.05
  }
  
  # Conditions
  potential = { ... }                  # When advance appears
  allow = { ... }                      # When advance can be researched
  
  # Tree control
  allow_children = no                  # Prevents random child assignment
}
```

### Age System
- `age_1_traditions` - Age of Traditions (game start)
- `age_2_renaissance` - Renaissance
- `age_3_discovery` - Age of Discovery
- `age_4_reformation` - Reformation
- `age_5_absolutism` - Age of Absolutism
- `age_6_revolutions` - Age of Revolutions

### Tree Structure
- Advances with `requires` form parent-child relationships
- Root advances (no `requires`) branch randomly to children
- `allow_children = no` prevents an advance from being a parent
- `requires` must be defined BEFORE the advance that uses it

### Advance Modifiers
Advances are implicit modifier blocks - any modifier type can be placed directly
in the advance definition. These apply once researched.

### `modifier_while_progressing`
Modifiers applied during the research process, with dynamic scaling:
```
modifier_while_progressing = {
  scale = {
    value = 1                         # Base scale (100%)
    add = { value = some_variable }   # Dynamic adjustment
  }
  potential_trigger = { ... }         # Conditional application
  monthly_prestige = 0.05
}
```

### Age Events and New Unlocks
When an age changes, advances in the new age become available. Age preference
controls which age's advances an AI prioritizes.

### Starting Technology Level
Set in country setup:
```
starting_technology = 3
```

## Institution Modding

Institutions represent major societal developments that spread across the world.

### File Location
```
in_game/common/institution/my_institutions.txt
```

### Institution Structure
```
my_institution = {
  age = age_1_traditions              # Age when available
  
  can_spawn = {                        # Conditions for first appearance
    continent = continent:europe
    has_owner = yes
    num_pop_type:nobles > 0.1
  }
  
  promote_chance = {                   # Spawn probability factors
    add = {
      value = num_pop_type:nobles
      multiply = 10
    }
  }
  
  # Spread mechanics
  spread_from_friendly_coast_border_location = {
    value = institution_base_spread_from_friendly_neighbor_with_early
    add = {
      value = num_pop_type:nobles
      multiply = 0.5
    }
  }
  spread_from_any_coast_border_location = institution_base_spread_from_neighbor_with_early
  spread_from_any_import = institution_trade_spread_value_early
  spread_scale_on_control_if_owner_embraced = 2
  spread_embraced_to_capital = institution_total_embraced_to_capital_early
  spread_to_market_member = institution_spread_to_market_member_early
}
```

### Spread Mechanics
Institutions spread through:
- Friendly coastal border locations
- Any coastal border locations
- Trade routes (`spread_from_any_import`)
- Market membership
- Capital embrace spread

### Common Spread Script Values
- `institution_base_spread_from_friendly_neighbor_with_early`
- `institution_base_spread_from_neighbor_with_early`
- `institution_trade_spread_value_early`
- `institution_total_embraced_to_capital_early`
- `institution_spread_to_market_member_early`

## Script Values

Named numeric expressions for dynamic calculations.

### File Location
```
in_game/common/script_values/my_values.txt
```

### Static Value
```
my_value = 0.2
```

### Dynamic Value
```
complex_value = {
  value = 1
  add = { value = legitimacy }
  divide = { value = 100 }
  multiply = { value = war_exhaustion }
}
```

### Conditional Value
```
conditional_value = {
  value = 0
  if = {
    limit = { current_year >= 1400 }
    value = 1
  }
  if = {
    limit = { stability > 75 }
    add = 0.5
  }
}
```

### Usage
Script values are referenced by name wherever a numeric value is expected:
```
modifier = {
  monthly_prestige = my_value         # uses 0.2
}
```

**Important**: Static script values work in static modifier definitions.
Dynamic script values do NOT work there (only in runtime script contexts).
