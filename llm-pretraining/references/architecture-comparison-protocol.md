# Colab-First Architecture Comparison Protocol

Reference for `llm-pretraining`. Use this whenever comparing a non-standard architecture (hybrid, SSM, looped, diffusion, micro-MoE, low-bit) against a dense SLM baseline.

## 1. Freeze the Shared Contract
1. **Data stream:** One frozen tokenizer + vocab size, EOS/document boundary policy, shard manifest, shuffle seed, packing contract, and document-family holdout split. Use the identical ordered stream so budget stops see exact prefixes of the same data.
2. **Evaluation:** Pin harness commit, task revisions, templates, decoding settings, and seeds. Because autoregressive CE loss and diffusion denoising loss are not directly comparable, use common task accuracy, execution success, and (where a valid likelihood estimator exists) bits per byte with estimator uncertainty disclosed.
3. **Optimization:** Hold effective tokens/update, sequence buckets, precision policy, optimizer family, and LR/warmup tuning budget identical across all compared architectures. Never tune one arm harder than the control.

## 2. Three-Axis Fair Matching

Report parameter counts (total, non-embedding, resident, active) as descriptors only — match architectures on **all three** operational axes:

| Axis | How to Match | Mandatory Metrics |
| --- | --- | --- |
| **1. Training FLOPs** | Interpolate curves at equal cumulative FLOPs (1 MAC = 2 FLOPs), counting forward+backward, vocab head, attention/scans/convs, loop iterations, diffusion passes, routed experts, and activation recomputation explicitly (plus an equal-token diagnostic). | Val quality vs. FLOPs, tokens consumed, useful model FLOPs vs. total executed FLOPs. |
| **2. Training Wall Time** | Same Colab GPU SKU & software stack, equal elapsed budgets, interleaved/repeated runs. Report steady-state synchronized step time separately from cold setup/compile/checkpoint time. | Quality vs. wall clock, median/p95 step time, useful tok/s, compile cost. |
| **3. Inference KV/State Memory** | Fix dtype, batch, context length, and output length; sweep global layers / KV heads / SSM state dim to compare under identical persistent state-memory caps. Include KV cache (`~2 * B * L_retained * kv_heads * head_dim * bytes`), conv buffers, SSM/matrix states, and loop/drafter caches. | Persistent state bytes, resident weight bytes, peak VRAM, TTFT, prefill/decode tok/s, p50/p95 latency, OOM points. |

## 3. Colab Scaling Ladder & Promotion Gates

| Rung | Budget & Scope | Promotion Gate |
| --- | --- | --- |
| **~50M Bring-Up** | Ctx 512-1024, 5-20M tokens. Dense GQA vs. 1-2 challengers (e.g., short-conv/GQA, Gated DeltaNet/GQA). | Finite grads, FP32 reference forward/backward parity, packed boundary & recurrent-step parity, passing kernel profile, and synthetic MQAR signal. |
| **~150M-300M Comparison** | Promote <=2 challengers + dense control. Ctx 1K-2K (4K if feasible), 2-3 seeds for finalists. | Reproducible Pareto win on FLOPs, wall time, or state-capped quality + multi-needle recall without short-context regression. |
| **~1B Target / Continuation** | 1 finalist vs. dense control. Short compute-matched scratch run OR equal-budget continuation from a shared checkpoint (label scratch vs. continuation vs. LoRA separately). | Verified quality at target context under equal state cap + real measured speed/memory win on target deployment device. |

## 4. GPU Kernel & `torch.compile` Reality Gate

1. **Device match:** Never treat cross-GPU runs (e.g., L4 vs. A100 vs. T4) as an architecture ablation. Verify `sm_XX`, BF16/FP16 support, and FlashAttention / `fla` Triton / grouped-GEMM dispatch on the exact VM.
2. **Eager vs. compiled parity:** Profile forward, backward, and batch-1 decode on every target length bucket. Test `torch.compile(fullgraph=True)` and inspect `TORCH_LOGS="graph_breaks,recompiles"` to catch data-dependent routing, scalar `.item()` syncs, or shape-guard churn.
3. **Honest fallback labeling:** If a new mixer lacks a fused kernel on the assigned Colab GPU and runs in eager PyTorch, record it as a *reference-implementation timing* rather than attributing Python fallback overhead to the architecture itself.

## 5. Long-Context & Associative Recall Gate

Perplexity alone hides memory compression failures in SSMs and linear-attention models. Test at 512, 2K, and 8K (plus longer lengths after extension):
- **Zoology / MQAR (Multi-Query Associative Recall):** Sweep number of KV pairs, query distance, distractor similarity, and key overwrites.
- **RULER:** Single-needle, multi-needle, and variable-tracking/aggregation tests.
- **Grounded long QA + short-context control:** Include unanswerable cases and always retain a short-context eval slice to catch regressions from removing global attention layers.

## Sources

- [Zoology / MQAR (arXiv:2312.04927)](https://arxiv.org/abs/2312.04927)
- [NVIDIA RULER](https://github.com/NVIDIA/RULER)
- [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness)
- [PyTorch `torch.compile(fullgraph=True)`](https://docs.pytorch.org/docs/stable/compile/programming_model.fullgraph_true.html)
- [FlashAttention](https://github.com/Dao-AILab/flash-attention)
