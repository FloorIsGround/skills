# Crisis Systems

## Disaster Modding

Disasters represent internal turmoil that befalls countries.

### File Location
```
in_game/common/disasters/my_disasters.txt
```

### Disaster Structure
```
my_disaster = {
  monthly_spawn_chance = 1            # 0-1, monthly % chance to start
  
  can_start = {
    stability <= 25
    current_year >= 1400
  }
  
  modifier = {                         # Ongoing disaster modifier
    monthly_stability = -0.1
  }
  
  can_end = {
    OR = {
      current_year > 1500
      var:target_var >= 90
    }
  }
  
  on_start = {                         # Effects when disaster starts
    set_variable = { name = target_var value = 0 }
  }
  
  on_monthly = {                       # Monthly effects (country scope)
    random_list = {
      11 = { }
      1 = { fire_my_disaster_event = yes }
    }
  }
  
  on_end = {                           # Effects when disaster ends
    remove_variable = target_var
  }
  
  fire_only_once = yes                 # Can only fire once per country
  mapmode_selection = { ... }          # Custom mapmode during disaster
  disaster_image = "gfx/image.dds"     # Custom disaster UI image
}
```

### Key Points
- `can_start` and `can_end` are in country scope
- `on_start`, `on_monthly`, `on_end` are in country scope
- Once naturally ended, cannot refire without script/console
- `monthly_spawn_chance` can be a script value for dynamic chances

### Dynamic Spawn Chance
```
monthly_spawn_chance = {
  value = 0
  if = {
    limit = { current_year >= 1400 }
    value = 1
  }
}
```

## Situation Modding

Situations represent complex political, economic, or societal phenomena.
Similar to disasters but with more flexibility.

### File Location
```
in_game/common/situations/my_situations.txt
```

### Situation Structure
```
my_situation = {
  monthly_spawn_chance = 1
  
  can_start = {
    country_exists = c:FRA
    current_year >= 1400
  }
  
  can_end = {
    OR = {
      current_year > 1500
      NOT = { country_exists = c:FRA }
    }
  }
  
  visible = {                          # Who can see this situation
    exists = c:FRA
    knows_country = c:FRA
  }
  
  on_start = {
    set_variable = { name = targetted_country value = c:FRA }
  }
  
  on_monthly = {
    var:targetted_country = {
      random_list = {
        11 = { }
        1 = { fire_my_situation_event = yes }
      }
    }
  }
  
  map_color = {
    if = {
      limit = { owner ?= c:FRA }
      value = map_FRA
    }
  }
}
```

### Situation vs Disaster
- Situations have `visible` (who sees them)
- Situations can be scoped to with `situation` scope link
- Situations hold variables even when not active
- Both can be forcefully started/ended with effects

### Situation Scope
Situations are valid scopes. Variables can be saved on them:
```
my_situation = {
  on_start = {
    set_variable = { name = my_var value = 42 }
  }
}
# Later, in any script:
my_situation = {
  var:my_var  # = 42
}
```

### Force Starting/Ending
```
activate_situation = my_situation
end_situation = my_situation
```

## Disease Modding

Diseases are a dynamic system with spread, mortality, and resistance mechanics.

### File Location
```
in_game/common/diseases/my_diseases.txt
```

### Disease Structure
```
my_disease = {
  monthly_spawn_chance = 0.01         # Script value
  
  spawn = {                            # Where disease appears
    add_disease_presence = {
      location = random_location
      amount = 100
    }
  }
  
  on_spread_to_country = {            # When disease enters a country
    ROOT = { add_stability = -5 }
  }
  
  # Location impact
  location_modifier = {
    potential_trigger = { ... }
    scale = { ... }
    local_tax_modifier = -0.2
    local_population_growth = -0.1
  }
  
  # Mortality
  mortality_rate = {
    value = 0.01
    scale = { ... }
  }
  
  # Spread mechanics
  environmental_infection = { ... }
  stagnation = { ... }
  resistance_decay = { ... }
}
```

### Disease Scopes
- `scope:disease` - the disease instance
- No ROOT in `spawn`, but `scope:disease` is available
- `on_spread_to_country`: ROOT = country, scope:disease = disease

### Disease Spread
Diseases spread through:
- Environmental infection
- Trade/contact between locations
- Stagnation mechanics
- Resistance decay

### Disease Presence
Managed with effects:
- `add_disease_presence` - increase presence at location
- `remove_disease_presence` - decrease presence
- Presence scales impact modifiers

## Creating Crisis Events

For all crisis systems (disasters, situations, diseases), events follow the
standard event structure but are typically fired from `on_monthly` or
`on_start` blocks.

### Event Pattern for Crises
```
namespace = my_crisis_events

my_crisis_events.1 = {
  type = country_event
  title = my_crisis.1.title
  desc = my_crisis.1.desc
  
  immediate = {
    # Calculate crisis variables
  }
  
  option = {
    name = my_crisis.1.a
    # Good option
    var:crisis_var = { add = 10 }
  }
  
  option = {
    name = my_crisis.1.b
    # Bad option
    var:crisis_var = { add = -5 }
  }
}
```

### Firing from Disasters/Situations
```
on_monthly = {
  random_list = {
    11 = { }                          # 11/12: nothing
    1 = { country_event = { id = my_events.1 } }  # 1/12: event
  }
}
```
