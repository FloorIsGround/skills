# Culture and Society

## Culture Modding

### File Location
```
in_game/common/cultures/my_cultures.txt
```

### Culture Structure
```
my_culture = {
  language = my_dialect               # Language or dialect spoken
  color = map_MY_CULTURE              # Map color (named_color or RGB/HSV)
  tags = { my_gfx western_european_gfx european_gfx }  # 3D graphics groups
  
  opinions = {                         # Starting opinions of other cultures
    friendly_culture = kindred
    rival_culture = enemy
    neutral_culture = neutral
  }
  
  culture_groups = {                   # Culture groups this belongs to
    my_group
    broader_group
  }
}
```

### Opinion Levels
- `kindred` - same culture family
- `positive` - friendly
- `neutral` - neutral
- `negative` - unfriendly
- `enemy` - hostile

### Culture Groups
```
in_game/common/culture_groups/my_groups.txt
```
Minimal definition:
```
my_group = { }
```
A culture can belong to multiple groups.

### Languages and Dialects
Languages define naming conventions and patronym systems:

```
in_game/common/languages/my_language.txt
```

Language features:
- Patronym properties (family name generation)
- Location-based name properties
- Dialect inheritance

## Religion Modding

### File Location
```
in_game/common/religions/my_religions.txt
```

### Religion Structure
```
my_religion = {
  color = color_my_religion
  group = my_religion_group           # Must match a religion group
  enable = 9999.1.1                   # Date when religion becomes available
  
  religious_aspects = 3               # Number of aspects
  has_religious_influence = yes
  ai_wants_convert = yes
  
  # Definition modifiers
  definition_modifier = {
    global_max_literacy = 5
    global_build_buildings_cost = -0.05
    monthly_religious_influence = 0.1
    maximum_religious_influence = 400
  }
  
  # Opinions with other religions
  opinions = { }
  
  # Unique character names
  unique_names = {
    name_aaron name_abraham name_james
  }
}
```

### Religion Groups
```
in_game/common/religions/religion_groups.txt
```
```
my_group = {
  my_religion = { }
  another_religion = { }
}
```

### Religious Schools
Optional specialization for religions:
```
my_school = {
  modifier = {
    monthly_religious_influence = 0.05
  }
  potential = { ... }
  allow = { ... }
}
```

### Religious Aspects
Customizable belief aspects:
```
my_aspect = {
  modifier = {
    stability_cost = -0.1
  }
  potential = { ... }
  allow = { ... }
}
```

### Holy Sites
Locations with special religious significance:
```
my_holy_site = {
  location = location_key
  religion = my_religion
  modifier = {
    monthly_religious_influence = 0.1
  }
}
```

### Gods (Polytheistic)
```
my_god = {
  modifier = {
    monthly_prestige = 0.05
  }
  potential = { ... }
  allow = { ... }
  icon = god_icon_name
  
  avatars = {
    my_avatar = {
      modifier = { ... }
    }
  }
}
```

## Pop Modding

### File Location
```
in_game/common/pop_types/my_pops.txt
```

### Pop Type Structure
```
my_pop = {
  color = pop_color
  editor = 0.05                       # Map editor spawn weight
  assimilation_conversion_factor = 0.05
  pop_food_consumption = 20.0
  city_graphics = 1.0
  
  # Class
  upper = yes                         # Upper class
  has_cap = yes                       # Has population cap
  grow = yes                          # Can grow naturally
  
  # Estate assignments
  nobles_estate = {}
  dhimmi_estate = { is_dhimmi = yes }
  tribes_estate = { is_gaelic_clans = yes }
  
  # Promotion
  promotion_factor = 0.1
  migration_factor = 0.5
  promote_to = my_other_pop_type
  
  # Market language
  counts_towards_market_language = yes
  
  # Literacy effects
  literacy_impact = {
    local_cultural_tradition = 0.2
    local_monthly_control = 0.01
  }
  
  # Pop percentage effects
  pop_percentage_impact = {
    local_distance_from_capital_cost_modifier = 0.5
  }
}
```

### Base Game Pop Types
Upper Class: nobles, burghers, clergy
Working Class: peasants, tribesmen
Special: slaves, soldiers

## Character Modding

### File Location
```
in_game/common/character_interactions/my_interactions.txt
```

### Character Interaction Structure
```
my_interaction = {
  message = yes
  is_consort_action = no
  on_own_nation = yes
  price = price:interaction_price
  price_modifier = { ... }
  
  potential = { ... }
  allow = { ... }
  
  select_trigger = {
    looking_for_a = character
    source = actor
    target_flag = recipient
    name = "choose_character"
    column = { data = name }
    visible = { ... }
    enabled = { ... }
  }
  
  effect = {
    scope:actor = {
      set_new_ruler = heir
    }
  }
  
  ai_tick = daily
  ai_tick_frequency = 120
  ai_will_do = { factor = 1 }
}
```

### Common Character Scopes
- `scope:actor` - country initiating action
- `scope:recipient` - character being acted upon
- `root` - current character in iteration

## Trait Modding

### File Location
```
in_game/common/traits/my_traits.txt
```

### Trait Structure
```
my_trait = {
  allow = {
    adm > 33
    NOT = { has_trait = conflicting_trait }
  }
  
  category = ruler                    # ruler, general, admiral, artist, child, religious_figure
  flavor = personality                # personality, education, interests, government_approach
  
  modifier = {
    global_estate_target_satisfaction = tiny_permanent_target_satisfaction
    monthly_towards_free_subjects = societal_value_minor_monthly_move
    peace_offer_fairness = 0.2
    stability_importance_modifier = 0.1
  }
}
```

### Trait Categories
- `ruler` - rulers and heirs
- `general` - army commanders
- `admiral` - naval commanders
- `artist` - court artists
- `child` - children and heirs
- `religious_figure` - religious characters

### Common Trait Modifiers
Military: `military_tactics`, `discipline`, `land_morale_modifier`, `army_initiative`
Diplomacy: `diplomatic_reputation`, `improve_relation_impact`, `peace_offer_fairness`
Government: `country_cabinet_efficiency`, `legislative_efficiency`, `stability_cost`
