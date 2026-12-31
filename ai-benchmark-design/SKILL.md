---
name: ai-benchmark-design
description: "Design or audit AI model benchmarks and evaluations."
license: MIT
metadata:
  author: FloorIsGround
  version: "2.0.0"
  hermes:
    category: research
    tags: [research, evaluation, benchmarks, llm, slm, statistics, calibration, construct-validity]
    related_skills: [training-experiment-methodology, dataset-ingestion-and-conversion]
---

# AI Benchmark Design & Evaluation Validity

Design, pilot, audit, and document AI/model benchmarks, diagnostic assays, behavioral evaluations, and distributional/calibration metrics. This skill owns the **evaluation instrument** (construct, items, scoring, baselines, statistics, contamination, benchmark cards, and behavioral dossiers). Hand training-loop controls, validation checkpoint selection, schedule/ceiling rules, resume parity, and generic frozen-evidence custody to `training-experiment-methodology`.

## When to Use

- Designing a new benchmark, behavioral assay, microworld, or capability-specific eval for an SLM, LLM, agent, or retrieval system.
- Auditing whether an evaluation actually measures its intended construct (or leaks via formatting, shortcuts, or retrieval confounders).
- Evaluating distributional/decision outputs (routing, triage, calibration, Brier, NLL, logit readouts).
- Comparing coding providers, local long-context/multimodal agents, or context-compression systems.
- Producing a benchmark card, frozen evaluation contract, or excerpt-backed behavioral dossier.

## Core Principle

Write the **measurement contract** before authoring items:

> Under model interface **I** and input distribution **D**, score **S** estimates capability **C** in domain **X**, while controlling for confounders **K**; it does **not** claim to measure **Y**.

Deliver a **frozen evaluation contract** (instrument version, suite/split ID, capability scope, metrics, population reference, grader, inference protocol, and permitted claims) to any training experiment that consumes it.

## Procedure

### 1. Choose the right research form & evaluated object
- Do not force an exploratory interactive-world question into a static leaderboard. Progress from `exploratory simulation -> behavioral taxonomy -> controlled interventions/ablations -> multidimensional worldprint -> optional benchmark` (`references/agentic-world-evaluation.md`, `references/worldpack-microworld-designs.md`). Keep authoritative world state outside the evaluated LLM; distinguish product playtests from controlled single-model causal studies.
- Record the exact evaluated object (base, instruct, chat, agent, retrieval pipeline, or full system), allowed context/tools/retries/effort, and intended decision. For exploratory model-strength profiling, prioritize broad observable behavior and reusable task banks with retained tool traces over leaderboard ceremony without silently authorizing new paid spend (`references/provider-and-local-eval-cases.md`).

### 2. Map the construct, task universe & confounders
- Audit every link in `phenomenon -> task -> item population/sample -> metric -> interpretation` (`references/atypical-model-benchmark-design.md`).
- Stratify items across canonical clean cases, irrelevant-surface perturbations, answer-changing counterfactuals, difficulty ladders, realistic end-to-end tasks, and stress cases. Pair robustness variants on the same underlying problem.
- Isolate auxiliary confounders: instruction parsing, formatting, tool/parser compatibility, retrieval leakage, and prompt length. For retrieval-augmented classifiers, freeze corpus/embeddings/retrieval params across arms, fail closed on unknown labels, and enforce source-group exclusion so an item never retrieves its own ground-truth label.

### 3. Freeze scoring, judges, baselines & pilot gates
- Prefer executable, symbolic, or deterministic verification; freeze accepted outputs, equivalence rules, refusal handling, and parse-error treatment before viewing target model outputs.
- **Human / LLM judging:** Blind model ID, randomize order, use multiple raters/pairwise checks, calibrate against expert-rated subsets, measure inter-rater agreement, probe verbosity/position/self-preference biases, preserve raw outputs, and never treat one uncalibrated LLM judge as sole authority.
- **Baselines & pilots:** Include chance, heuristic, per-question majority-label (catches inverted Boolean questions), retrieval/rule, ablated, strong-model, and human baselines. Probe exact model/endpoint capability support before cross-provider runs. Perform item-level error analysis to repair ambiguous, shortcut-solvable, or parser-sensitive items before locking the hidden set.

### 4. Apply strict rules for distributional & decision outputs
Consult `references/decision-and-calibration-metrics.md`:
- Name the binning scheme (`equal-width` vs. `equal-mass`) with every ECE number and cap bin counts so each bin has >=2 rows.
- Sum multiclass Brier over classes then average over items (never divide by `K`); assert soft-target optimal NLL equals target entropy (not zero); exclude tied targets from accuracy/ECE while keeping them in NLL/Brier and reporting tie count.
- **Reconstructibility proof:** For procedural fixtures, parse the serialized model-visible input and recompute the exact target within tight tolerance — reject generation if hidden variables make items unidentifiable.
- Align candidates by stable ID (never position), stratify by candidate count (never pool across `K`), test grouped-softmax perturbation/gradient/batch isolation, verify next-token logit readout probability mass & single-token IDs under the checkpoint's own chat template, and report parameter buckets, measured forward FLOPs, and latency as three distinct numbers.

### 5. Predeclare statistics, contamination defense & frozen protocol
- Fix primary metric, paired analysis plan, sample-size rationale, uncertainty/effect sizes, multiplicity policy, and stopping rule upfront. Separate consistency across repeats from correctness (identical errors have zero variance!).
- Maintain public dev + hidden/refreshable test banks with provenance, hashes, and generator versions; never tune prompts/rubrics/exclusions on a locked hidden set without incrementing benchmark version.
- Freeze prompts, templates, sampling/effort params, truncation rules, tool sandboxes, scorer version, and latency/token instrumentation (distinguish TTFT/first-event/first-answer/completion, serial concurrency-1 anchor vs. loaded latency, and full-token efficiency including failed attempts/retries).

### 6. Report a three-layer profile & behavioral dossier
Publish: (1) **Primary score**, (2) **Diagnostic vector** (subskills, difficulty, domain, robustness, paired per-task tool-call counts, parser/budget failures), and (3) **Audit artifacts** (manifest, raw outputs, item results, uncertainty).
- Pair quantitative tables with an excerpt-backed **behavioral dossier**: programmatically verified quotes with model/task/attempt IDs, file offsets/line ranges, verifier outcomes, predeclared example selection, and support/counterexample counts. Do not infer internal motives or autonomous tool behavior from output-only trials.
- Run write-producing offline rescorers in a scratch copy when artifacts are frozen; preserve original grades and publish versioned corrections separately.

### 7. Document and maintain
Ship a `BENCHMARK_CARD.md` (with `measurement-contract.md`, `protocol.yaml`, `scoring-spec.md`, `statistical-analysis-plan.md`, `contamination-and-security.md`, `CHANGELOG.md`) stating scope, limitations, prohibited interpretations, license, contamination policy, retirement, and saturation criteria.

## Pitfalls

- Starting with clever items instead of a measurement contract and task universe.
- Hiding heterogeneous failures, truncation, or parser/scaffold errors behind one aggregate rank.
- Treating leaderboard spread, canary strings alone, or uncalibrated LLM judges as validity proofs.
- Relying on a zero reasoning-token API counter when nonempty reasoning text was returned, or assuming an accepted effort/reasoning flag was actually honored without checking output & usage counters.
- Comparing output-only pure-function pilots as if they were multi-turn tool-enabled agent evaluations, or quoting loaded latency without a `--concurrency 1` serial anchor.
- Recomputing a training-loop checkpoint/stopping/resume rule ad hoc here instead of using `training-experiment-methodology`.

## Verification Checklist

- [ ] Measurement contract, evaluated object, construct map, and non-claims written before item creation.
- [ ] Deterministic verifier or calibrated judges, baselines, and confounder controls validated on dev/pilots.
- [ ] Statistical plan, inference protocol, and contamination/hidden-set security frozen before final runs.
- [ ] Three-layer report (primary score + diagnostic slices + audit artifacts/behavioral dossier) with uncertainty published.
- [ ] Benchmark card, limitations, and versioning documented; training-loop selection/resume handed to `training-experiment-methodology`.

## References

- [atypical model benchmark design](references/atypical-model-benchmark-design.md) — Research-grounded construct validity checklist and resource map.
- [decision and calibration metrics](references/decision-and-calibration-metrics.md) — Exact calibration, Brier/NLL closed forms, grouped normalization proofs, and FLOP/param reporting.
- [agentic world evaluation](references/agentic-world-evaluation.md) and [worldpack microworld designs](references/worldpack-microworld-designs.md) — Persistent-world studies, worldprints, playtest vs. causal study boundaries, and declarative worldpacks.
- [provider and local eval cases](references/provider-and-local-eval-cases.md) — Coding-provider comparisons, openweight effort checks, local long-context/multimodal profiling, reconciled sparse human-coding sheets, compression pilots, and OpenRouter/TTFT edge cases.
- [coding provider evaluations](references/coding-provider-evaluations.md), [local agent evaluation](references/local-agent-evaluation.md), [compression pilot](references/compression-pilot.md), [reproducibility and determinism gates](references/reproducibility-and-determinism-gates.md) — Detailed domain-specific evaluation and eval-repeatability recipes.
