# Training-Inference Mismatch (TIM) & Single-GPU Colocation

Reference for `llm-training-workflows`. Rollout engines (vLLM / SGLang) and trainers (PyTorch / FSDP2) diverge due to floating-point non-associativity, quantized KV/weights, batch kernel differences, and policy staleness. Unchecked TIM creates hidden distillation drift toward the biased sampler that can collapse RL training.

## 1. Three-Logprob Instrumentation (Every Update)
For every sampled action token, record exact token IDs/masks, sampler version, temperature/filters, and three log-probabilities:
- `b = log q_behavior` (actual rollout sampler at behavior weights),
- `o = log p_trainer(sampler_weights)` (trainer forward on the **same** behavior weights -> `o - b` isolates pure **engine/numerics mismatch**),
- `c = log p_current` (current learner -> `c - o` isolates **policy lag**, `c - b` is total off-policy gap).

**Mandatory diagnostics:**
- Signed mean and absolute p50/p95/p99/max of `o - b` and `c - b`.
- Non-negative sampled drift diagnostic `mean(exp(o - b) - 1 - (o - b))` (estimates `KL(q || p_old)` under matching support; keep separate from reference-policy KL).
- Fraction of ratios `w = exp(c - b)` outside `[0.8, 1.2]` and `[0.5, 2.0]`, plus normalized **Effective Sample Size** `ESS = (sum w)^2 / (N * sum w^2)`.
- **Triage alarm:** Investigate immediately if >5% of ratios fall outside `[0.8, 1.2]` or `ESS < 0.5` (empirically motivated starting threshold; always inject a controlled weight-lag/quant shift first to confirm sensors respond). Use an unfiltered (`top_p=1.0`) debug control to separate support truncation from engine drift.

## 2. Mitigation Ladder (Align First, Then Correct)

| Strategy | Mechanism & Tradeoff |
| --- | --- |
| **1. Engine & Precision Alignment (baseline)** | Start synchronous with native `generate` or matched dtype, unquantized KV cache, verified adapter sync, FP32 log-softmax, and eval-mode dropout off. Fixes template/weight-sync bugs before adding estimators. |
| **2. TIS / MIS / IcePop** | Detached importance weights: **TIS** `min(w, C)` (pilot `C=2.0`) or **MIS / veRL IcePop** `w * 1[l <= w <= u]` (pilot `[0.5, 2.0]`). Track masked/retained token fraction, ESS, and length skew (do not silently drop zero-weighted tokens from the loss denominator without documenting it). |
| **3. Score Centering (SC) / Regularized SC** | Replaces `grad log p(a|h)` with `grad log p(a|h) - E_{v~q(.|h)}[grad log p(v|h)]` (using detached behavior probs, e.g., top-k `k=32/128` + tail check) to cancel persistent engine drift without IS variance explosion; composes with TIS/MIS and explicit lag resyncs. **RSC** adds reverse KL toward the behavior policy. Validate on a full-vocab audit batch first. |

## 3. Single-GPU Colab Colocation Patterns

- **Native first:** For 0.5B-1.5B or **any non-standard/custom SLM architecture**, start with eager/compiled PyTorch native `generate` (zero engine mismatch, zero vLLM architecture blockers).
- **TRL + vLLM colocate (supported dense/standard SLMs):** Enable `use_vllm=True`, `vllm_mode="colocate"`, `vllm_enable_sleep_mode=True`, `TP=1`, conservative `vllm_gpu_memory_utilization=0.25-0.35`. Note vLLM sleep level 1 offloads weights + drops KV cache; level 2 discards both and requires reload. Smoke a full `generate -> score -> update -> sync_weights -> generate` cycle and confirm rollout 2 uses updated weights.
- **Unsloth GRPO / veRL:** Pin exact package versions and compare native logprobs & adapter sync before long runs. Note Ray worker overhead in veRL can squeeze single-GPU Colab sessions — reserve veRL/OpenRLHF for multi-GPU or dedicated runs unless profiled clean on Colab A100/H100/G4.

## Sources

- [Score Centering Stabilizes Off-Policy RL (arXiv:2609.20807)](https://arxiv.org/abs/2609.20807)
- [Origin and Evolution of Training-Inference Mismatch (arXiv:2610.40945)](https://arxiv.org/abs/2610.40945)
- [Regularized Score Centering (arXiv:2611.21791)](https://arxiv.org/abs/2611.21791)
- [vLLM Colocation & Sleep Mode](https://huggingface.co/blog/vllm-colocate)
- [TRL GRPOTrainer](https://huggingface.co/docs/trl/grpo_trainer) · [veRL Docs](https://verl.readthedocs.io/)
