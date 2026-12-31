# Multi-Turn Tool-Use RL Trajectories & Sandbox Isolation

Reference for `rl-environment-training`. Covers agentic SLM/LLM tool environments, collector-to-learner contracts, and async staleness bounds.

## 1. Sandbox Isolation & Verifier Controls
- Run each rollout sibling in an isolated, disposable session with synthetic or approved fixtures, independent seed/reset, zero external network, zero production credentials, and hard caps on tool calls, wall clock, memory, and writable paths.
- Keep oracle state and grader logic completely outside model-visible observations.
- Validate every dispatched tool call against the live schema and episode state (issued IDs, argument types, duplicate JSON keys, prerequisite authorization, actual tool results). Allow alternative valid plans rather than brittle exact-trace matching unless intentionally constrained.
- **Pre-training control suite:** (1) known-good oracle passes (including legitimate positive behavior so a deny-all policy cannot score well on negative checks alone), (2) no-op fails, (3) plausible-wrong / fabricated-completion / stale-auth / rejected-enumeration controls fail, (4) **reset-after-oracle** (run no-op immediately after oracle in the same worker -> must fail, proving clean isolation).
- Score verified terminal outcomes first; add step-level validity or bounded turn filtering only as an explicit ablation and audit whether shaping induces unnecessary extra calls. Gate any efficiency bonus strictly on verified success and complete episode-wide counters — count reasoning across retries and preambles, and verify deliberation has not migrated into tool payloads or visible answers. Track first-choice validity, invalid calls, missing-usage/infra failures, turns, and terminal completion separately.

## 2. Collector-to-Learner Contract & Observation Masking
Persist per episode: `world_id`, `seed`, `env_revision`, `sampler_checkpoint`, decoding params, rendered `input_ids`, explicit `action_mask` (1 = model-generated tokens + emitted EOS; 0 = system/user/tool-observations/padding), `behavior_logprobs`, termination/truncation reason, verified rewards, and sibling group IDs.
- **Strict observation masking:** Decode masked vs. unmasked spans and assert **zero** policy loss or importance-ratio contribution from user prompts, tool outputs, environment messages, and padding (they remain in forward context without detaching contextual conditioning).
- Retain template-required within-turn `reasoning_content` and assert one real benign tool dispatch round-trips `collector -> mask -> gradient update -> fresh-checkpoint replay`.

## 3. Async Rollouts & Environment Bring-Up (Harbor / Verifiers)
- Start **synchronous** (`lag = 0`). When introducing async collectors, start at `max_off_policy_steps = 1`, check policy version lag at learner consumption, drop or regroup stale siblings cleanly, and log rejected-trajectory rate and length/difficulty skew. Pass sampler-to-trainer probability correction (`TIS/MIS/IcePop/Score Centering`) to `llm-training-workflows`.
- For Harbor, Verifiers, or custom agent labs: pin container images and dependencies, verify separate execution vs. grading with oracle/no-op/plausible-wrong/reset-after-oracle probes, and treat hosted API rollouts as offline trace/preference data — online RL requires a trainable policy with versioned weight refresh.
