---
name: implementation-parity-oracles
description: Use when a fast impl must match a ref via parity tests.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [parity, data-oriented-design, testing, algorithms, a-star, java]
    category: software-development
    related_skills: [cross-language-port-parity, deterministic-simulation-design]
---

# Implementation Parity Oracles

Prove a fast/compact implementation is correct by running it against a
**deliberately different, independent reference** ("oracle") on the same inputs and
requiring byte-identical results for exact contracts, or predeclared numeric tolerances
for numerical-library replacement. Test the actual consumer workflows and decisions,
not only primitive operations; an independent analytic property supplies a third leg.

## When to Use

- Writing a data-oriented/optimized sibling of an existing correct implementation.
- Landing any milestone whose claim is "same behavior, faster".
- Adding a parity suite to lock in a refactor.
- Proving a numeric CLI/replay boundary preserves the same observations and results as direct engine calls.
- Optimizing a derived reformulation of a sequential algorithm (chunked, blocked, scan-based)
  where the algebra rather than the data structure is the risk.

For byte-identical cross-language ports driven by golden files, use
`cross-language-port-parity`; for numerical-library replacements compared against
executable original workflows, use this skill even when the languages differ.
Use `deterministic-simulation-design` for parallel simulation determinism.

## When parity is guaranteed (the contract)

Two implementations produce identical output when ALL of these hold:

1. **A total order on open-set entries** — e.g. `(fCost asc, then nodeIndex asc)`.
   With no duplicate entries possible, the open set's minimum under this total order
   is well-defined, so ANY correct priority structure (binary heap, PriorityQueue)
   pops the same element sequence given the same operation sequence.
2. **Identical relaxation semantics** — update only on *strictly* improving cost
   (`tentativeG < gCost[n]`). Never `<=`.
3. **Identical expansion order** — both call the same `neighbors()` in the same order.
4. **Identical termination** — stop at the same point (e.g. first pop of goal, which
   is optimal when the heuristic is consistent and step costs are uniform).
5. **Identical arithmetic** — same double formulas in both, so comparisons match.

Design the reference to share 2–5 by construction, then parity reduces to
"both return the same array" on seeded random inputs.

## Numerical-library replacement gates

1. Freeze the exact original source and predeclare tolerances before replacing math; record hashes and every adapter/platform-only change so the oracle remains auditable.
2. Preserve operation order, raw input semantics, implicit constructor conversions, rank boundaries and update policy; equivalent unit-input formulas can disagree on finite nonunit inputs.
3. Classify observed final baseline outputs and decisions, not presumed intermediate failures. Report a finite arbitrary/nonunique baseline rejected by a new fail-safe as a semantic divergence, not as a final NaN or UB result.
4. Keep exact-original sanitizer evidence separate from a defined-behavior counterfactual. Give the materialized-lifetime reference a distinct target/symbol and never claim it is untouched-original parity.
5. Prove branch coverage numerically and compare nonunique objectives/eigenvalues while explicitly reporting differing final transforms; fixture names and tolerance relaxation are not evidence.
6. Build actual changed translation units and exercise transactional state/output behavior. Add generated oracle sources and headers to build outputs/dependencies and translation units to target source lists so a direct-compiler pass does not conceal an advertised-build link failure. Give extracted reference headers unique basenames and include them explicitly; same-name application headers can otherwise win include search and contaminate the oracle.
7. Enforce immutable sibling dependency HEAD and clean status before builds; a path dependency alone is not a source pin. Keep protected dependency test targets outside that checkout.
8. For an authorized sequential closeout, finish the existing remaining criteria with one foreground writer rather than cloning, redesigning or adding parallel review scope. Freeze source, run the complete fresh suite in a new external output directory, preserve every failed attempt, then commit evidence separately and return clean tracked status with explained ignored outputs.
9. Build source manifests from `git ls-files --stage -z`: digest regular-file bytes, record mode160000 gitlink commits separately, and handle symlinks explicitly. A blind file loop over `git ls-files` crashes on uninitialized submodule directories and does not prove dependency provenance. Recheck source fingerprints and gitlinks after evidence-only commits; record source/evidence hashes in a later receipt, not a circular self-hash.

Use `references/numerical-library-replacement.md` for the ordered oracle/adapter workflow, raw quaternion algebra, degeneracy, rank and callback probes.

## Fast paths derived by algebra

When the fast implementation is not a different data structure but a **reformulation** of the
same recurrence or reduction (chunking a sequential recurrence, blocking a matmul, rewriting a
reduction as a scan), the risk moves from the data structure to the derivation. The loop version
is the only thing a reader can check against the mathematics, so write it first and treat it as
the oracle.

- **Sweep the parameters that change how the work is PARTITIONED, not one config.** For a
  chunked algorithm that means chunk size from 1 up to larger than the sequence, crossed with
  sequence lengths that do and do not divide evenly. Chunk size 1 collapses the algebra to a
  degenerate case; a chunk count of 1 removes the carry between blocks entirely. Both are cheap
  and each catches a different class of error.
- **Then sweep the NUMERIC range of the inputs, not just the partitioning.** A parity suite that
  draws gates or decays from a comfortable band (0.5 to 1.0) never reaches the regime where
  accumulated quantities underflow, and every test passes. Training drives learned gates wherever
  the loss takes them, so the extremes the model can actually produce — down to your clamp — are
  the ones worth generating. Parity at one convenient magnitude is not parity.
- **A carry / entry / accumulator state is its own code path.** A first version with no
  entry-state parameter silently starts from zero where the loop starts from the incoming state,
  and every fixed-config test still passes because the tests never exercise continuation. Assert
  it directly: process a prefix, feed the returned carry state into the next block, and require
  the result to equal the single-pass result.
- **Apply masks and causal / triangular constraints to an intermediate BEFORE it multiplies
  anything.** A ratio or product can overflow to `inf` on the masked-out side, and `inf` times a
  zero mask is `NaN`, which then propagates through a linear solve and surfaces as an
  unexplained all-NaN output far from the cause. Mask the factor, not the product.
- **Masking the factor is not enough when the factor is itself a quotient of two underflowed
  values.** A cumulative decay evaluated as `exp(cumsum(log d))` reaches exactly `0` deep inside a
  block whenever the per-step decay is small (0.1 over 64 steps is `1e-64`, below fp32 range), and
  a chunk ratio `A_t / A_j` of two such zeros is `0/0`, which is `NaN` **inside** the kept region,
  so no mask removes it. Express the ratio as a *difference* of the cumulative logs, mask that
  difference to `-inf` where it does not apply, and take `exp` last: bounded above by one, no
  quotient, no `0/0`, and the masked entries become exactly zero. Generalize the check — anywhere a
  reformulation divides one accumulated quantity by another, ask what happens when both underflow
  to zero, and prefer a difference of logs over a ratio of exponentials.
- **Watch for the argument the fast path does not accept.** A missing keyword argument is a
  silent behavioural difference, not a call error, whenever the fast path has a sensible default
  that happens to be wrong for this use.
- **Keep both forms in one file.** If only the fast path survives, the next reader has nothing to
  check it against, and the derivation becomes unfalsifiable.

Worked example of this class: a gated linear-attention recurrence whose chunkwise form is
verified against a per-timestep loop across 48 combinations of sequence and chunk length, plus
the carry and streaming-continuation paths. The loop fits on a screen and is checkable against
the paper; the chunked form is what trains.

### Parity is necessary, not sufficient

Ref-versus-fast parity has one structural blind spot: **it cannot catch a misconception you hold
in both implementations.** When the same author writes both sides, the same wrong width, mask, or
axis lands in each, every parity test passes, and the error surfaces later as a model that trains
to mediocre numbers. Add two independent legs:

1. **A contract test through the shared interface.** Assert the fast implementation is a drop-in
   replacement at the boundary the consumer sees: identical output widths, shapes, keys, and
   metadata. A recurrence whose output width was read from the wrong config field passes every
   parity test against its own reference, because both were written with that width; what catches
   it is asserting two sibling implementations are interchangeable through one interface.
2. **A property test against the definition, not against your other implementation.** Assert the
   identity the mathematics states. The delta rule's overwrite identity (writing a unit key twice
   leaves the second value, not the sum) and the plain-decay identity (a stale value read after a
   no-write step returns exactly `alpha * v`) are both checkable in closed form, and they
   distinguish algorithms that are otherwise both green.

### Numeric transport and streaming-state parity

For an engine exposed both directly and through a CLI/replay parser, verify the boundary in this order:

1. Generate deterministic inputs with truth/labels outside the engine input type. Exercise the actual CLI and direct engine on the same values; compare metadata, raw observations, trust/state/events and diagnostic results, not just final counts. Add independent analytic identity/constant-motion tests because both paths can share the same algorithmic mistake. To prove an identifiability boundary, supply EXACT identical estimator bytes under different scorer-only truths and require identical runtime poses/results; labels must not secretly reveal which interpretation to choose.
2. Require exact IEEE bits when raw f64 preservation is contractual. Add demanding hard-coded JSON literals and independent expected bit patterns, not only serializer-to-parser roundtrips. Investigate a one-ULP parser mismatch before introducing tolerances; Rust serde_json's `float_roundtrip` feature is the appropriate existing-dependency option for exact f64 parsing. Rerun literal-bit regressions and full CLI parity after enabling it.
3. Check rejection side effects as well as outputs. Assert suspect/malformed samples do not advance trusted history or context. Test known-device and new-device malformed identifiers with maximal legal and oversized lengths before claiming bounded state, because a fixed-capacity ring can clone unbounded invalid String payloads on its error branch. Preserve returned caller-owned diagnostics separately from bounded retained history, and keep numerical-invalid samples retainable only with valid bounded IDs.
4. Give the generator/scorer independent denominator and nonvacuity tests. Assert one incident for each contiguous persistent fault and two for separated point injections; derive transitions from labels rather than periodic frame/epoch IDs. Assert intended numerical perturbations from actual saved bytes, using explicit component flags rather than overlapping fixture-name substrings. Make authority/guard negatives contain a nonidentity corrupt target so ignoring the guard is observable; clean inputs inside a deadband cannot prove rejection. Require positive coverage on declared eligible subintervals and improvement versus baseline as well as residual bounds, then confirm a deliberately substituted test no-op fails those gates. Count every actual nonidentity change separately from correctness tolerances and publish availability/deadband/authority exclusions. Keep labels and reset schedules out of engine inputs, and schedule resets independently of detector results so false warnings are not hidden by automatic cleanup.
5. Freeze source/config/protocol after development and bind evaluation receipts to commit, checksums, seeds and compiler/profile. If a holdout exposes a real implementation/scoring bug, retain it and evaluate the fixed version on a new untouched holdout rather than quietly rescoring tuned inputs. Call shared-family holdouts parametric, and repeated identical outputs determinism checks rather than additional independent evaluations.
6. Report both frame and incident denominators, clean exposure, sustained false-warning duration, recovery tails, misses and abstention. Distinguish predictions from corrected output, and zero disabled interventions from detection quality; shared-path parity proves equivalence, not that the detector or predictor is useful.
7. For bounded retrospective replay, preserve an opaque full-state raw anchor immediately before the oldest retained record and advance it through evictions with identical control semantics. Compare full-prefix versus rollover replay beyond capacity and across explicit epochs; a short recent-input suffix is not a checkpoint. Reprocess every retained subsequent candidate measurement rather than reusing raw decisions or predictions. Test budgeted append/catch-up, lease/output bounds and explicit invalidation on eviction/epoch/past-support revision; never promise continuous or concurrent catch-up without those proofs. Keep unsupported diagnostic candidate poses unchanged regardless of expiry/reacquisition, and reject intervals predating retained history.

See `references/bounded-retrospective-replay.md` for the authority, checkpoint and scoring recipe.

### Derive invariants from the model; do not intuit them

When you assert an invariance or monotonicity, check it against the definition first. "Confidence
can never rise when evidence is withheld" is intuitive and false: dropping an unreliable source
that disagreed with the truth legitimately sharpens the posterior. A wrong invariant costs a real
bug hunt in the wrong file. Prefer an **exact consistency check** over a monotonicity claim:
assert that removing one input changes the output by exactly the closed-form update that input
contributes, computed independently in the test.

### Verify the "faster" half too

The milestone claim is "same behaviour, faster", and parity only covers the first half. A
structural cost check (four times the input must not cost more than a small multiple of the time)
culls an accidental quadratic path cheaply. Where wall clock cannot resolve the claim because the
work sits at the kernel-launch floor, state it in FLOPs or operation counts instead of quoting an
unresolvable duration; measure 4 and 128 items first to find out which regime you are in.

Measure warmed normal, anomaly/event-heavy and rejected-input paths separately at the requested input sizes/rates. Record iterations/repetitions and internal timer boundaries, excluding generation/parsing/serialization unless those are the studied cost. Pair latency with actual whole-process user/system CPU and max RSS, for example `/usr/bin/time -v -o RESOURCE_FILE COMMAND ...`, and name that broader scope. Report percentile ranges across repetitions as ranges, not averaged percentiles mislabeled pooled quantiles. Measure allocation calls and live/peak requested bytes around actual engine calls; drop transient inputs/results before retained-state snapshots and subtract harness buffers. Instrument the allocator of the language that performs the work: C++ operator-new counters do not prove Rust allocation behavior. First allocate and deallocate a deliberately retained/black-boxed heap object while tracking is active, assert that the positive control is observed and live bytes return to zero, then reset counters before warmed measurements. Declare allocator-instrumentation overhead, and do not infer allocation-free processing from inline ring storage or bounded RSS. For snapshot/replay systems, measure creation plus complete evidence scan, step-only replay, full job and catch-up rescan separately: step throughput omits material preparation work. Keep an old shared snapshot alive while replacing the whole raw ring and retaining maximum step output, because initially shared Arc payloads can become two disjoint retained windows after eviction; measure again after dropping the job. Label Linux callback latency as harness measurements, not a real-time guarantee.


## Compact-array (data-oriented) design notes

- Working set sized to `width*height`: `double[] gCost, fCost`, `int[] parent`,
  `byte[] closed` (0=unvisited / 1=open / 2=closed), `int[] heap` keyed by
  `openCount`. Node identity is a primitive index; no per-node objects.
- **Decrease-key via linear scan + sift-up** (find node in heap, bubble it up) keeps
  the heap free of stale entries: every pop is the true minimum and pop sequences
  match a `PriorityQueue`-with-`remove+offer` reference exactly. Simpler to get right
  than lazy deletion, where stale-entry skipping can change expansion order and break
  parity. Bonus: keeps the array set exactly as specified (no per-entry cost storage).
- With a consistent heuristic, closed nodes are never re-relaxed, so decrease-key only
  ever touches open nodes.
- Cache buffers per grid identity (stable working buffers, §16) and reset with
  `Arrays.fill` per call instead of reallocating.

## PITFALL: parent-chain reconstruction sentinel (AIOOBE `Index -1`)

Walking an `int[] parent` with a `-1` sentinel terminates cleanly:
`for (int n = goal; n != -1; n = parent[n])`.

The object-based equivalent written as
`for (Node n = goal; n != null; n = nodes[n.parent])` **throws
`ArrayIndexOutOfBoundsException: Index -1` because `nodes[-1]` is evaluated to
produce the next `n` BEFORE the null check runs**. Symptom: crash only in the
reference implementation, only on real (non-trivial) paths, while early-return
cases (unreachable, start==goal) pass. Fix: use a `Node parent` reference
(null-terminated) in the object-based version and walk `n = n.parent` with
`n != null` — no array access at all.

## Test matrix (deterministic — seeded SplitMix64, never Math.random)

- **Parity**: N seeded random inputs (e.g. 200 grids up to 32×32, ~70% random
  walkability), random valid endpoints; assert both implementations return identical
  arrays. This also covers random unreachable cases.
- **Validity**: result starts at start, ends at goal, every element valid, consecutive
  elements adjacent (4-connected), no repeats.
- **Optimality**: result length (edges) equals an independent oracle (tiny array-based
  O(n²) Dijkstra scan is fine for small grids); unreachable per oracle ⇒ empty.
- **Edge cases**: unreachable ⇒ empty (explicit wall grid); start == goal ⇒
  single-node result; non-walkable endpoint ⇒ empty.
- **Determinism**: same seed replays the identical input and identical result.

## Concurrent-WIP failure attribution (shared uncommitted repo)

When tests fail in a repo other agents are also editing, attribute BEFORE fixing:

1. `git status --short` — a failing test class that is untracked and outside your
   scope is likely another agent's in-flight work.
2. File mtimes (`ls -la --time-style=full-iso`) — files modified during your session
   appeared mid-task.
3. Read `build/test-results/test/TEST-*.xml` to see WHICH suite/method fails and
   whether it is in your files or theirs.
4. Do not fix out-of-scope files. Wait tens of seconds and re-run; the other agent
   may land a fix. Force a clean re-run with `--rerun-tasks` before claiming green.
5. Report honestly: your suite's counts plus the attributed cause of any remaining
   module failures, with file paths and timestamps as evidence.

## Verification

- Run the module's full test task, not just your new class: the milestone claim is
  "whole module stays green".
- Re-run with `--rerun-tasks` for a forced clean verification after a fix.
- Report real counts (tests completed / failed) from executed build output.

## References

- `references/compact-pathfinder-parity-worked-example.md` — worked example: a compact-array
  A* milestone (NavGrid contract, array working set, parity conditions, test names,
  and the reconstruction-sentinel bug as it actually manifested).
