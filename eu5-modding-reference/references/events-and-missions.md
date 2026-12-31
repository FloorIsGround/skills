# Events and Missions

## Event Modding

Events are the primary scripted content type. They present choices or serve as
notifications.

### File Location
All event files go in `events/` (or subfolders) under the appropriate top folder.
```
in_game/events/my_events.txt
in_game/events/DHE/my_flavor.txt    # DHE subfolder
```

### Event Structure
```
namespace = my_events

# Inline scripted trigger (file-local only)
scripted_trigger my_check = {
  stability > 50
}

# Inline scripted effect (file-local only)
scripted_effect my_effect = {
  add_stability = 10
}

my_events.1 = {
  type = country_event
  title = my_events.1.title
  desc = my_events.1.desc
  
  trigger = {
    government_type = government_type:monarchy
    current_year >= 1400
  }
  
  immediate = {
    # Effects that run when event fires (before options shown)
  }
  
  option = {
    name = my_events.1.a
    # Effect when player picks this option
    add_stability = 5
    ai_will_do = { factor = 1 }
  }
  
  option = {
    name = my_events.1.b
    add_treasury = 100
    ai_will_do = { factor = 0.5 }
  }
}
```

### Event Types
- `country_event` - fires for a country, shown in country UI
- `province_event` - fires for a location
- `character_event` - fires for a character

### Namespace
Every event file MUST declare a namespace. Event IDs = `namespace.integer`
(integer > 0, < 10000). Missing namespace = overlap conflicts.

### Event Categories
- **Regular events** - generic, gameplay-related
- **Dynamic Historical Events (DHEs)** - country-specific, plausible alt-history

### Key Fields

| Field | Description |
|---|---|
| `type` | `country_event`, `province_event`, `character_event` |
| `title` | Localization key for event title |
| `desc` | Localization key for description |
| `trigger` | Conditions for event to fire |
| `immediate` | Effects run before options shown |
| `fire_only_once` | `yes` = can only fire once per country |
| `orphan` | `yes` = event is orphaned (no valid target) |
| `hidden` | `yes` = not shown to player |
| `major` | `yes` = major event (larger display) |
| `mean_time_to_happen` | MTTH block for random firing |
| `weight_multiplier` | Dynamic weight for random_on_action lists |
| `outcome` | Outcome description |
| `interface_lock` | Lock UI during event |

### Option Fields

| Field | Description |
|---|---|
| `name` | Localization key |
| `ai_will_do` | AI decision weight |
| `historical` | `yes` = marks historical choice (DHEs) |
| `custom_tooltip` | Custom tooltip text |

### Modifying Base Game Events
REPLACE/INJECT do NOT work for events. Instead:
1. Create new file with `0000_` prefix (loads before base game files)
2. Re-declare the base game namespace
3. Re-define the event with your changes
4. This produces error.log warnings but works correctly

### Event Firing
EU5 1.3.11 uses `trigger_event_non_silently` (or
`trigger_event_silently`) as the event-triggering effect. `country_event = {}`
is not a valid EU5 effect.

```
# Fire immediately in the current country scope
trigger_event_non_silently = my_events.1

# Block form
trigger_event_non_silently = { id = my_events.1 }

# Fire with delay
trigger_event_non_silently = {
  id = my_events.1
  days = 30
}

# Silent delayed event
trigger_event_silently = {
  id = my_events.2
  days = 30
}
```

Hidden events still require valid metadata. Use at least:
```
type = country_event
title = empty_text
desc = empty_text
outcome = neutral
hidden = yes
```
Omitting title/desc leaves parser errors even when `hidden = yes`.

## Mission Modding

Missions are task trees guiding countries through objectives with rewards.

### File Location
```
in_game/common/missions/my_missions.txt
```

### Mission Pack Structure
```
my_mission_pack = {
  icon = mission_icon_name
  repeatable = yes
  player_playstyle = administrative  # or diplomatic, military
  
  visible = {
    game_has_missions_enabled = yes
    has_enabled_mission_trigger = { type = my_mission_pack }
  }
  
  enabled = {
    exists = capital.market
  }
  
  chance = 3600  # AI weight
  
  # Optional: target selection UI
  select_trigger = {
    looking_for_a = market
    target_flag = mission_target_market
    name = "mission_select_market"
  }
  
  on_start = { }
  on_completion = { }
  on_abort = { }
  
  # Mission tasks
  my_task_1 = {
    icon = task_icon
    enabled = { always = yes }
    duration = 365
    on_completion = {
      add_stability = 10
    }
  }
  
  my_task_2 = {
    icon = task_icon
    requires = { my_task_1 }
    enabled = { stability > 50 }
    duration = 0  # instant
    final = yes
    on_completion = {
      add_treasury = 1000
    }
  }
}
```

### Task Fields

| Field | Description |
|---|---|
| `icon` | Icon identifier |
| `requires` | Prerequisite tasks |
| `visible` | When task appears in tree |
| `enabled` | Conditions to complete |
| `bypass` | Conditions to skip task |
| `duration` | Days to complete (0 = instant) |
| `final` | `yes` = completing this ends mission |
| `highlight` | Highlight locations on map |
| `modifier_while_progressing` | Modifiers during duration |
| `on_start` | Effects when task starts |
| `on_completion` | Effects when task completes |
| `on_monthly` | Effects run monthly during task |
| `select_trigger` | Choose target when completing |

### Playstyle Categories
- `administrative` - governance and economy
- `diplomatic` - foreign relations
- `military` - warfare and conquest

### Mission Rewards
Best practice: give rewards in `on_completion` of the `final` task, not
intermediate tasks. Use `modifier_while_progressing` for ongoing benefits.
