# Performance patterns for entity-behaviour mods

Measured on Beeings (MC 1.21.11, 200–1000 bees, dedicated server, quiet machine):

- With per-bee tick mixins, the mod took about 15.5% of the server thread and added +1 to +6.3 ms
  MSPT over vanilla.
- With the player-centred scheduler below, it took about 1% of the server thread, and the
  +0.05 to +0.68 ms MSPT over vanilla was within noise.

## Player-centred scheduler

```
END_WORLD_TICK(world):
  tokens = min(cap, tokens + repliesPerSecond / 20)        // accrue once per server tick
  for player in world.players:
    if floorMod(now + player.id, SWEEP_INTERVAL) == 0:      // stagger players across ticks
      sweep(player)                                          // typed queries, grid, observations
  dispatch()                                                 // spend tokens on best candidates
```

- **Sweep** every 10 ticks per player. Use one typed query for the target entities
  (`world.getEntitiesByClass(BeeEntity.class, box(playerRange + 8), ...)`) and one for other
  living entities. Bucket the results in a `SpatialGrid` keyed by `ChunkSectionPos.asLong`
  (a `Long2ObjectOpenHashMap`), then answer "anything within r?" with an early-exit visit
  instead of re-querying the world for each entity.
- **Priority** is `priority * 1000 - distance + quietSeconds * 0.25`. Urgent events (got hurt)
  always win; among equals, the closest and longest-quiet entity goes first.
- **Budget**: a token bucket in replies per second. The default is "auto", derived from the
  expensive resource (a 12M model gives 6/s; a 1M or stub model gives 20/s), with config bounds.
- **Per-player cap**: at most N visible effects or bubbles per player. Exempt priority-3 events.
- **Per-entity ambient cooldown**: 25 s plus up to 50% jitter, staggered from spawn so a herd
  doesn't fire together.
- **Stagger first contact**: start new entity state with a random fraction of the cooldown
  already elapsed.

## State and edges

- Keep per-entity state in a map keyed by entity UUID or ID. Prune it when the entity unloads
  or goes unseen for a lifetime (180 ticks), so it can't grow without limit.
- Detect events as **edges** (rain started, night fell, a flower appeared), not levels, so a
  condition fires once rather than every sweep.
- For social events, use pair cooldowns keyed by the ordered pair of IDs (1200 ticks), plus
  crowd/lonely thresholds that require the condition to persist (lonely = 400 ticks alone).
- Contagion such as mood spread needs a low chance (0.2), a short echo window (600 ticks), a
  small radius and a bounded fan-out (8). It must never spread hostile states.

## Async work

- Run work on a bounded executor (a queue limit, not an unbounded pool). `submit` records what
  the world looked like; `finish` runs on the server thread and revalidates before applying.
- Drop a result instead of applying a stale one. "The bee is angry now but the reply is calm"
  means drop it.

## Config

- Bound every number (for example `playerRange` 4–128). Use "0 = auto" for budgets, and keep a
  master `enabled` switch that also disables networking.
