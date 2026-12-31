# Worker-slice contract and audit — nation-simulation design pass (Aug 2026)

Source session: deep audit of `<sim-repo>/`
plus design of the worker-slice contract for its agentic world package
(`docs/agentic_world/`). Repo has no remote; user authorizes committing freely.
Runtime targets: CPython 3.14 (GIL) and 3.14t (free-threaded), NumPy SoA,
`uv` envs `.venv-gil` / `.venv-ft`.

## What the foundation actually does (verified)

- `src/nation_sim/execution.py` — `logical_slices(entity_count, 64)` pure function;
  `PartitionRunner` maps `min(workers, 64)` execution groups onto contiguous ranges of
  partition IDs; results collected in partition-ID order via indexed futures, never
  completion order.
- `src/nation_sim/systems.py` — `process_region_group` fuses events→economy→demographics
  →happiness/tax per region (legal: all region-local, no cross-region reads); writes only
  its region slice and only buffer rows `[partition_slice.start, partition_slice.stop)`;
  exact int64 `np.add.at` reductions (explicitly avoids `np.bincount` float64).
- `src/nation_sim/rng.py` — keyed splitmix64, `(seed, tick, system_id, entity_id,
  draw_index)`; rejection-sampled bounded draws retry at per-entity draw indices.
- `src/nation_sim/hashing.py` — canonical manifest + arrays in schema order, LE bytes,
  SHA-256. **1-D only** (`_normalize_array_to_le_bytes` raises on ndim != 1).
- `src/nation_sim/snapshot.py` — atomic NPZ (temp + fsync + os.replace), pickle-free,
  rejects extra keys, validates schema/ruleset/dtypes on load.
- `src/nation_sim/simulation.py` — `advance()`: one fused wave per tick, then
  `commit_country_aggregates`, then `tick += 1`. `country_region_count` overflow-guard
  divisor computed ONCE per advance() — documented safe only because ownership is
  structurally immutable in ruleset v1.
- Verification: `scripts/verify.sh` — both runtimes must produce identical canonical
  hash. Baseline at time of audit: 238 passed / 3 skipped each runtime, hash
  `3b2a483f…`, ruff clean.

## Audit findings (ranked by growth-hazard)

1. **Store registration is manual in 4+ places** (state.py, hashing.py schema-order
   list, snapshot.py key+dtype lists, docs, tests). Forget one → silent hash-contract
   change. Fix: declarative store registry driving all of them.
2. **Phase graph exists only in prose** (PHASE_GRAPH.md, DEPTH_AND_PARALLELISM.md A–K).
   Code is one fused wave; fusion legality (same domain, no cross-entity reads) is a
   convention, not enforced.
3. **Aggregate buffers hardcoded to 6 country fields** shaped `(partitions, countries)`;
   markets need `(partition, market, good)`, factions `(partition, faction)`, routes
   `(partition, route)`.
4. **Stale safety divisors** — `country_region_count` per `advance()` breaks the moment
   any structural/ownership change exists. Recompute at structural barriers.
5. **System-ID / draw-index ownership by convention** — `SYSTEM_ID_*` constants exist
   but nothing prevents overlap. Registry fixes.
6. **Hash is 1-D only** — first `region × good` matrix breaks it.

## The locked contract shape (as proposed)

- 64 fixed logical partitions per entity domain; contiguous non-overlapping slices.
- Execution groups = contiguous partition-ID ranges; per-worker slice = union of owned
  partitions.
- Phase = parallel map over ONE entity domain; reads only committed state + own inputs.
- Fuse phases iff same domain + no cross-entity in-wave reads; run concurrently iff
  disjoint write-influences (Core ECS Cor 4.8).
- Cross-domain coupling only at barriers: scatter `(partition, shared_coord)` → canonical
  reduce → broadcast.
- Every phase declares: domain, read set, write set, cadence, system_id, draw-index range.
- Barrier taxonomy: numeric commit → reduction → structural (ONLY mutation point) →
  decision (agentic epochs).
- Command gate: serial phase 0, canonical order
  `(effective_tick, phase_priority, issuer_actor_id, command_sequence_id)`; v1 restricts
  `effective_tick` to next phase-0 (keeps queue out of snapshots/hash).
- Serial work bounded by small domain only (3 countries fine; 100k regions is a violation).
- Forbidden: shared RNG by completion order, unordered float reductions, mid-wave resize,
  one-future-per-entity, listener-style recursive mutation, LLM inside advance().

## Open decision forks (user to decide)

1. Store registry now (touches state/hash/snapshot in one refactor) vs documented
   checklist now.
2. Phase-scheduler abstraction now vs fused single-wave + hand-sequenced phases.
   Fiscal-Crisis slice (IMPLEMENTATION_PLAN phase 2) can ship without a scheduler;
   factions/goods need one.
3. Command semantics: treasury-as-aggregate + zero-sum redistribution vs independent
   central reserve; auto-adjusting tax rates vs persistent targets. SYSTEM_ARCHITECTURE.md
   flags both foundation ambiguities.
4. 2-D array policy: dense region×good (4–8 goods) vs sparse active rows from day one.

## Recommended next step

Write canonical `docs/WORKER_SLICE_CONTRACT.md` with recommended defaults (registry +
scheduler-as-plumbing, treasury-as-aggregate with zero-sum redistribution, dense 4-good),
then generate per-feature design docs for the orchestrator from it.
