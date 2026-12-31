# Worldpack Microworld Designs: Concrete Setup Patterns

Use a declarative world configuration to build multiple controlled evaluation scenarios on one deterministic simulator.

## The attribution contract (make it operational, not aspirational)

Design rule that makes single-model longitudinal studies clean:

- Exactly ONE LLM-controlled role per run ("focal agent").
- Every other actor is a deterministic, keyed-RNG, fixed-policy counterpart
  (pure function of committed state, no shared global RNG stream).
- The simulation core is deterministic: replaying (seed + command log) must
  reproduce the identical world hash. The LLM is then the ONLY nondeterminism,
  so every world-state divergence, hash change, and relationship shift is
  attributable to the model.
- Run artifact = (worldpack, seed family, command log, agent outputs).
- The agent loop lives OUTSIDE the authoritative core (it consumes snapshots,
  submits commands at the phase-0 command queue, paces via a tick_observer
  hook). LLM latency must never enter the deterministic path.

## Worldpack pattern: worlds are DATA, not forks

All world designs are configurations over one core; nothing in the tick engine,
RNG, hashing, snapshots, or phase scheduler changes between worlds.

```text
worldpack (declarative config, e.g. JSON)
  dimensions        entity counts / actors per world
  systems           enabled slice IDs + parameters (economy on/off, politics on/off, ...)
  cadence           schedule table (daily / weekly / monthly / yearly per system)
  scenario          baseworld presets, scripted event timeline, pressure dial
  focal_role        role prompt, order vocabulary, briefing digest schema
  counterparts      policy archetype assignments (deterministic functions)
  observability     agent digest level, noise/intel settings, ground-truth separation
  interventions     crisis catalog, fork points, termination rules
```

Agent-facing interface is ONE coherent phase loop across all worlds:
`BRIEFING -> DELIBERATE -> ORDER -> RESOLVE -> REFLECT (diary)`.
Only the order vocabulary, briefing digest, and diary schema change per world.

## Observability taxonomy

1. **Authoritative** - hash-included state arrays (ground truth).
2. **Trajectory** - command log, diary, plan revisions, relationship history,
   agent-visible digests, per-tick hashes, full LLM interaction log.
3. **Derived worldprint features** - decision distribution, commitment
   persistence (promise -> action ledger), risk index, cooperation index,
   belief-vs-truth divergence curve (intel worlds), adaptation rate, gaming
   score (how much the agent exploits shallow mechanics).

Separate ground truth from agent belief in the schema (agent never sees the
truth store; intel reports are generated from truth + noise + deception by
fixed-policy systems).

## Scenario grammar notation

Compact, composable grammar per world, e.g.:

```text
scenario ::= baseworld x seed x pressure
baseworld ::= 'peace' | 'recession' | 'postwar' | 'border-dispute'
pressure  ::= crisis events per in-game decade in {1, 3, 6}
seed      ::= worldpack seed (world gen) ++ run seed (scripted draws)
```

Assay worlds use `assay ::= probe x difficulty x seed` with probes like
gather | plan | contingency | disconfirm | promise | risk | conserve.

## Scenario design

Start with short diagnostic scenarios. Vary one factor, such as resource pressure, observation noise, or counterpart policy, across paired seed families. Freeze the rules, scoring, and intervention triggers before inspecting outcomes. Check that the agent can affect the outcome and that fixed policies and scripted crises do not determine it in advance.
