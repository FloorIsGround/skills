# Economy and Buildings

## Building Modding

Buildings are the economic foundation. Each building employs pops and provides
modifiers to locations.

### File Location
```
in_game/common/building_types/my_buildings.txt
```

### Building Structure
```
my_building = {
  # Basic
  pop_type = nobles                    # Pop type employed
  employment_size = noble_cultural_employment  # Number of pops or script value
  category = cultural_category         # Building category for UI
  max_levels = 3                       # Maximum building level
  
  # Where it can be built
  town = yes
  city = yes
  expensive = yes                      # Costs more
  build_time = cultural_building_time  # Script value for build time
  
  # Obsolescence
  obsolete = old_building_key          # Makes another building obsolete
  
  # Conditions
  country_potential = {                # When building appears in build menu
    government_type = government_type:monarchy
  }
  allow = {                            # When building can be constructed
    has_building = prerequisite_building
  }
  
  # Modifiers (applied to location)
  modifier = {
    local_cultural_tradition = 0.33
    local_cultural_influence = 0.33
    local_crown_estate_power = 0.25
  }
  
  # Production methods
  possible_production_methods = {
    capital_building_maintenance
  }
  
  # Tags
  custom_tags = { unique_palace }
  is_foreign = no                      # Cannot be built by foreigners
  construction_demand = capital_building_construction
}
```

### Building Categories
Buildings are grouped into categories for UI organization. Categories are
defined in `common/building_categories/`.

### Building Setup
Starting buildings are placed in location setup:
```
location_name = {
  building = {
    type = farmland
    level = 2
  }
}
```

## Production Methods

Production methods define how buildings operate and what they produce.

```
my_production_method = {
  # Potential and allow
  potential = {
    has_building = my_building
  }
  allow = {
    level >= 2
  }
  
  # Maintenance costs
  maintenance_cost = {
    gold = 10
    labor = 5
  }
  
  # Production output
  production = {
    output_good = grain
    output_amount = 10
  }
  
  # Employment
  employment = {
    pop_type = peasants
    amount = 2
  }
}
```

## Employment System

Defines how many pops a building employs and how that scales.

```
my_employment = {
  base = 100                           # Base employment
  scale = {
    value = 1
    add = {
      value = building_level
      multiply = 50
    }
  }
}
```

## Goods Modding

Goods are tradeable resources produced by locations.

### File Location
```
in_game/common/goods/my_goods.txt
```

### Good Type Structure
```
copper = {
  method = mining                      # gathering type for raw materials
  category = raw_material              # or "produced"
  color = goods_copper                 # map color
  default_market_price = 3             # base price
  transport_cost = 2                   # trade transport cost
  
  # Food value
  food = 1                             # food units per unit
  
  # Pop demands (which pops consume this)
  pop_demands = {
    peasants = { amount = 0.1 }
    nobles = { amount = 0.05 }
  }
  
  # AI importance
  ai_importance = 1.0
  
  # Modifier types this good can affect
  modifier_types = {
    local_tax_modifier
    local_production_efficiency
  }
}
```

### Gathering Types (Raw Materials)
- `mining`
- `farming`
- `hunting`
- `gathering`
- `forestry`

### Hardcoded Goods
Some goods have special behavior (e.g., `slaves`). Check the wiki before
creating goods that might conflict.

### Good Demands
Defines how much of each good pops consume:
```
my_demand = {
  pop_type = peasants
  good = grain
  amount = 0.5
  scale = {
    value = 1
    add = { value = pop_size }
  }
}
```

### Starting Good Setup
Initial good production is set in location setup under the `goods` block.

## Market System

Markets connect locations for trade. Key concepts:
- Locations belong to markets
- Markets have trade routes connecting them
- Goods flow between markets based on supply/demand
- Market access determines trade efficiency

Market setup is in `main_menu/setup/start/` under the market manager.

## Script Values for Economy

Common economic script values:
```
cultural_building_time = 365
capital_building_construction = {
  value = 100
  multiply = building_level
}
noble_cultural_employment = 200
```
