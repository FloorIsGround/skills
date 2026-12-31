# Bounded Experiment Loops & Autoresearch Discipline

Reference for `training-experiment-methodology`. Use when running iterative tuning, architecture search, or automated/delegated post-training loops.

## 1. Pre-Loop Freeze
Before trial 1, freeze:
- named parent commit/checkpoint and baseline metrics;
- one falsifiable hypothesis and decision threshold;
- explicit allowlist of files/config keys the tuning worker may modify;
- hard ceilings on wall clock, trial count, training tokens, and compute units / spend.

## 2. Worker vs. Verifier Isolation
- Give the tuning worker training code, permitted data, and development validation metrics only.
- Keep evaluation harnesses, split membership, verifier/reward rules, and the **sealed final test set** in read-only inputs or an independent verifier process/account. Hash those inputs before and after the loop.
- Any change to an evaluator, parser, or split invalidates direct comparisons and opens a separately versioned experiment with a rerun baseline.

## 3. Append-Only Commit-DAG Hypothesis Ledger
Record one structured row per trial (never delete failures or crashes):
- `trial_id`, `parent_commit_or_ckpt`, `candidate_commit`, `config_sha256`, `init_digest`, `data_manifest_sha`, `batch_plan_digest`, `seed`, `schedule_horizon`, `realized_tokens`, `wall_seconds`, `cu_or_cost`, `dev_metric_delta`, `retention_delta`, `preflight_gates`, and `disposition` (`keep | discard | invalid | crash`).
- Branching multiple arms from one WSD plateau or base checkpoint forms a clean commit DAG preserving exact lineage.

## 4. Proxy Discrimination, Scoped Kills & Final Seal
- Use short, discriminative development proxies first (cost-per-signal), confirm finalists with paired seeds at an intermediate rung, and check transfer to unseen task/data families.
- **Scope every kill trigger as `trial` or `campaign`:** Rejecting a single candidate arm (e.g., for retention failure) records its disposition and re-evaluates remaining authorized trials and budget — never silently terminate a broader authorized campaign on a single arm failure.
- **Deduplicate completion notifications:** Consume completion events by `(run_id, attempt_id)` once; a duplicate or stale notification may verify an absent receipt only, never re-trigger work.
- Stop immediately on a true `campaign` budget cap, kill trigger, or convergence rule. Freeze the validation-selected winner and run the independent verifier **once** on the sealed final split. If a subsequent authorized round inspects those final failures, reclassify that split as retrospective development material and reserve fresh held-out families.
- For hosted Colab execution, follow `colab-training-operations` and `paid-compute-experiment-operations`.

## Sources

- [Karpathy Autoresearch Program](https://github.com/karpathy/autoresearch/blob/master/program.md)
- [Aligning Autoresearch / SilentTrain Bench (arXiv:2610.38882)](https://arxiv.org/abs/2610.38882)
