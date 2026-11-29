# Colab Accelerators, Compute Units & SLM Sizing

Reference for `colab-training-operations`. Treat the sizing bands as planning estimates. Verify accelerator availability, the account's current compute-unit rate, and peak memory on the assigned runtime before committing a full run.

## 1. Accelerator Capability & SLM Sizing Matrix

Assumes single-device dense decoder-only SLMs, ~1k–2k context, microbatch 1 with gradient accumulation, memory-efficient attention, and activation checkpointing as needed. Full FT assumes mixed-precision AdamW without CPU offload; LoRA assumes 16-bit frozen base; QLoRA assumes 4-bit NF4 base + 16-bit compute; RLVR assumes PEFT, bounded completions, small rollout groups, and measured trainer/rollout coexistence.

| Runtime | VRAM & Arch | Native BF16 / FP8 / TF32 | FlashAttention & `torch.compile` | Scratch Pretraining | Full FT / LoRA / QLoRA | Single-Device RLVR / GRPO |
| --- | --- | --- | --- | --- | --- | --- |
| **T4** | 16 GB (~15 GiB visible), `sm_75` | No / No / No (use FP16 + GradScaler) | No mainline FA2/FA3; use SDPA fallback. Eager default (upstream Triton starts at `sm_80`) | 50–300M routine; ~0.5B tight | 0.5B / 0.5–3B / 0.5–8B (tight at top) | 0.5B native generation; treat vLLM/SGLang colocation as experimental |
| **L4** | 24 GB (~22.5 GiB visible), `sm_89` | Yes / Yes / Yes | FA2 + Inductor supported; no Hopper FA3 | 50–500M routine; 1B with checkpointing | 0.5–1B / 0.5–7B (8B tight) / 0.5–8B | 0.5–1B routine; 1–3B with short rollouts + sleep mode |
| **A100 40 GB** | 40 GB HBM, `sm_80` | Yes / No / Yes | FA2 + Inductor supported; no FA3 | 50M–1B | 0.5–1.5B (~2B tight) / 0.5–8B / 0.5–8B | 0.5–3B starting band; 7–8B requires sleep/offload probe |
| **A100 80 GB** | 80 GB HBM, `sm_80` | Yes / No / Yes | FA2 + Inductor supported; no FA3 | 50M–1B+ (high activation headroom) | 0.5–3B (~4B tight) / 0.5–8B / 0.5–8B | 0.5–8B PEFT with bounded rollouts |
| **H100** | 80 GB HBM, `sm_90` | Yes / Yes / Yes | FA2, FA3 (CUDA >=12.3, rec >=12.8), Inductor | 50M–1B+ (compare tokens/CU vs A100/G4) | 0.5–3B (~4B tight) / 0.5–8B / 0.5–8B | 0.5–8B PEFT with bounded rollouts |
| **G4 (RTX PRO 6000 Blackwell)** | 96 GB, `sm_120` | Yes / Yes / Yes | Probe `sm_120` wheels/Triton; FA4 path or tested FA2/SDPA; qualify Inductor on exact image | 50M–1B+ | 0.5–4B (~5B tight) / 0.5–8B / 0.5–8B | 0.5–8B PEFT after qualifying rollout backend wheels for `sm_120` |
| **TPU v5e-1** | 16 GiB HBM | Yes / No / n/a | JAX `jit` or `torch_xla` (`openxla`), XLA attention | 50–300M (~0.5B tight) | ~0.5B / small XLA adapters / separate TPU quant path | Outside single-GPU rollout recipe |
| **TPU v6e-1** | 32 GiB HBM | Yes / HW yes (qualify stack) / n/a | JAX/XLA with static/packed shapes to avoid recompiles | 50M–1B | 0.5–1B (~1.5B tight) / up to 7–8B XLA adapters | Outside single-GPU rollout recipe |

## 2. Compute-Unit Economics & Session Clocks

1. Measure `CU_rate` with the target runtime as the sole active session (`colab usage` or **Connect -> View resources**).
2. Measure sustained `useful_tokens_per_sec` after warmup/compile on real packed batches.
3. Compute `session_CU = CU_rate * (setup_h + train_h + checkpoint_and_export_h)` and rank candidate GPUs by **useful tokens per CU**.
4. Check the current runtime limits for the account's plan. Cap training chunks below the applicable limit and use verified checkpoints to recover from earlier disconnects.

## 3. Quick Memory & Rollout Colocation Arithmetic

- **Ordinary mixed-precision AdamW (FP32 master + 2 FP32 moments + grads):** ~16–18 bytes/param before activations, logits, and allocator slack (~16–18 GB for 1B; ~48–54 GB for 3B; ~128–144 GB for 8B).
- **BF16 LoRA:** ~2 bytes/param frozen base + trainable adapter/optimizer state + activations.
- **QLoRA (NF4):** ~0.5 bytes/param quantized base + scales + unquantized layers (embeddings/head/norms) + dequant workspace + adapters + activations.
- **Probe through `optimizer.step()`:** AdamW allocates moment tensors lazily on step 1, so forward/backward fit alone does not prove step-1 fit.
- **Single-GPU RLVR colocation gate:**
  - Account for policy weights + rollout engine weights + reference/reward copies (if any) + KV cache (`~2 * layers * kv_heads * head_dim * cached_tokens * bytes`) + logprobs + trainer state.
  - Prefer CPU-based executable verifiers to eliminate GPU contention.
  - With TRL + vLLM `colocate` + `vllm_enable_sleep_mode=True` (start `vllm_gpu_memory_utilization=0.25-0.35`) or veRL hybrid workers, smoke a full `generate -> score -> update -> weight_sync -> generate` cycle and verify step 2 reflects updated weights and invalidated KV cache. Fall back to eager native `generate` if a custom/non-standard architecture breaks vLLM parity.

## Sources

- [Colab FAQ & Resource Limits](https://research.google.com/colaboratory/faq.html)
- [Google Colab CLI](https://github.com/googlecolab/google-colab-cli)
- [NVIDIA Transformer Engine Precision Support Matrix](https://docs.nvidia.com/deeplearning/transformer-engine/support_matrix.html)
- [FlashAttention Upstream](https://github.com/Dao-AILab/flash-attention)
- [Hugging Face Model Memory Anatomy](https://huggingface.co/docs/transformers/model_memory_anatomy)
- [vLLM Colocation & Sleep Mode](https://huggingface.co/blog/vllm-colocate)
