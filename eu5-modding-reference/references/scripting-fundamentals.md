# Scripting Fundamentals

EU5 uses the Clausewitz scripting language. All script runs within scopes.

## Scopes

A scope is the context for triggers and effects. Most effects/triggers require
a specific scope to function.

### Base Scopes
- `root` - the base scope set by the scripted element (e.g., country for
  country events, location for location effects)
- `scope:name` - saved event targets referenced by name

### Common Scope Types
- `country` - a nation (identified by TAG)
- `character` - a ruler, heir, noble, etc.
- `location` - a province/settlement
- `unit` - a military unit
- `pop` - a population group
- `religion` - a religious group or faith
- `culture` - a culture or culture group
- `market` - a trade market
- `estate` - an estate within a country
- `war` - an ongoing war
- `disease` - a disease instance
- `situation` - a situation instance
- `international_organization` - an IO

### Scopeless/Global
Some triggers/effects work in any scope - noted as "none" in reference tables.

## Triggers

Triggers check game state conditions. They return true/false.

```
# Simple trigger
government_type = government_type:monarchy

# Compound trigger
AND = {
  exists = c:FRA
  current_year >= 1400
  stability > 50
}

# OR block
OR = {
  tag = c:FRA
  tag = c:ENG
}

# NOT block
NOT = {
  has_trait = cruel
}

# Comparison operators
>=  greater than or equal
<=  less than or equal
>   greater than
<   less than
=   equals (often omitted in single-value checks)
```

### Trigger Iterators
Iterate through collections of scopes:
- `any_country = { ... }` - true if ANY country matches
- `every_country = { ... }` - execute effects on ALL matching countries
- `random_country = { ... }` - pick ONE random matching country
- `all_countries = { ... }` - true if ALL countries match

Available iterators: `any_country`, `every_country`, `random_country`,
`any_character`, `every_character`, `random_character`, `any_location`,
`every_location`, `random_location`, `any_unit`, `every_unit`, `random_unit`,
`any_pop`, `every_pop`, `random_pop`, etc.

## Effects

Effects change game state. They execute within a scope.

```
# Simple effect
add_stability = 10

# Conditional effect
if = {
  limit = { government_type = government_type:monarchy }
  add_legitimacy = 20
}

# Set variable
set_variable = {
  name = my_variable
  value = 50
}

# Modify variable
change_variable = {
  name = my_variable
  add = 10
}

# Fire event
country_event = { id = my_events.1 }
```

### Effect Iterators
- `every_country = { <effects> }` - apply effects to all matching
- `random_country = { <effects> }` - apply effects to one random match

### Multiple Random
```
random_list = {
  11 = { }               # 11/12 chance: nothing
  1 = { fire_event = yes } # 1/12 chance: fire event
}
```

## Scope Links (Event Targets)

Scope links navigate between scopes or access game values.

```
# Navigate to capital
capital_scope = { ... }

# Access owner
owner = { ... }

# Access from location to country
owner ?= { ... }  # ?= checks existence first

# Saved scope (event target)
scope:my_target = { ... }

# Country reference
c:FRA = { ... }

# Government type
government_type:monarchy

# Character reference
char:some_character_id = { ... }
```

### The ?= Operator
Checks if the scope exists before accessing it. Prevents errors on null scopes:
```
owner ?= {
  exists = yes
}
```

## Variables

Variables store values on scopes. They persist across saves.

```
# Set
set_variable = {
  name = counter
  value = 0
}

# Get
var:counter

# Modify
change_variable = {
  name = counter
  add = 1
}

# Conditional set
set_variable = {
  name = flag_name
  value = yes  # boolean
}

# Remove
remove_variable = name
```

Variables can be set on any scope that supports them: countries, characters,
locations, situations, etc.

## On Actions

On actions are hooks that fire effects at specific game moments.

```
on_monthly_country = {
  events = {
    my_monthly_event.1
  }
  random_events = {
    chance_to_happen = 25
    my_random_event.1
    my_random_event.2
  }
}
```

### Common On Actions
- `on_monthly_country` - monthly per country
- `on_yearly_country` - yearly per country
- `on_war_started` - when war begins
- `on_war_ended` - when war ends
- `on_ruler_changed` - new ruler
- `on_character_died` - character death
- `on_location_owner_changed` - province changes hands

### On Action Structure
```
on_action_name = {
  trigger = { ... }           # Optional filter
  events = { event_id.1 }     # Always-fire events
  random_events = {           # Weighted random pick
    chance_to_happen = 25
    chance_of_no_event = { value = 0 }
    event_id.2
    event_id.3
  }
  weight_multiplier = { ... } # Adjust weight in random_on_action lists
}
```

### Delays
```
events = {
  event_id.1
  delay = { days = 365 }
  event_id.2
  delay = { months = { 6 12 } }  # random range
  event_id.3
}
```

## Scripted Triggers and Effects

Reusable blocks defined in files under `common/scripted_triggers/` and
`common/scripted_effects/`.

```
# In common/scripted_effects/my_effects.txt
my_custom_effect = {
  add_stability = 10
  add_treasury = 500
}

# In events, use it:
effect = {
  my_custom_effect = yes
}
```

### Inline Scripted Triggers/Effects
Event files can define file-local triggers/effects:
```
namespace = my_events

scripted_trigger my_check = {
  stability > 50
  government_type = government_type:monarchy
}

my_events.1 = {
  type = country_event
  trigger = {
    my_check = yes
  }
  ...
}
```

**Cannot overlap** with global scripted trigger/effect names.

## Script Values

Script values are named numeric expressions used for dynamic calculations.

```
# In common/script_values/my_values.txt
my_value = 0.2

complex_value = {
  value = 1
  add = { value = legitimacy }
  divide = { value = 100 }
  multiply = { value = war_exhaustion }
}
```

Used in modifiers, triggers, effects, and anywhere a numeric value is expected.

## Macros

Macros are shorthand for common patterns. They expand at load time.

## Mean Time to Happen (MTTH)

Controls how often events fire based on conditions:
```
mean_time_to_happen = {
  months = 120
  modifier = {
    factor = 0.5
    stability > 75
  }
  modifier = {
    factor = 2.0
    war_with = c:FRA
  }
}
```
