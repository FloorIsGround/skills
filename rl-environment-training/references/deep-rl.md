# Classical & Deep RL Control Invariants

Reference for `rl-environment-training`. Applies to PPO, SAC, TD3, and vectorized simulators (Gymnasium, EnvPool, MJX, Isaac Lab).

## 1. Algorithm Baselines & Vector APIs
- **PPO (with critic):** Primary on-policy baseline for parallel vectorized environments. Starting defaults: `GAE lambda=0.95`, orthogonal init with small policy-head gain (`0.01`), value clipping or Huber loss, and gradient clipping (`0.5`).
- **SAC / TD3:** Continuous-control off-policy baselines (SAC for entropy-regularized exploration; TD3 for deterministic actors). Measure env steps, update-to-data (UTD) ratio, wall time, and deterministic eval policy separately.
- Always verify the exact auto-reset and final-observation wrapper behavior of the installed Gymnasium / vector API version before training.

## 2. Exact Terminated vs. Truncated & Auto-Reset Fixture

TD residual: `delta = r + gamma * (1 - terminated) * V(final_next_obs) - V(obs)`.
- Zero bootstrap **only** on true `terminated` (or an intrinsic task horizon exposed as part of the Markov state).
- **Bootstrap** external time-limit `truncated` transitions using the **pre-reset** `final_next_obs`, and **cut GAE recursion** at both `terminated` and any `truncated` reset.
- At a non-terminal rollout-buffer boundary, bootstrap `V(next_obs)` normally.

**Hand-checked sanity fixture (`r=1.0, gamma=0.9, V(obs)=0.5, V(final_obs)=2.0, V(reset_obs)=100.0`):**
- True termination (`terminated=True`): target = `1.0`, `delta = 0.5`.
- Time-limit truncation (`terminated=False, truncated=True`): target = `1.0 + 0.9 * 2.0 = 2.8`, `delta = 2.3` (GAE stops propagating across reset).
- Buggy auto-reset leak (using `reset_obs`): target = `91.0` — catastrophically corrupts returns.
Run this 2-transition numeric unit test on your rollout buffer before any training run.

## 3. Normalization, Diagnostics & Multi-Seed Rigor
- **Observation & reward scaling:** Clip normalized observations only as specified, persist running mean/var in checkpoints, and **freeze** stats during evaluation. If scaling rewards, divide by running-return standard deviation (never subtract mean, which changes stopping/survival incentives) and always log raw unscaled episode returns.
- **Core diagnostics:**
  - **Critic Explained Variance:** `EV = 1 - Var(y - V) / Var(y)` (on meaningful target variance). Persistently `EV <= 0` indicates broken value targets, normalization, or learning rate.
  - Also track value loss, approx KL, clip fraction, policy entropy, action saturation at bounds, and return stratified by episode length.
- **Statistical reporting:** Run **3-5 independent training seeds** with pinned evaluation seeds and deterministic eval protocol; report per-seed curves plus **IQM (interquartile mean)** and stratified bootstrap CIs across tasks.

## Sources

- [PPO (arXiv:1707.06347)](https://arxiv.org/abs/1707.06347) · [SAC (arXiv:1801.01290)](https://arxiv.org/abs/1801.01290) · [TD3 (arXiv:1802.09477)](https://arxiv.org/abs/1802.09477)
- [Deep RL at the Edge of the Statistical Precipice / IQM (arXiv:2108.13264)](https://arxiv.org/abs/2108.13264)
- [Gymnasium Handling Time Limits](https://gymnasium.farama.org/main/tutorials/handling_time_limits/)
