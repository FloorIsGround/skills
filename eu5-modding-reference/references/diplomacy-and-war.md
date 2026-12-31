# Diplomacy and War

## Casus Belli (CB)

Casus bellis are the primary way to go to war.

### File Location
```
in_game/common/casus_belli/my_cb.txt
```

### CB Structure
```
cb_my_war = {
  # Visibility (when CB appears in fabricate UI)
  visible = {
    country_rank = country_rank:rank_kingdom
    scope:target = c:FRA
  }
  
  # When CB can be created
  allow_creation = {
    country_rank = country_rank:rank_kingdom
    NOT = { alliance_with = scope:target }
  }
  
  # The wargoal type this CB uses
  war_goal_type = my_wargoal_type
  
  # Expiration
  months = 60                          # CB expires after N months
  
  # Declaration requirements
  declaration = {
    cost = 50                          # Diplomatic cost
    prestige = -10                     # Prestige cost
  }
  
  # AI behavior
  ai = {
    will_do = {
      factor = 1
      modifier = { factor = 0.5 in_danger = yes }
    }
  }
}
```

## Wargoal Types

Wargoals define what happens when a war is fought with a CB.

### File Location
```
in_game/common/casus_belli/wargoals/my_wargoal.txt
```

### Wargoal Structure
```
my_wargoal_type = {
  # Ticking warscore
  ticking_warscore = {
    location = scope:target.capital    # Location for ticking
    months_per_point = 12              # Months per warscore point
  }
  
  # War name
  war_name = "MY_WAR_NAME"
  
  # Peace parameters for attacker
  attacker = {
    # Costs to defender
    costs = {
      prestige = 50
      treasury = 100
    }
    
    # What attacker can demand
    allowed_locations = {
      every_owned_location = { owner = scope:target }
    }
    
    # Subjugation
    can_subjugate = yes
  }
  
  # Peace parameters for defender
  defender = {
    costs = {
      prestige = 25
    }
  }
  
  # Subject/overlord rules
  subject_rules = {
    can_fight_overlord_allies = no
  }
  
  # AI
  ai = {
    will_use = { factor = 1 }
  }
}
```

### Ticking Warscore
Controls automatic warscore gain over time:
```
ticking_warscore = {
  location = scope:target.capital
  months_per_point = 12
}
```

## Scripted Peace Treaties

Custom peace treaty options beyond standard demands.

### File Location
```
in_game/common/casus_belli/peace_treaties/my_peace.txt
```

### Peace Treaty Structure
```
my_peace_treaty = {
  # Requirements
  requirements = {
    warscore >= 50
    has_cb = cb_my_war
  }
  
  # Effects when peace is signed
  effects = {
    scope:target = {
      add_stability = -20
    }
    root = {
      add_treasury = 500
    }
  }
  
  # Category for UI grouping
  category = territorial
  
  # AI behavior
  ai = {
    will_use = {
      factor = 1
    }
    antagonism_cost = 25              # Increases rival's antagonism
  }
  
  # Warscore cost
  warscore_cost = 30
  
  # Target selection
  interaction_targets = {
    looking_for_a = location
    target_flag = peace_target
  }
}
```

### Scopes in Peace Treaties
- `root` - the country signing peace
- `scope:target` - the other party
- `scope:war` - the war being ended

## Actions (Generic, Character, Country)

Actions define interactions available in the game UI.

### File Location
```
in_game/common/actions/my_actions.txt       # Generic actions
in_game/common/character_interactions/     # Character interactions
```

### Generic Action Structure
```
my_action = {
  message = yes
  price = price:action_cost
  price_modifier = { ... }
  
  potential = { ... }
  allow = { ... }
  effect = { ... }
  
  # Interaction target selection
  select_trigger = {
    looking_for_a = country
    source = actor
    target_flag = recipient
    name = "choose_country"
    column = { data = name }
    visible = { ... }
    enabled = { ... }
  }
  
  # AI
  ai_tick = daily
  ai_tick_frequency = 120
  ai_will_do = { factor = 1 }
}
```

### Interaction Target System
The `select_trigger` block provides UI for choosing targets:
- `looking_for_a` - scope type: `country`, `character`, `location`, `unit`
- `source` - who is acting
- `target_flag` - where selected target is saved
- `column` - UI display columns

### Country Interactions (Diplomacy)
```
in_game/common/country_interactions/my_diplo.txt
```
These include acceptance/rejection, diplomat usage, and costs.

### Cabinet Actions
Government cabinet members can perform specific actions with progress tracking.

## Diplomacy Manager (Setup)
Starting diplomatic relationships are set in the diplomacy manager under
`main_menu/setup/start/`.
