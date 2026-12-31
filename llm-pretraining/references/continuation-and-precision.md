# Mid-Training Annealing, Long-Context Extension & Low-Precision Audits

Reference for `llm-pretraining`.

## 1. Mid-Training / Annealing Branches
- Fork from a verified WSD plateau checkpoint containing weights, optimizer state, scheduler state, RNG, and exact data cursor. Run a short uninterrupted vs. resumed control before branching.
- Always compare your candidate annealing blend against a **baseline-mixture continuation control** at identical additional tokens and identical decay schedule (otherwise LR cooldown gains masquerade as data gains).
- **Starter 20-50M-token Colab annealing arm (by emitted token share):** 50% baseline replay, 20% verified math, 20% runnable/reviewed code, 10% deduplicated verified reasoning/synthetic textbooks. Enforce deterministic source precedence, family-level deduplication against evals, and a general/short-context retention slice.

## 2. Long-Context Extension (4K -> 16K / 32K+)
- **Staged ladder:** Pilot 4K -> 8K/16K before 32K. Verify model and serving configs agree on RoPE base frequency (`theta`), scaling type, and original context length.
- **Starter retention mixes (by useful tokens):**
  - 4K -> 16K: 50% <=4K replay, 25% 8K, 25% genuine 16K documents.
  - 4K -> 32K: 40% <=4K replay, 30% 8-16K, 30% genuine 32K documents.
- Compare plain RoPE base-theta increases (e.g., `10k -> 100k` or SmolLM3-style `1.5M/5M`) and **YaRN** (`original_max_position_embeddings=4096`, `factor=4`, verifying attention temperature scaling) independently on identical data.
- **Packed cross-document isolation:** Require block-diagonal causal masks (`same_segment(i,j) && j <= i`) or varlen `cu_seqlens`, per-segment `position_ids` resets, masked first-token targets at segment boundaries (or within-segment BOS), and explicit **state resets** for conv/SSM/recurrent layers. Validate using `dataset-ingestion-and-conversion/scripts/preflight_data.py`.
- Evaluate short-context retention, position-swept retrieval (MQAR / RULER), and real long-context reasoning — accepting longer prompts without OOM only proves capacity, not comprehension.

## 3. Low-Precision Pretraining Checks (BF16 & FP8)

| Precision Area | Required Probe & Promotion Gate |
| --- | --- |
| **BF16 writeback at low LR** | Keep FP32 master weights + FP32 Adam state with BF16 autocast as the reference. Before adopting in-place BF16 storage, measure `unchanged_fraction` (`delta != 0 && after == before`) and `nextafter` spacing over 32-64 steps at peak and decay LRs (excluding frozen/inactive weights). Compare 256-512 update branches across nearest writeback, stochastic rounding, and FP32 master weights on held-out validation — note that Shang (arXiv:2607.09800v5, Nov 2026) showed high unchanged-entry counts alone do not reliably choose a rounding policy! |
| **FP8 / MXFP8** | Verify exact GPU hardware support first: A100 = BF16 baseline; L4 (`sm_89`) = TE per-tensor FP8 (cuBLASLt dependent); H100 (`sm_90`) = per-tensor + block-scaled FP8; Blackwell (`sm_120`/datacenter) = MXFP8 where kernels are qualified. Quantize hidden GEMMs first; keep optimizer states, norms, reductions, attention softmax, loss, output head, and MoE routers in higher precision. Log amax histories, saturation/underflow rates, 1-step layer error, and 100-500 step BF16 vs. FP8 validation parity. Promote only on matched quality + real wall-time speedup. |

## Sources

- [YaRN (arXiv:2309.00071)](https://arxiv.org/abs/2309.00071)
- [DeepSeek-V3 Technical Report (arXiv:2412.19437)](https://arxiv.org/abs/2412.19437)
- [Predicting Lost Updates Is Not Enough to Choose a Rounding Policy (arXiv:2607.09800v5)](https://arxiv.org/abs/2607.09800v5)
- [NVIDIA Transformer Engine Precision Matrix](https://docs.nvidia.com/deeplearning/transformer-engine/support_matrix.html)
- [SmolLM3 Release Blog](https://huggingface.co/blog/smollm3)
