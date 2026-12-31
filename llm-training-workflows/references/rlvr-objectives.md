# RLVR Objectives, SLM Recipes & Verifier Hygiene

Reference for `llm-training-workflows`. Covers verifiable-outcome RL for SLMs (0.5B-8B) with concrete loss distinctions and failure guards.

## 1. Objective Comparison (GRPO / Dr. GRPO / DAPO / GSPO / CISPO)

For group size `G`, rewards `R_i`, valid action length `L_i`, importance ratio `r_it = exp(log p_cur(a_it) - log p_old(a_it))`, and advantage `A_i`:

| Method | Core Formula & Behavioral Consequence |
| --- | --- |
| **GRPO** | `A_i = (R_i - mean(R)) / (std(R) + eps)`; per-token clipped surrogate averaged *within* each response then across responses. Per-response averaging creates **length bias** (over-weights short responses and pushes incorrect responses longer); `1/std(R)` amplifies noise on near-constant groups. |
| **Dr. GRPO** | `A_i = R_i - mean(R)` (no group SD division) and divide summed valid token terms by `G * max_len` (fixed constant). Eliminates both response-length bias and difficulty-variance distortion. Verify both toggles in your installed trainer. |
| **DAPO** | **Token-level loss mean** (sum eligible token terms / total eligible tokens), **Clip-Higher** asymmetric bounds (paper: `eps_low=0.20, eps_high=0.28` to avoid crushing low-prob exploration tokens), **Dynamic Sampling** (filter/replenish all-0 and all-1 zero-advantage groups), and optional soft overlong length buffer. |
| **GSPO** | Sequence-level geometric mean ratio `exp(mean_t(log p_cur - log p_old))`, clipped once per sequence. Avoids raw product explosion across long sequences. Treat sequence clipping and TIM engine correction separately. |
| **CISPO** | Token mean of `stopgrad(clip(r_it, lo, hi)) * A_i * log p_cur(a_it)`. Bounds update weight without PPO's zero-gradient cutoff on high-ratio positive tokens (verify detached weight with a numeric gradient fixture). |

**Concrete sanity check:** At `r=1.5, A=+1`, DAPO (`eps_high=0.28`) produces **zero** gradient on that token, whereas CISPO (`hi=1.28`) applies `1.28 * grad log p`. For all-0 or all-1 group rewards, outcome-only advantage is exactly 0 — verify this independently of any KL/entropy term.

## 2. Bounded SLM RLVR Starting Recipe (Colab Single-GPU)

- **Pilot setup (0.5B-3B):** `G=4` completions/prompt, 16-32 prompts/update (via grad accum), prompt <=512, completion <=512, temp `0.8-1.0`, `top_p=1.0`, synchronous 1 update pass per rollout, AdamW peak `5e-7-2e-6` (Full FT) or `3e-6-1e-5` (LoRA). Start 50-100 updates to validate stability before scaling `G=8` or length `1024`.
- **Verifier fuzzing (before step 1):** Keep oracle state and grader code outside model observations. Exercise positive controls and adversarial negatives: fabricated completion, malformed/duplicate JSON keys, equivalent math expressions, guessed IDs, stale authorization, timeouts, repeated-answer padding, and unfinished/truncated output.
- **Anti-entropy-collapse guards:** Log per-position entropy, distinct completions per group, fraction of zero-variance groups, low/high clip fractions, ratio tails, and `pass@1` vs. `pass@k` (`1 - C(n-c, k)/C(n, k)`). If entropy and `pass@k` drop while `pass@1` rises: (1) check adapter/sampler sync and lower LR, (2) keep 1 update pass/rollout, (3) ablate DAPO Clip-Higher (`0.20/0.28`) vs. symmetric `0.20`, (4) test small reference KL (`beta=0` vs `0.01`). If groups are mostly all-0/all-1, curate middle-difficulty prompts or warm-start with OPD rather than burning dynamic-sampling budget blindly.
- **Anti-length-hacking guards:** Track correct vs. incorrect length quantiles, EOS rate, and truncation separately. Do not penalize valid detailed answers; if truncations spike, ablate a soft overlong buffer (e.g., linear ramp `0 -> -1` over the final 128 tokens of a 1024 cap) rather than a harsh flat cliff.

## 3. Three-Check Save-Point Gate
1. Score held-out development tasks unseen by the verifier implementation (keep the final test split sealed under `training-experiment-methodology`).
2. Spot-audit high-reward rollouts with an independent checker/human review for reward hacking and false positives.
3. Diff output distributions vs. the prior checkpoint at matched decoding: length, EOS/truncation, repetition, entropy, `pass@1`, and `pass@k`.

## Sources

- [DeepSeekMath / GRPO (2402.03300)](https://arxiv.org/abs/2402.03300) · [DAPO (2503.14476)](https://arxiv.org/abs/2503.14476) · [Dr. GRPO (2503.20783)](https://arxiv.org/abs/2503.20783) · [GSPO (2507.18071)](https://arxiv.org/abs/2507.18071) · [MiniMax-M1 / CISPO (2506.13585)](https://arxiv.org/abs/2506.13585) · [TRL GRPOTrainer](https://huggingface.co/docs/trl/grpo_trainer)
