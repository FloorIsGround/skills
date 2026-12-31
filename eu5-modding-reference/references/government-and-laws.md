# Government and Laws

## Law Modding

Laws are policies countries can adopt, providing modifiers and affecting gameplay.

### File Location
```
in_game/common/laws/my_laws.txt
```

### Law Structure
```
my_law_group = {
  law_category = administrative         # or military, economic, religious, legal
  law_gov_group = monarchy              # or republic, theocracy, tribe
  
  potential = {                         # When law group appears
    government_type = government_type:monarchy
  }
  
  # Law options within this group
  option_a = {
    unique = yes                        # Only one country can have this
    potential = { tag = c:FRA }         # When option appears
    allow = { current_age = age_5_absolutism }  # Conditions to select
    country_modifier = {                # Modifiers when selected
      monthly_legitimacy = 0.05
      stability_investment = small_stability_investment
    }
    estate_preferences = {              # Which estates prefer this
      clergy_estate
      nobles_estate
    }
    years = 2                           # Cooldown before changing
  }
  
  option_b = {
    potential = { always = yes }
    allow = { always = yes }
    country_modifier = {
      monthly_prestige = 0.02
    }
    estate_preferences = { burghers_estate }
    years = 1
  }
}
```

### Law Categories
- `administrative` - government and bureaucracy
- `military` - military organization and levies
- `economic` - trade and taxation
- `religious` - religious policies
- `legal` - legal systems

### Government Groups
- `monarchy` - monarchical governments
- `republic` - republican governments
- `theocracy` - religious governments
- `tribe` - tribal governments

### Key Attributes

| Attribute | Description |
|---|---|
| `law_category` | UI category |
| `law_gov_group` | Government type restriction |
| `unique` | `yes` = only one country can select |
| `years` | Cooldown years before changing |
| `estate_preferences` | Estates that favor this option |
| `country_modifier` | Modifiers applied when active |

### Estate Preferences
```
estate_preferences = {
  crown_estate
  nobles_estate
  clergy_estate
  burghers_estate
  peasants_estate
}
```

## Estate Modding

Estates represent power groups within a country.

### File Location
```
in_game/common/estates/my_estates.txt
```

### Estate Structure
```
my_estate = {
  color = estate_color
  power_per_pop = 25                   # Power gained per pop
  tax_per_pop = 150                    # Tax income per pop
  rival = -0.01                        # Rivalry with other estates
  alliance = 0.01                      # Alliance with other estates
  
  # Character spawning
  characters_have_dynasty = always     # always, sometimes, never
  can_spawn_random_characters = yes
  can_generate_mercenary_leaders = yes
  
  # Ruler estate specific
  ruler = yes
  priority_for_dynasty_head = yes
  bank = yes                           # Can loan money
  
  # Satisfaction modifiers (satisfaction * modifier)
  satisfaction = {
    counter_espionage = 0.2
    monthly_prestige = 0.2
  }
  
  # High power modifiers (when power > threshold)
  high_power = {
    nobles_estate_max_tax = -0.5
    levy_combat_efficiency_modifier = 1.0
  }
  
  # Low power modifiers (when power < threshold)
  low_power = {
    nobles_estate_max_tax = 0.5
  }
  
  # Power-scaled modifiers
  power = {
    parliament_base_support = 0.5
    trade_income = 1.0
  }
  
  # Opinion calculations
  opinion = {
    add = {
      desc = "ESTATE_OPINION_BASE"
      value = "opinion(scope:target)"
      multiply = 0.05
    }
  }
}
```

### Base Game Estates
- `crown_estate` - the ruler's estate
- `nobles_estate` - landed aristocracy
- `clergy_estate` - religious leaders
- `burghers_estate` - merchant class
- `peasants_estate` - common folk
- `tribes_estate` - tribal groups (conditional)
- `dhimmi_estate` - non-Muslim subjects (conditional)
- `cossacks_estate` - Cossack groups (conditional)

## Country Definitions

### File Location
```
in_game/setup/countries/my_countries.txt
```

### Country Structure
```
TAG = {
  color = map_COLOR_KEY
  color2 = rgb { R G B }
  culture_definition = culture_key
  religion_definition = religion_key
}
```

### Country Setup (Starting History)
```
main_menu/setup/start/00_countries.txt
```
```
countries = {
  countries = {
    TAG = {
      own_control_core = { location1 location2 }
      our_cores_conquered_by_others = { location3 }
      capital = location1
      include = "template_name"
      country_rank = rank_kingdom     # rank_county, rank_duchy, rank_kingdom, rank_empire
      government = {
        ruler = character_key
        ruler_term = {
          character = character_key
          start_date = 1336.1.1
          regnal_number = 1
        }
      }
      starting_technology = 3         # Starting tech level
      research_preferences = { ... }  # AI research priorities
    }
  }
}
```

### Country Rank
- `rank_county` - smallest
- `rank_duchy`
- `rank_kingdom`
- `rank_empire` - largest

### Government Types
Government type is set in setup and determines available laws, estates, and
mechanics. Types include:
- `government_type:monarchy`
- `government_type:republic`
- `government_type:theocracy`
- `government_type:tribe`
