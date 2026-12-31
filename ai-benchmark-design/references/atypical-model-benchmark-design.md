# Atypical Model Benchmark Design: Research Notes

This reference condenses authoritative benchmark-design resources and the durable lessons extracted from them. Use the main SKILL.md for procedure; use this file when selecting methods or justifying a design choice.

## Measurement Contract

Write this before creating items:

> Under model interface **I** and input distribution **D**, score **S** estimates capability **C** in domain **X**, while controlling for confounders **K**; it does **not** claim to measure **Y**.

Record the intended decision: model selection, regression detection, scientific diagnosis, safety gating, capability-retention testing, or another explicit use. Different decisions require different task distributions and error costs.

## Construct-to-Score Checklist

Audit every link:

1. **Phenomenon** — precise positive definition, negative definition, scope, excluded aspects, and sub-capabilities.
2. **Task** — why success requires the target capability and whether the task resembles the intended use.
3. **Items** — conceptual item universe, sampling frame, strata, inclusion/exclusion rules, and provenance.
4. **Metric** — why it rewards the intended behavior, how partial credit works, and how parsing/judging is validated.
5. **Interpretation** — exact supported claim, limitations, and prohibited overgeneralizations.

For composite constructs, report sub-capabilities separately before aggregation. Prefer a `subskill × ordinary/stressed/counterfactual` matrix over an eclectic item bag.

## Item and Robustness Design

- Define the item population before collecting examples; avoid convenience-only sampling.
- Stratify by domain, subtype, difficulty, source, nuisance factor, realistic/synthetic status, and expected failure mode.
- Keep item-family labels for diagnostic reporting.
- Include canonical items, irrelevant-surface perturbations, answer-changing counterfactuals, difficulty ladders, realistic end-to-end cases, and targeted stress cases.
- Pair prompt or formatting variants with the same underlying problem so robustness is not confounded with task-content changes.
- Preserve item provenance, author/source, creation date, hashes, generator version, and possible public exposure.

## Confounder Controls

List every auxiliary ability needed for credit: instruction parsing, background knowledge, exact output formatting, tool use, long-context handling, tokenizer effects, or parser compatibility. Test major auxiliaries separately.

Examples:

- task correctness versus format correctness;
- first-pass versus format-repaired results;
- with versus without tool access;
- supplied versus recalled knowledge;
- human validation of automated parsers.

## Scoring and Judges

Prefer executable, symbolic, or rule-based verification. Define partial-credit rubrics before seeing target-model outputs.

For human or LLM judgment:

- blind model identity and randomize answer order;
- use multiple raters and pairwise comparison where suitable;
- report inter-rater agreement and rating distributions;
- calibrate judges against an expert-rated subset;
- test position, verbosity, style, self-preference, and limited-reasoning biases;
- preserve raw outputs and individual judgments;
- never let a single unvalidated LLM judge be the sole authority over similar models.

## Baselines and Pilot Gates

Use applicable chance, trivial heuristic, lookup/retrieval, rule-based, ablated-system, small/strong-model, human, and expert baselines.

Before locking the hidden test, require evidence that:

- weak systems cannot pass through shortcuts;
- strong systems are not all saturated;
- intended humans can solve items reliably;
- changing the target capability changes the score;
- changing irrelevant features does not materially change it;
- ambiguous, duplicated, mislabeled, culturally under-specified, shortcut-solvable, and parser-sensitive items were audited;
- item-level quantitative and qualitative error analysis was completed.

## Statistics and Reporting

Predeclare the primary metric, comparison, aggregation rule, exclusions, and stopping policy. Treat items and stochastic model runs as samples.

Report:

- point estimates with uncertainty intervals;
- per-domain, subskill, difficulty, robustness, and failure-mode slices;
- paired tests or resampling when models answer the same items;
- effect sizes as well as significance;
- sample-size or power justification;
- multiplicity handling for many model or slice comparisons;
- item difficulty/discrimination or item-response analysis for heterogeneous item banks;
- prompt/run variance and clean-to-stressed degradation.

Use three output layers:

1. **Primary score** — one predeclared decision-facing measure.
2. **Diagnostic vector** — visible subskill and condition slices.
3. **Audit artifacts** — item-level results, raw generations, grader decisions, run manifest, and uncertainty.

A composite may be included only with justified weights and visible components.

## Contamination, Protocol, and Maintenance

Use a public development set, hidden/private bank, and preferably a refreshable or procedurally generated component. Canary strings are signals, not proof of non-contamination. Do not tune prompts, rubrics, exclusions, or aggregation against a locked hidden set without creating a new version.

Freeze and version:

- prompts, system messages, chat templates, and few-shot selection;
- sampling parameters, seeds, trials, context/truncation rules;
- tools, retrieval, scaffolding, retry/refusal/error policy, and resource budgets;
- model/API revision and evaluation date;
- parser/scorer version;
- latency, token, hardware, and cost rules when relevant.

State whether the evaluated object is a base model, chat model, agent, or complete system. Publish a changelog, feedback channel, deprecated/retired item policy, saturation criteria, license, ethics notes, and reproducibility manifest.

## Authoritative Starting Points

- **BetterBench developer checklist and lifecycle framework** — https://betterbench.stanford.edu/checklist.html
  - Use as the benchmark-wide QA checklist: design, implementation, documentation, usability, reproducibility, and maintenance.
- **Bean et al., _Measuring What Matters: Construct Validity in Large Language Model Benchmarks_** — https://arxiv.org/html/2511.04703v1
  - The central construct-validity source. Its eight recommendations cover definition, confounder isolation, representative sampling, reused-data limitations, contamination, statistics, error analysis, and validity justification.
- **HELM** — https://arxiv.org/abs/2211.09110
  - Use its scenario/adaptation/metric decomposition and multi-metric reporting pattern.
- **BIG-bench task-author guide** — https://raw.githubusercontent.com/google/BIG-bench/main/docs/doc.md
  - Practical unconventional-task criteria: correctness, human-readable formatting, specificity, confounder control, graded difficulty, memorization risk, novelty, justification, size, and compute practicality.
- **LiveBench** — https://arxiv.org/abs/2406.19314
  - Pattern for refreshed, contamination-limited, objectively scored items.
- **Dynabench** — https://arxiv.org/abs/2104.14337
  - Pattern for human-and-model-in-the-loop dynamic/adversarial data collection.
- **Zheng et al., LLM-as-a-Judge / MT-Bench** — https://arxiv.org/abs/2306.05685
  - Source for judge position, verbosity, self-enhancement, and reasoning biases and the need for human validation.
- **Dror et al., statistical significance in NLP** — https://aclanthology.org/P18-1128/
  - Practical test-selection protocol; pair significance with effect size and uncertainty.
- **Rodriguez et al., item difficulty and leaderboard reliability** — https://aclanthology.org/2021.acl-long.346/
  - Item-response approach for ranking uncertainty, annotation errors, overfitting, and informative-item detection.
- **BenchmarkCards** — https://arxiv.org/abs/2410.12974
  - Public documentation template for goals, audience, tasks, limitations, out-of-scope uses, data, annotation, scoring, validation, licensing, and ethics.
- **Dehghani et al., _The Benchmark Lottery_** — https://arxiv.org/abs/2107.07002
  - Warns that task selection alone can alter model rankings; preserve slices and avoid overreliance on one aggregate.
- **Raji et al., _AI and the Everything in the Whole Wide World Benchmark_** — https://arxiv.org/abs/2111.15366
  - Warns against turning narrow benchmark scores into broad claims of general progress.
