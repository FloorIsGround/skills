---
name: rl-environment-training
description: "Train RL policies in simulators or tool environments."
license: MIT
metadata:
  author: FloorIsGround
  version: "0.1.0"
  hermes:
    category: mlops
    tags: [mlops, reinforcement-learning, ppo, sac, td3, simulation, multi-turn, tool-use, sandboxes]
    related_skills: [llm-training-workflows, ai-benchmark-design, distributed-training, training-experiment-methodology]
---

# RL Environment & Multi-Turn Trajectory Training

Own multi-step environment interaction, episode termination/truncation semantics, sandboxed tool-use rollouts, observation token masking, credit assignment, and async rollout staleness bounds. Covers both classical/deep RL (PPO, SAC, TD3, vectorized simulators) and multi-turn agentic LLM/SLM tool RL. Hand LLM-specific policy-gradient losses and sampler-to-trainer ratio corrections (GRPO/DAPO/TIM/Score Centering) to `llm-training-workflows`, and standalone evaluation-only environments to `ai-benchmark-design`.

## When to Use

- Training classical/deep RL policies (PPO, SAC, TD3) in Gymnasium, EnvPool, MJX, Isaac Lab, or custom vectorized simulators.
- Building multi-turn tool-calling or coding/agentic RL environments and rollout collectors for SLMs/LLMs.
- Debugging critic divergence, auto-reset bootstrap corruption, observation-token loss leakage, sandbox state bleed, or async policy staleness.
- Setting up Harbor, Verifiers, or custom local sandbox environments before online policy optimization.

## Procedure

### 1. Freeze the environment, reset, and schema contract
- Version the environment, verifier, observation/action schemas, true terminal states, external time-limit cutoffs, and reset semantics.
- For vectorized simulators with auto-reset, explicitly capture the **true pre-reset final observation** (`final_observation` / version-specific info key) before the wrapper overwrites `obs` with the new episode's initial state (`references/deep-rl.md`).
- For tool-use environments, isolate filesystem, process state, and seeds per rollout; disable external network and secrets; keep oracle state and grader internals strictly outside model observations (`references/tool-trajectories.md`).

### 2. Verify environment & rewards with adversarial controls before training
Run deterministic scripted probes before launching any policy optimization:
- **Known-good oracle** -> achieves expected positive reward;
- **No-op & plausible-wrong actions** -> fail cleanly;
- **Reset-after-oracle test** -> rerun no-op immediately after an oracle run in the same worker to prove zero state leakage across episodes;
- **Boundary & hack tests** -> time-limit truncation vs. true termination, invalid tool schemas, duplicate keys, guessed IDs, stale authorization, excessive retries, and unfinished output.

### 3. Enforce exact value-target and token-masking invariants
- **Classical / Deep RL (`references/deep-rl.md`):**
  - TD target: `r + gamma * (1 - terminated) * V(final_next_obs)` — zero bootstrap **only** on true `terminated`, **always** bootstrap external time-limit `truncated` transitions using the pre-reset observation, and cut GAE recursion at any episode reset.
  - Normalize observations with clipped running stats and **freeze** those stats during evaluation. Scale rewards by running-return standard deviation (never shift reward mean, which distorts episode-length incentives).
- **Multi-turn Agentic / Tool Token RL (`references/tool-trajectories.md`):**
  - Record exact policy-generated spans vs. environment/tool observation spans.
  - **Mask 100% of user, system, environment, tool-output, and padding tokens out of policy loss and ratio statistics** while keeping them in forward context. Supervise eligible assistant reasoning/tool/answer tokens and emitted EOS.
  - Assert one real benign tool call round-trips through `collector -> loss mask -> gradient update -> fresh-checkpoint replay`.

### 4. Bound rollout lag and policy staleness
- Always start **synchronous** (lag = 0) to verify environment rewards and learner updates cleanly.
- When moving to async rollout queues, attach policy version and behavior logprobs to every trajectory, start with `max_off_policy_steps = 1`, re-check lag at learner consumption, and reject/regroup stale sibling trajectories while logging rejection rate and difficulty/length skew. Hand sampler-vs-trainer probability correction to `llm-training-workflows`.

### 5. Evaluate across seeds and reload the saved policy
- For classical/deep RL, monitor **critic explained variance** (`EV <= 0` means the critic is broken/diverging), approx KL, clip fraction, entropy, action saturation, and return vs. episode length. Run **3-5 independent training seeds** with pinned evaluation seeds and report IQM + stratified bootstrap CIs.
- Always reload the saved policy **and** frozen observation-normalizer state in a fresh process before promotion. Report oracle readiness, rollout collection, actual optimizer updates, and held-out policy evaluation as distinct milestones.

## Pitfalls

- **Zeroing bootstrap on time-limit `truncated` (or bootstrapping on post-reset `obs`):** Silently corrupts value targets and GAE; test a 2-transition hand-calculated fixture (`references/deep-rl.md`).
- **Training policy loss on tool-output tokens:** Teaches the model to predict environment stdout/errors and destabilizes gradients; always decode and inspect masked vs. unmasked spans.
- **Unisolated parallel sandboxes:** Shared `/tmp` files, databases, or env vars let sibling rollouts pass via leftover state from an earlier episode.
- **Claiming RL from an oracle/rollout pass:** Hosted rollouts or passing scripted verifiers prove harness readiness, not model learning.
- **Tuning on 1 seed:** Deep RL variance routinely flips single-seed rankings; require multi-seed evidence before declaring wins.

## Verification Checklist

- [ ] Environment, verifier, and reset/truncation contracts versioned and tested with oracle + no-op + reset-after-oracle controls.
- [ ] Hand-checked 2-transition value/GAE fixture (classical RL) or decoded observation-mask round-trip (tool RL) passed.
- [ ] Critic explained variance (or RLVR reward variance + zero-variance group fraction) and staleness/rejection stats logged.
- [ ] Multi-seed comparison (3-5 seeds for deep RL) or held-out task-family evaluation completed.
- [ ] Saved policy (and observation normalizer if used) reloaded cleanly and re-evaluated.

## References

- [deep rl](references/deep-rl.md) — PPO/SAC/TD3 baselines, hand-checked terminated vs. truncated + auto-reset fixture, normalization/init defaults, critic EV diagnostics, and multi-seed IQM reporting.
- [tool trajectories](references/tool-trajectories.md) — Sandboxed multi-turn tool environments, observation token masking, credit assignment, async staleness caps, and Harbor/Verifiers bring-up checks.
