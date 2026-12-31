# Base SLM Recipes, Optimizers, Schedules & Scaling

Reference for `llm-pretraining`. All numerical settings are starting pilot baselines; verify throughput, memory, and stability on the assigned GPU before scaling.

## 1. Colab-Sized Dense SLM Starting Configurations

Baseline architecture: pre-RMSNorm, causal GQA, RoPE, SwiGLU (FFN width ~`8d/3`), tied input/output embeddings, head dim 64-128, pinned tokenizer (e.g., 16K-49K vocab).

| Size Band | Example Shape & Runtime | Seed Training Config |
| --- | --- | --- |
| **~50-150M** | `12L x 576` (~57M) or `16L x 768` (~126M). Colab L4/T4, ctx 512-1024, microbatch 2-8 | 32,768 tokens/update via grad accum, AdamW peak `6e-4`, 100-200 warmup steps, 50-200M tokens for proxy comparisons |
| **~0.3-1B** | `20L x 1152` (~337M) or `24L x 1792` (~954M). L4/A100, ctx 1024-2048, microbatch 1-4 + activation ckpt | 65,536 tokens/update, AdamW peak `3e-4`, 200 warmup steps, 100-500M tokens for recipe/continuation comparisons |
| **~1.5-3B** | `28L x 2560` (~2.24B) or `32L x 2816` (~3.09B). A100/H100 80 GB or G4 96 GB (or 2-4 GPU FSDP2) | 65,536-131,072 tokens/update, peak `2e-4`, 100-200 warmup steps, 50-250M token continuation or pilot |

**Budget reality check:** `wall_hours ~= useful_tokens / sustained_useful_tok_per_sec / 3600`. At 20k useful tok/s, 200M tokens take ~2.8 h while 60B tokens take ~833 h before restarts. Ordinary FP32-master AdamW + grads requires ~16 bytes/param before activations (~48 GB for 3B).

## 2. Optimizer Partitioning & Scaling (AdamW vs. Muon vs. SOAP)

- **AdamW baseline:** `betas=(0.9, 0.95)`, `eps=1e-8`, global grad clip `1.0`, decoupled weight decay `0.1` on 2D hidden matrices. Put biases, norms, scalar gains, residual scales, gating/timing vectors, and tied embeddings in a `wd=0.0` group (if untied, ablate readout decay `0.01-0.1`). Log per-group `lr * wd` and `update_rms / weight_rms`.
- **Muon split:** Route validated 2D hidden linear projections (`Q/K/V/O`, MLP `up/gate/down`) to Muon; keep embeddings, `lm_head`, 1D tensors, routers, and unvalidated conv/SSM state tensors on AdamW. Deduplicate tied/shared parameters by `id(p)` before grouping and assert groups are disjoint and cover 100% of `requires_grad` params. Split or explicitly validate fused QKV / stacked MoE expert matrices before applying Newton-Schulz orthogonalization.
- **Muon LR & decay scaling trap:** For `[fan_out, fan_in]` weights:
  - PyTorch's `match_rms_adamw` multiplies updates by `0.2 * sqrt(max(fan_out, fan_in))` -> start Muon peak LR at `0.5x / 1x / 2x` AdamW hidden LR.
  - Original scaling multiplies by `sqrt(max(1, fan_out / fan_in))` -> for a `4096 x 1024` matrix, the two conventions differ by **6.4x** (`12.8` vs `2.0`). Always verify matrix orientation and decoupled weight-decay shrinkage (`lr_t * wd`) on the exact installed Muon code! Initial PyTorch defaults: `momentum=0.95`, `ns_steps=5`.
- **SOAP trial:** Apply to 2D hidden matrices, keep the rest on AdamW, sweep `0.5x / 1x / 2x` AdamW peak, start preconditioner refresh every 10 steps with max preconditioned dim capped (e.g., `2048`), and promote only if loss vs. wall-clock time beats AdamW/Muon within peak memory limits.
- **Batch-size changes:** Keep schedule horizon measured in **tokens**, not steps. When scaling token batch size by `k`, sweep `1x` and `sqrt(k)` LR on a short pilot and verify cumulative decoupled decay `prod(1 - lr_t * wd)`.

## 3. WSD Schedule, Overtraining & µP Transfer

- **WSD (Warmup-Stable-Decay):** Warmup ~1-3% of tokens -> stable plateau for 80-90% -> decay final 10-20% to `f_min` (e.g., `0.05 * peak`). Decay formula `lr = peak * (f_min + (1 - f_min) * g(u))` for cooldown fraction `u in [0, 1]`, comparing `g(u) = 1 - sqrt(u)` (strong in short 10-20% cooldowns) against linear `1 - u` and cosine `(1 + cos(pi*u))/2`.
- **Colab plateau branching:** Save a complete resumable checkpoint at plateau (e.g., 170M tokens), branch cheap 30M-token cooldown arms to compare data mixes, and keep the plateau checkpoint to extend to 400M+ tokens later without restarting from scratch.
- **Compute-optimal vs. inference-optimal budgets:** Chinchilla (`~20N` tokens) minimizes training FLOPs, whereas SLMs deployed at high query volume benefit from overtraining (`50N-100N+` tokens at smaller width). Fit loss curves at 20x/50x/100x tokens on small proxies and evaluate `train_cost + expected_requests * measured_serving_cost`.
- **µP coordinate check:** Construct width ladder (e.g., `d=384, 768, 1536`) with fixed depth, head dim, and data stream. Verify layerwise activation and update RMS remain width-invariant over steps 1, 4, and 16 before transferring optimal base LR (`0.5x/1x/2x` sweep). Re-run coordinate checks whenever changing optimizer (e.g., Muon), depth, or recurrent/hybrid blocks.

## Sources

- [DeepSeek-V3 Technical Report (arXiv:2412.19437)](https://arxiv.org/abs/2412.19437)
- [Muon Is Scalable for LLM Training (arXiv:2502.16982)](https://arxiv.org/abs/2502.16982)
- [PyTorch Muon Docs](https://docs.pytorch.org/docs/stable/generated/torch.optim.Muon.html)
- [SOAP Optimizer (arXiv:2409.11321)](https://arxiv.org/abs/2409.11321)
- [MiniCPM & WSD (arXiv:2404.06395)](https://arxiv.org/abs/2404.06395)
- [Scaling Laws & Compute-Optimal Training Beyond Fixed Horizon / 1-sqrt WSD (arXiv:2405.18392)](https://arxiv.org/abs/2405.18392)
- [Tensor Programs V / µP (arXiv:2203.03466)](https://arxiv.org/abs/2203.03466)
- [Chinchilla (arXiv:2203.15556)](https://arxiv.org/abs/2203.15556)
- [Scaling Inference-Efficient Language Models (arXiv:2501.18107)](https://arxiv.org/abs/2501.18107)
- [ST-MoE Router z-loss (arXiv:2202.08906)](https://arxiv.org/abs/2202.08906)
