# Workshop Mod Patterns and Techniques

Reusable patterns extracted from 29 installed EU5 Workshop mods. These are
proven techniques from real mods, not theoretical - useful as a cookbook when
building new mods.

## Community Mod Framework (CMF) - The Foundation

Many mods depend on CMF (3692202776). It provides:

### Registration Pass Pattern
Mods hook into CMF on_actions to register features:
- `cmf_on_mod_registration` - main entry point
- `_cmf_on_cmm_registration` - menu/settings registration
- `_cmf_on_action_bar_prune` - cleanup phase
- `_cmf_on_cmm_registration_late` - late-stage registration

### Storage Country Pattern
Hidden country `c:CMF` persists state across saves:
- Stores global variables, lists, and maps
- Acts as a "database" for cross-mod communication
- Survives game saves/loads

### Variable Maps for Complex Data
```
variable_map = {
    key = location_key
    value = numeric_value
}
```
Used for: alert systems, settings, per-entity state tracking.

### Scripted GUI System
CMF provides a GUI framework where mods register scripted GUIs that
auto-show/hide based on conditions. Useful for adding custom UI panels.

### Callback System
Mods register callbacks for UI interactions. CMF routes clicks to the
correct mod's handler.

**Takeaway**: If building a mod that needs custom UI, complex state, or
cross-mod compatibility, depend on CMF and use its registration system.

## National Destinies - Complex Crisis Mechanics

The largest gameplay mod (3668193813, 5,753 advances). Key patterns:

### Multi-Phase Situations
```
nd_mandate_crisis = {
    # Phase 1: flavor events, 12-month minimum
    # Phase 2: country releases, acceleration mechanics
    
    # Three resolution paths:
    # - Reform (Phase 1 success)
    # - Reconquest (emperor reclaims 65%+)
    # - New Dynasty (challenger takes 65%+)
    
    # Safety valve: 50-year hard timer
    can_end = {
        OR = {
            var:crisis_resolved >= 1
            var:safety_timer >= 600  # 50 years in months
        }
    }
}
```

### Instance-Safe IO Variables
For repeatable situations, use unique variable names per instance to
prevent "instant-end bug" on repeat occurrences.

### Dynamic Warlord System
Releases historical tags OR dynamic culture-based warlords when no
historical tag matches. Uses International Organization (IO) mechanics
to manage released countries as coalitions.

### Bureaucracy System
Country-specific bureaucracies with:
- Custom advancement trees
- Cabinet actions for management
- Province integration mechanics
- Dynamic cultural flavor

### Syncretic Cultures
Cross-group cultural affiliations that allow mechanical benefits between
culturally similar but different-group cultures.

**Takeaway**: For alt-history crisis mods, use multi-phase situations with
safety timers, variable-based state tracking, and multiple resolution paths.

## Autonomous Diplomats - Queue-Based Automation

Uses a 50-slot queue system for diplomatic actions (3696243603):

### Queue Pattern
```
variable_list = { name = ad_diplomacy_queue }
# Each entry: { target = country, action = type, status = pending }

# Status states: pending, active, cooldown, blocked, completed
```

### Modular Processing
Empowers `cmm_for_each_list_item` to iterate over queues efficiently.
Each action type has its own processing logic.

### Status & Cooldown Management
Tracks granular states per-target to prevent spam and manage resources.
Cooldowns are per-action-type, per-target.

### User Control via Country Interactions
Toggle automation on/off per country through country_interactions UI.

**Takeaway**: For automation mods, use queue-based processing with status
tracking and cooldowns. Country interactions provide clean user control.

## Improved Subject Management - Safe Injection

Uses INJECT to add features to existing subject types (3619130338):

### Subject Type Injection
```
INJECT:vassal = {
    can_attack = { ism_can_attack = yes }
}
INJECT:colonial_nation = {
    can_attack = { ism_can_attack = yes }
}
TRY_INJECT:conquistador = {
    can_attack = { ism_can_attack = yes }
}
```

### Automated War Diplomacy
Scripts handle complex interactions:
- Taking over subject wars
- Returning units based on overlord needs
- Behavioral modifiers to restrict subject actions

### Behavioral Modifiers
Applies `country_modifiers` to subjects to control actions (e.g.,
blocking colonization, restricting diplomacy).

**Takeaway**: For subject/dependency mods, use INJECT on subject types
rather than file overwrites. Apply behavioral modifiers for high-level
control.

## Idea Variation 2 - Action Replacement

Overhauls standard generic actions (3599735023):

### Action Replacement via REPLACE
```
REPLACE:recruit_general = {
    # Custom implementation with idea-based bonuses
    # Procedural character stats using integer_range
}
```

### Procedural Character Stats
```
effect = {
    set_variable = {
        name = stat_value
        value = {
            value = 0
            add = { integer_range = { min = 1 max = 6 } }
            add = { value = idea_bonus }
        }
    }
}
```

### Custom Selection Logic
Specialized `select_trigger` for interactive entity selection (e.g.,
choosing bureaucracies).

**Takeaway**: For deep mechanic overhauls, REPLACE entire generic actions.
Use `integer_range` for procedural generation.

## Additional Buildings - Capital-Only Pattern

Creates buildings that auto-disappear when capital moves (3716305871):

### Capital-Only Buildings
```
my_building = {
    location_potential = { is_capital = yes }
    remove_if = { is_no_longer_capital = yes }
    modifier = { ... }
    capital_country_modifier = { ... }  # Global when in capital
}
```

### Time-Gated Buildings
```
country_potential = { current_year > 1200 }
```

### Event Integration
```
on_built = {
    trigger_event_non_silently = { id = my_flavor.1 }
}
```

### Dual Modifier System
- `modifier` - local effects at building location
- `capital_country_modifier` - global effects when built in capital

**Takeaway**: For unique/unique-style buildings, use `remove_if` for
auto-cleanup, dual modifiers for local+global effects, and `on_built`
for event hooks.

## Dynamic Market Stockpiles - Variable Map Economy

Complex economic system using variable maps (3739393770):

### Variable Maps for Economic Data
```
variable_map = {
    key = goods_type
    value = accumulated_amount
}
```

### Proximity-Based Distribution
Calculate gold share based on weighted proximity sources:
```
proximity_weight = {
    value = 1
    divide = { value = distance_to_market }
}
```

### Monthly Caching
Rebuild caches monthly for players, yearly for AI to balance performance.

### Market Price Integration
Ties into the market system for dynamic pricing based on supply/demand.

**Takeaway**: For economic mods, use variable maps for complex data,
proximity-based calculations, and caching for performance.

## Foreign Investment - Country Interaction Pattern

Stock exchange system with buy/sell mechanics (3757981853):

### Country Interaction Structure
```
sm_buy_agriculture_stake = {
    category = CATEGORY_ECONOMY_ACTIONS
    type = diplomacy
    use_enroute = no  # Instant resolution, no diplomat consumed
    
    potential = {
        scope:actor = { has_reform = government_reform:banking_country }
        scope:recipient ?= {
            NOT = { this = scope:actor }
            sm_agriculture_book_value > 0
        }
    }
    
    select_trigger = {
        looking_for_a = country
        target_flag = recipient
        name = "choose_country"
        column = { data = name }
    }
    
    effect = {
        scope:actor = { add_gold = { value = scope:recipient.sm_agriculture_buy_price multiply = -1 } }
        scope:recipient = {
            add_gold = sm_agriculture_buy_price
            set_variable = { name = sm_agriculture_stake_owner value = scope:actor }
            change_variable = { name = sm_agriculture_stake_pct add = 0.1 }
        }
    }
}
```

### Variable-Based Bookkeeping
Each sector's ownership tracked via variables:
- `sm_agriculture_stake_owner` - who owns the stake
- `sm_agriculture_stake_pct` - percentage owned
- `sm_agriculture_book_value` - sector valuation

### zz_ Prefix Convention
All files prefixed with `zz_` to ensure they load after base game files.

**Takeaway**: For investment/trade mods, use country_interactions with
`use_enroute = no` for instant actions, variable-based bookkeeping, and
`zz_` prefix for load order.

## Colony Automation - Bulk Actions

Batch colonial charter system (3751952498):

### Generic Action with Dynamic Pricing
```
sca_create_colonial_charter_by_area = {
    type = owncountry
    show_in_gui_list = no
    ai_tick = never  # Player-only
    
    price = price:create_colonial_charter
    price_modifier = {
        value = 0
        scope:target = {
            area = {
                every_province_definition_in_area = {
                    limit = { sca_can_place_charter = yes }
                    add = 1
                }
            }
        }
    }
}
```

### Area/Region Iteration
```
area = {
    every_province_definition_in_area = {
        limit = { sca_can_place_charter = yes }
        root = {
            create_colonial_charter = { target = prev }
        }
    }
}
```

### Scripted Effects for Bulk Operations
Separate scripted effects handle the actual work, keeping the action clean.

**Takeaway**: For bulk/batch operations, use generic actions with
`show_in_gui_list = no` and `ai_tick = never`, dynamic pricing via
`price_modifier`, and area/region iteration in scripted effects.

## Revised Ages - Age System Modification

Modifies the age/advance system (3632508634):

### Age Modifications
Changes age definitions, advance trees, and pricing without replace_paths.

### Advance Tree Restructuring
Adds new advances and modifies existing ones via INJECT.

### Building Integration
Adds age-gated buildings that unlock with specific ages.

**Takeaway**: For age/era mods, modify age definitions and use INJECT
to add advances without replacing vanilla content.

## Common Anti-Patterns to Avoid

1. **Direct file overwrites** - use INJECT/REPLACE instead
2. **Missing zz_ prefix** - files must load after targets for INJECT
3. **No namespace in events** - causes ID conflicts
4. **Dynamic values in static modifiers** - use static script values only
5. **Missing UTF-8 BOM** - metadata.json and generated files need it
6. **replace_paths滥用** - breaks compatibility with other mods
7. **No TRY_ prefix** - INJECT errors if target missing
8. **Polling without caching** - impacts performance, cache monthly/yearly
9. **EU4 modifier names in EU5** - `trade_efficiency`, `global_trade_power`, `local_build_cost`, `attrition_losses`, and many similar names are invalid in EU5; always verify against `main_menu/common/modifier_type_definitions/00_modifier_types.txt`
10. **Wrong province/culture keys** - province names, culture groups, and culture keys are different between EU4 and EU5; verify against the live game database
11. **Scoping mistakes in potential/allow blocks** - `location_potential` is location-scoped; `country_potential` is country-scoped; putting a country trigger in a location block will cause a scope mismatch error
12. **Custom databases/files not in mod** - if a custom modifier, unit stat, building field, or database key is referenced, it must exist in the base game or in another loaded mod; otherwise it becomes an instant load error

## Quick Reference: When to Use What

| Need | Pattern | Example Mod |
|---|---|---|
| Custom UI panel | CMF scripted GUI | Glorp UI |
| Complex state tracking | Variable maps/lists | Dynamic Market Stockpiles |
| Automation | Queue-based processing | Autonomous Diplomats |
| Modify existing types | INJECT on subject/building | Improved Subject Management |
| Overhaul a mechanic | REPLACE generic actions | Idea Variation 2 |
| Capital-unique buildings | `remove_if` + `is_capital` | Additional Buildings |
| Investment mechanics | Country interactions + variables | Foreign Investment |
| Bulk operations | Generic actions + area iteration | Colony Automation |
| Multi-phase crises | Situations with safety timers | National Destinies |
| Cross-mod compat | CMF registration system | Community Mod Framework |
