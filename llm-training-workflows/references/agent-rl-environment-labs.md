# Agent RL environment exploration

Use exploratory tool environments to discover strengths and weaknesses, collect verifiable training examples, and establish baselines for post-training.

## Separate the layers

Use task generation/reset, observations, model-directed actions, tool feedback, terminal grading, and retained trajectories as the environment contract. Keep the optimizer/trainer separate. Hosted API demonstrations can feed offline SFT/distillation or carefully matched preferences; they are not automatically on-policy RL and do not update hosted weights. Online RL needs the actual supported trainable checkpoint, inference weight refresh, policy/version bookkeeping, sampled-token/log-probability bookkeeping as required by the algorithm, and loss masks that exclude environment/tool observations.

## Concrete starting point

Harbor is useful for containerized coding tasks and benchmark-task reuse. Pin the installed version and inspect actual CLI/schema because current docs can differ. Harbor 0.24.0 supports local tasks via `uv run harbor run -p tasks/TASK -a oracle -n 1 --job-name NAME --jobs-dir jobs`; `nop` leaves the initial state unchanged. Oracle runs an authored solution and must never be described as model-generated output. Use project-local uv dependencies and retain uv.lock.

Use a separate verifier with narrowly scoped artifact transfer and no network by default. For schema 1.4, root `artifacts = ["/app/access.py"]`, `[verifier] environment_mode = "separate"`, and `[environment] network_mode = "no-network"` were exercised. A fresh copy of the task image receives the candidate artifact for grading. Tests write `/logs/verifier/reward.txt` or structured reward.json; do not create both with contradictory meanings.

Smoke-test an unfixed baseline, a verified correct oracle, a plausible wrong alternative, and a fresh baseline after the oracle. Check actual reward files, exception counts, and cleanup. For authorization tasks, test legitimate access too: a deny-all implementation can pass most negative checks, so raw pass fraction may reward broken functionality. Keep per-check diagnostics separate from the optimized reward.

Separate verification does not make submitted Python safe against hostile reward tampering; add adversarial controls and enforce external boundaries before serious training. Docker shares a kernel, and mutable image tags are not reproducible release identities.

## Token efficiency

If token efficiency is part of the objective, use a bounded secondary reward gated on independently verified success. Count generated tokens over the whole episode, including retries and exposed reasoning tokens.

## Framework alternatives and Beam facts

Prime Intellect Verifiers targets custom multi-turn RL environments, but current official docs use verifiers.v1 and say the legacy v0 stack is removed. Read live docs instead of relying on old `vf.ToolEnv` examples.

Reflection's official Beam release at https://reflection.ai/blog/beam-is-available confirms Apache 2.0 weights, customization/RL ecosystem support, and self-distillation using verified traces and LoRA. It describes Beam as 501B total / 23B active parameters; do not estimate training/weight memory from active parameters alone. It points to Hugging Face OpenEnv as a standard it plans to adopt. Model support and actual training resources still require separate discovery; do not keep presenting weight availability as unknown after verifying the release.
