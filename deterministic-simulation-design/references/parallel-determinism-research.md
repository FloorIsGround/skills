# Research backing for deterministic parallel simulation design

Condensed from the Aug 2026 design pass. Three sources anchor the worker-slice
contract and the agentic-layer design.

## Core ECS — formal determinism result (primary anchor)

Redmond, Castello, Calderón Trilla, Kuper. *Exploring the Theory and Practice of
Concurrency in the Entity-Component-System Pattern.* OOPSLA 2025 / arXiv:2508.15264.
First formal model of ECS ("Core ECS") with a denotational semantics; proves which
concurrent ECS programs are deterministic under scheduler non-determinism.

Key results (paraphrased):

- **Theorem 4.5:** schedule safety implies schedule determinism — a schedule whose
  concurrent mutations all commute is deterministic.
- **Theorem 4.7, case 3:** a system run concurrently over entities (`conc(s)`) is safe
  iff every pair of matched entities has disjoint influence — i.e. the system is a
  **parallel map** over its entity domain. This is what `process_region_group` does.
- **Theorem 4.7, case 4 / Corollary 4.8:** two sub-schedules may run concurrently iff
  both are safe AND their write-influences are disjoint — regardless of entity overlap.
  This is the rule for running region-wave ∥ faction-wave on different stores.
- **Corollary 4.9:** a system with a singleton query vector whose components don't
  reference the entity type is deterministic under self-concurrency — "a parallel map!"
- **Structural changes must be deferred:** entity create/delete and component attach/
  detach are applied sequentially after the system completes (Bevy's Commands /
  ParallelCommands pattern). Matches the "structural barrier only" rule.
- **Survey finding:** real frameworks (Bevy, Unity DOTS, etc.) globally forbid
  concurrent writes to the same component store even at disjoint entities, leaving
  deterministic concurrency unexploited. NumPy disjoint-slice writes (same store,
  disjoint memory) are MORE permissive than Bevy while staying deterministic — a strong
  argument to keep the current model rather than adopt an ECS framework.

Application: every phase = parallel map over one domain (Cor 4.9); concurrent phases
need disjoint write-influences (Cor 4.8); structural mutation only at sequential barriers.

## AgentSociety — environment/agent separation at scale

arXiv:2502.08691. 10k+ LLM-driven agents, 5M interactions. Architecture: realistic
rule-based societal environment engine + sparse LLM agents + large-scale simulation
engine. Interventions (polarization, message spread, UBI, shocks, sustainability) are
first-class experimental objects. Lesson for agentic sims: the numeric environment
engine is fast and rule-based; LLM agents are sparse callers; the engine never blocks
on model latency. Structurally identical to the nation-sim plan (engine owns dynamics,
focal model acts sparsely, shocks are scenario data).

## OASIS — million-agent social substrate

arXiv:2411.11581. 1M agents on social-media substrate; dynamically updated environment
(social network + post info), diverse action spaces (follow, comment), recommendation
systems. Lessons: (a) dynamic graph/environment state (their social network = your
routes/factions) updates as discrete environment steps, never inside agent writes;
(b) scale comes from batching LLM calls asynchronously while the environment ticks
deterministically — no model call blocks or mutates the engine mid-step; (c) group-scale
phenomena (polarization, herding) are the research payoff, matching the "worldprint" idea.

## MASS — protocolization for reproducibility

MDPI 2025 (AI 7(8):279). Argues LLM-ABMs need explicit protocols for agent-environment
interaction and reproducibility. Supports the typed-command / observation-hash /
checkpoint design already in the repo.

## Synthesized agentic-layer best practice

Decision epochs are **barriers in the tick loop**, never mid-wave interrupts: advance N
ticks → decision barrier → build observation from committed state → external model call →
validate typed commands → apply at next phase 0. This keeps the worker-slice contract
untouched by the LLM. The repo's own RESEARCH_SYNTHESIS.md already covers the
evaluation-design landscape (Concordia, SOTOPIA, Melting Pot, MACHIAVELLI, Generative
Agents, Voyager, AgentBench, Inspect, CheckList, microworlds); these three sources fill
the parallel-execution and scale-architecture gaps.
