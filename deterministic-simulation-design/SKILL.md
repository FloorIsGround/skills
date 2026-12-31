---
name: deterministic-simulation-design
description: "Deterministic parallel sims: DOD state, keyed RNG, barriers."
version: 1.0.0
author: FloorIsGround
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [simulation, data-oriented-design, determinism, parallelism, free-threading]
    category: software-development
---

# Deterministic Simulation Design Skill

Design and audit deterministic, data-oriented, parallel simulation engines: dense
NumPy structure-of-arrays state, keyed stateless RNG, logical partitions, worker-slice
contracts, barrier taxonomy, canonical hashing/snapshots, and safe agentic (LLM)
integration. The methodology is the same whether the target is a nation simulator,
economy sim, or any bulk-synchronous deterministic engine.

## When to Use

- Designing or auditing a deterministic simulation foundation (state layout, RNG,
  partition math, hashing, snapshots).
- Locking down the **worker-slice contract** — the rules that let N workers evaluate
  in parallel while single-worker and multi-worker runs produce identical results.
- Adding new systems/stores to an existing DOD simulation (goods, factions, routes,
  commitments) without breaking determinism or parallelism.
- Wiring an LLM/agentic layer into a fast deterministic engine without letting model
  calls enter the hot loop.
- Writing design docs an orchestrator/subagent will later implement.

## Prerequisites

- The engine's determinism claims are verified by RUNNING the test suite, not by
  reading docs (see Verification).
- Free-threaded CPython (3.14t) and GIL builds are both first-class targets in this
  class of project — the worker contract must hold under both.

## Quick Reference

- **Keyed RNG is the keystone.** Every draw = pure function of
  `(seed, tick, system_id, entity_id, draw_index)`. No global stream, no completion-order
  dependence. Rejection-sampled bounded draws retry at per-entity draw indices.
- **Logical partitions are canonical.** Fixed count (e.g. 64), `logical_slices(count, 64)`
  is a pure function of entity count; execution groups are contiguous ranges of partition
  IDs; a worker's entity slice is the union of its partitions' slices.
- **Disjoint writes or partition-local buffers, nothing else.** Workers write only their
  entity slice and only their own `(partition, shared_id)` buffer rows. Exact integer
  reductions (`np.add.at`, never `np.bincount` float64) reduced in ascending partition order.
- **Barrier taxonomy:** numeric commit barrier → reduction barrier → structural barrier
  (ONLY place for create/delete/resize/ownership change) → decision barrier (agentic epochs).
- **One parallelism owner per phase.** No nested thread pools; set
  `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` when the sim owns the threads.
- **Store registry beats manual checklists.** Every new store hand-wired into state.py +
  hashing.py + snapshot.py + docs + tests is a bug farm; a declarative registry driving
  all five is the highest-leverage refactor before the agentic layer grows stores.

## Procedure

### 1. Audit the foundation before extending it
1. Read ALL source (not just docs) — state stores, execution/partition layer, RNG,
   hashing, snapshot, simulation loop.
2. Run the full verification suite in both runtimes and confirm cross-runtime hash
   equality (see Verification). Never trust "it's deterministic" without the run.
3. Map the implicit contract: how slices are computed, what each worker writes, how
   reductions are ordered, what is frozen vs derived vs structural.
4. Rank risks by **growth-hazard**, not current behavior. Typical finds: manual store
   registration in 4+ files, phase graph that exists only in prose, hardcoded aggregate
   buffers shaped `(partitions, countries)` that don't generalize to markets/factions,
   safety divisors computed once per `advance()` going stale after structural change,
   hashing that only accepts 1-D arrays.

### 2. Design the worker-slice contract
Lock these rules in a contract doc before any new system lands:
1. Fixed logical partitions, pure function of entity count, contiguous, non-overlapping,
   worker-count-independent.
2. Execution groups = contiguous partition-ID ranges; per-worker entity slice = union
   of owned partitions.
3. Results collected in ascending partition-ID order; completion order never matters.
4. Every entity domain (regions, routes, countries, factions) gets its own partition math.
5. A phase is a **parallel map** over one entity domain: each entity's output depends
   only on its own inputs plus committed state from prior barriers.
6. Phases may fuse iff same entity domain and no cross-entity reads of in-wave output.
7. Phases may run concurrently iff write-influences are disjoint (region wave ∥ route
   wave when they write different stores).
8. Cross-domain coupling happens only at barriers: scatter into `(partition, shared_coord)`
   buffers → canonical reduce → broadcast.
9. Each phase declares: entity domain, read set (committed stores only), write set,
   cadence, `system_id`, draw-index range. Scheduler checks rules 5–7 from declarations.
10. Serial work may scale with a small bounded domain, never with the largest entity
    domain. A sequential pass over 3 countries is fine; over 100k regions is a violation.

### 3. Freeze the barrier and command semantics
- Commands (agentic input) apply serially at phase 0 in canonical order
  `(effective_tick, phase_priority, issuer_actor_id, command_sequence_id)`.
- v1 restricts `effective_tick` to the next phase-0 boundary so the command queue never
  crosses checkpoints (keeps it out of snapshots/hash).
- Structural divisors (e.g. `country_region_count` used as int64 overflow limits) must
  be recomputed at every structural barrier, never assumed stable across a multi-day call.

### 4. Design the agentic layer as barriers, not callbacks
- Decision epochs are barriers in the tick loop: advance N ticks → decision barrier →
  build observation from committed state → external model call → validate typed commands
  → apply at next phase 0. **No model call ever happens inside a wave.**
- Truth / belief / declaration / message are separate artifacts; language never mutates
  authoritative state; typed payloads always accompany free text.
- Checkpoint only at clean pre-decision boundaries when no command is pending.

## Pitfalls

- **Manual store registration** — a new store wired into only 3 of 4 places silently
  changes the hash contract. Use a registry or at minimum a checklist test that asserts
  hash coverage equals declared schema.
- **1-D-only hashing** — a hasher that rejects `ndim != 1` breaks the first
  `region × good` matrix. Generalize to N-D with declared shapes in the manifest.
- **Stale safety divisors** — overflow-guard arrays computed once per `advance()` are
  invalidated by any structural/ownership change. Recompute at structural barriers.
- **`np.bincount` for authoritative sums** — float64 weighted accumulator; use
  `np.add.at` with int64 or explicit fixed-order reduction.
- **`np.add.at` into a buffer row owned by another group** — each buffer row must belong
  to exactly one execution group; group the partition loop by owned range.
- **Hash that includes derived/recomputable state** — hash authoritative arrays only;
  derived aggregates are verified by recomputation, not stored in the manifest.
- **Accepting "intentional design" without checking** — before "fixing" an apparent gap,
  check whether the isolation IS the design (frozen ownership, derived treasury, no remote).
- **Model calls or JSON parsing inside hot phases** — always external to `advance()`.

## Verification

- **Cross-runtime hash equality is the core gate:** same seed + commands must produce
  the identical canonical hash under GIL (workers=1) and free-threaded (workers=16).
  A `verify.sh` that runs both and diffs the hash is the pattern.
- Every new slice ships: worker/partition-count hash-equality tests, snapshot round-trip,
  mutation-sensitivity hash test, and for hot paths: scaling curve + barrier-share
  measurement + phase-level timing before/after.
- `verify=True` validation runs at barriers only; hash/snapshot cadence stays configurable
  and excluded from tick benchmarks.

## References

- `references/worker-slice-contract.md` — the concrete contract rules and audit findings
  from a deterministic nation-simulation design pass (store registry, phase graph, decision forks).
- `references/parallel-determinism-research.md` — Core ECS (OOPSLA 2025) determinism
  theorems, AgentSociety / OASIS scale-simulator lessons, and how they map to design rules.
