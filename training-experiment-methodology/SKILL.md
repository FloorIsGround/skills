---
name: training-experiment-methodology
description: "Run or audit controlled ML training experiments."
license: MIT
metadata:
  author: FloorIsGround
  version: "2.0.0"
  hermes:
    category: research
    tags: [research, experiments, reproducibility, ablations, autoresearch, evidence-custody, skill-curation]
    related_skills: [ai-benchmark-design, colab-training-operations, distributed-training, llm-pretraining, llm-training-workflows, dataset-ingestion-and-conversion]
---

# Training Experiment Methodology & Research Loop Discipline

Own causal experiment controls, validation-only checkpoint selection, schedule/ceiling separation, determinism vs. precision isolation, resume acceptance, failure-driven iteration, evidence custody, and the multi-agent research-to-skill curation workflow. Use `ai-benchmark-design` to design or audit the evaluation instrument itself, `distributed-training` for low-level step/gradient parity, and `colab-training-operations` / `paid-compute-experiment-operations` for hosted runtime execution and spend control.

## When to Use

- Designing or auditing any training, architecture, optimizer, precision, or data-mixture ablation meant to support a causal claim.
- Running a bounded autonomous or delegated experiment loop (autoresearch commit-DAG ledger + worker/verifier separation).
- Verifying checkpoint selection, fresh-seed replication, resume equivalence, or frozen experiment evidence custody.
- Preparing research/curation agents to distill new ML papers, Hugging Face labs, or local measurements into structured Evidence Briefs, Experiment Proposals, and updates to reusable training guidance.

## Core Rules

### 1. Prove compared arms differ only in the studied variable
- Before reading any result, record and verify matching initial trainable-parameter digests (including randomly initialized LoRA `A` tensors), RNG digests, batch-plan fingerprints, schedule horizon, tokenizer, and seeds across arms (`references/controlled-comparisons.md`).
- Give every configuration its own **fresh process** (library allocator/backend flags read at init cannot reliably switch mid-process).
- Dry-run the comparison harness on CPU with trivial steps first to catch config, digest, and schema bugs before spending GPU/Colab units.
- When comparing variants, run symmetric **seed x learning-rate grids** (e.g., >=3 seeds, `0.5x/1x/2x` base LR) and report `mean +/- std` — never compare single lucky runs or tune one arm harder than its control.

### 2. Separate validation selection from sealed final evaluation
- **Validation selects; sealed held-out evaluates once:** Put training/checkpoint selection in a function that takes no held-out argument. Never use held-out scores to pick stopping time, checkpoint, LR, seed, or architecture.
- **Ceiling is not a hyperparameter:** Decouple LR decay horizon from `max_steps` and provide a floor (`min_lr_ratio`) so extending a ceiling does not silently alter the LR trajectory. Compare runs of different lengths by progress fraction.
- **Stop on best-so-far staleness, not windowed mean deltas:** A worsening curve has negative mean improvement and falsely triggers "converged." Never report a ceiling hit as converged; classify status explicitly (`converged`, `still improving at ceiling`, `diverged`, or `failed optimization gate`).
- **Measure references on the judged population:** Never hardcode an entropy floor or baseline constant across splits; compute it per population at runtime and keep training fit (memorization) separate from held-out generalization.

### 3. Keep determinism, precision, and resume independent & verified
- **Determinism x precision:** Never bundle TF32-off into "deterministic mode." Test the 2x2 matrix (`deterministic|relaxed` x `FP32|TF32`) in fresh processes without concurrent GPU contention.
- **Resume acceptance:** Before trusting multi-session continuation (especially on Google Colab), prove `run N steps` matches `run N/2 -> save -> fresh process -> load -> run N/2` across parameter digest, optimizer digest, RNG (move loaded RNG byte tensors back to CPU!), dataloader cursor, and loss trace (`distributed-training/scripts/preflight_step.py`).
- **Deterministic replay & same-weight parity:** Only accept replay to a best step when initial weights, batch plan, and recorded metric at that step match. Never pool edited-weight and pristine-weight traces into one parity check.

### 4. Enforce data-leakage boundaries, fixed mixtures, and clean repair rounds
- Split by **underlying example/group/episode/family** via stable hash (not RNG); freeze evaluation sets against the largest training superset first so leak filtering cannot shift eval sets across rungs.
- Across data-size rungs, keep mixture composition fixed (strict nested subsets by family) and report both **row counts** and **realized input/supervised target tokens** per source. Audit exact rendered duplicates within validation as well as across splits.
- **Failure-driven post-training rounds (`references/frozen-evidence-and-iteration.md`):** Freeze the completed round first; reclassify exposed holdouts as retrospective development material; reserve fresh task families before tuning; never delete a one-shot final marker to reopen an experiment; audit alleged failures against causal sandbox state before admitting verified corrections as SFT targets.

### 5. Run bounded autoresearch loops with worker-verifier separation
Follow `references/bounded-experiment-loop.md`:
- Every loop begins with a frozen baseline, parent commit/checkpoint, one falsifiable hypothesis, preregistered promotion & kill thresholds, and hard ceilings (wall time, trials, tokens, CU/spend).
- **Separate worker from verifier:** The tuning/iteration agent must never edit evaluation code, split membership, or verifier rules; seal final test rows outside worker visibility.
- Log every trial (including discards, invalid runs, and crashes) in an append-only commit-DAG hypothesis ledger.

### 6. Independently verify frozen evidence before trusting delegated claims
Follow `references/frozen-evidence-and-iteration.md`:
- Hash-check exact source, dataset, checkpoint, and raw-result inventories outside the scanned tree before writing receipts; preserve frozen inventories and issue versioned errata rather than overwriting history.
- Run offline validators read-only (or in a scratch copy) and in fresh subprocesses so prior imports cannot taint gates.
- Distinguish custody/byte-parity checks from independent metric recomputation, CPU replays from fresh model generations, and raw logits from generation-processed argmax streams (never rely on `topk` tie order).

### 7. Consolidate new research into skills without bloat
Use `references/agent-research-and-skill-curation.md` for research and curation briefs:
- Enforce the 4-stage pipeline: **Evidence Brief -> Experiment Proposal -> Measured Receipt -> Surgical Skill Update & Sync**.
- Tag every claim as `Primary-source fact`, `Locally reproduced measurement`, or `Untested hypothesis`, plus `SLM-direct`/`scale-transfer` and `Colab-ready`/`cluster` applicability. Never promote an untested hypothesis into a canonical recipe, and never paste raw framework doc dumps into skills.

## Pitfalls

- **Retrospective control patching:** If an initial parameter/RNG digest was omitted, disclose the contrast as nominally matched instead of re-running to manufacture retroactive evidence.
- **Shortcut-solvable action selection:** Audit constraint-blind enumeration and invariant winner-rank shortcuts before optimizing an agentic policy.
- **Context flooding from raw JSON receipts:** Inspect receipt keys and scalar/length allowlists first; save full per-row audits to disk and summarize counts/mismatches.
- **Overwriting frozen experiments to fix a reporting bug:** Preserve original artifacts and emit a separately versioned correction/erratum.

## Verification Checklist

- [ ] Hypothesis, single varied factor, matched fingerprints, schedule horizon, and stop/kill criteria frozen before running.
- [ ] CPU dry-run and (for multi-session runs) fresh-process resume parity passed.
- [ ] Validation selects checkpoints; final test split remains isolated and evaluated once.
- [ ] Realized rows, supervised tokens, stability distributions (median/p95/max pre-clip grad norm, skips), and exact commits/hashes recorded.
- [ ] Delegated results independently hash-checked and recomputed before promotion or skill consolidation.

## References

- [Research briefs and skill curation](references/agent-research-and-skill-curation.md) covers evidence tiers, experiment proposals, and validation of skill updates.
- [bounded experiment loop](references/bounded-experiment-loop.md) — Autoresearch commit-DAG hypothesis ledger, worker/verifier isolation, and stop/kill gates.
- [controlled comparisons](references/controlled-comparisons.md) — Matched-arm controls, population floors, schedule ceilings, determinism x precision, resume, and mixture rungs.
- [frozen evidence and iteration](references/frozen-evidence-and-iteration.md) — Evidence custody, read-only replay, failure-driven post-training rounds, action-shortcut audits, and reporting discipline.
- [steering and selective edits](references/steering-and-selective-edits.md) and [neuron intervention validation](references/neuron-intervention-validation.md) — Exact-prompt neuron-steering atlases, effective-dose auditing, and selective weight-edit screening.
