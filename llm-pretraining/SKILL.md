---
name: llm-pretraining
description: "Design SLM and LLM pretraining and new architectures."
license: MIT
metadata:
  author: FloorIsGround
  version: "0.1.0"
  hermes:
    category: mlops
    tags: [mlops, slm, pretraining, mid-training, architecture, ssm, hybrids, diffusion, moe, muon, wsd]
    related_skills: [dataset-ingestion-and-conversion, distributed-training, colab-training-operations, llm-training-workflows, training-experiment-methodology]
---

# LLM & SLM Pretraining and Architecture Design

Design, pretrain from scratch, continue pretraining, or fairly ablate standard and non-standard Small Language Model (SLM, ~50M-8B) and LLM architectures on Colab or dedicated GPUs. Use `dataset-ingestion-and-conversion` for corpus construction, tokenization, and packing fixtures; `distributed-training` for step parity, sharding, and profiling; and `llm-training-workflows` for post-training (SFT, distillation, DPO, RLVR) or direct weight edits.

## When to Use

- Building a custom SLM from scratch (50M-3B) or designing an architecture ablation against a dense baseline.
- Exploring non-standard or hybrid architectures: gated short-conv + attention (Liquid LFM style), Mamba-2/3, Gated DeltaNet / GLA, RWKV-7, looped/recurrent-depth models, block/masked text diffusion, micro-MoE, native low-bit QAT (BitNet b1.58), or latent/JEPA specialists.
- Adapting publicly documented training recipes or architectural mechanisms to a controlled SLM experiment.
- Selecting optimizers (AdamW vs. Muon vs. SOAP), schedules (WSD vs. cosine), overtraining budgets, mid-training annealing blends, long-context RoPE/YaRN extension, or BF16/FP8 precision policies.

## Procedure

### 1. Freeze the baseline, tokenizer, and operating envelope
- Establish a known-good dense baseline first: pre-RMSNorm, causal GQA, RoPE, SwiGLU, tied embeddings (for small models), and an eager FP32/BF16 reference.
- Freeze one tokenizer/vocab, ordered document stream, packing/boundary mask contract, and evaluation suite across every compared arm. For cross-architecture comparisons, use the three-axis protocol in `references/architecture-comparison-protocol.md`:
  1. **Matched training FLOPs** (exact counted FLOPs including vocab projection, attention/scans/loops/routing, and recompute — not naive `6ND`), plus equal-token diagnostic;
  2. **Matched training wall time** on the same GPU tier and software stack;
  3. **Matched inference KV/state memory** (exact persistent bytes across KV cache, conv buffers, SSM/matrix states, and loop caches).

### 2. Choose and isolate architectural hypotheses
Consult `references/nonstandard-slm-architectures.md` and `references/hf-labs-slm-playbook.md`:
- Test **one architectural family or modification at a time** against the matched dense GQA control (e.g., dense GQA vs. gated short-conv/GQA hybrid; add Gated DeltaNet only after its backward kernel passes on the assigned GPU; isolate Canon layers, Value Residual, MTP, MLA, or mHC individually).
- Use the **Colab scaling ladder**:
  - **~50M bring-up (5-20M tokens):** Validate forward/backward parity vs. FP32 reference, packed boundary resets, chunk-vs-step recurrent parity, kernel dispatch, and synthetic associative recall (MQAR).
  - **~150M-300M comparison:** Promote at most 2 challengers + dense control; compare multi-seed curves across FLOPs, wall time, state bytes, and multi-needle/RULER long-context recall.
  - **~1B target or continuation:** Advance 1 challenger for a compute-matched scratch run or equal-budget continuation from a shared checkpoint.
- **Run the GPU kernel reality gate early:** Probe the actual Colab GPU (`T4 sm_75`, `L4 sm_89`, `A100 sm_80`, `H100 sm_90`, `G4 sm_120`), verify fused kernels (FlashAttention, `fla` Triton scans, grouped GEMMs), and test `torch.compile(fullgraph=True)` with `TORCH_LOGS="graph_breaks,recompiles"` before claiming wall-time speedups.

### 3. Select optimizer, schedule, and token budget
Consult `references/base-recipes-and-optimizers.md`:
- **AdamW baseline first** (`betas=(0.9, 0.95)`, `eps=1e-8`, grad clip `1.0`, weight decay `0.1` on hidden 2D matrices, `0.0` on norms/biases/scalars/gates/embeddings). Deduplicate tied weights by parameter identity before building optimizer groups.
- **Muon / SOAP ablations:** Route validated 2D hidden projections to Muon (checking exact matrix orientation and `match_rms_adamw` vs. original `sqrt(max(1, fan_out/fan_in))` LR + decoupled decay scaling) while keeping embeddings, `lm_head`, 1D tensors, routers, and unvalidated conv/SSM states on AdamW. Benchmark SOAP on wall time and preconditioner refresh memory.
- **WSD (Warmup-Stable-Decay) default for iterative Colab runs:** Ramp 1-3%, hold plateau 80-90%, cooldown 10-20% (prefer `1-sqrt(u)` or linear/cosine decay to `f_min ~ 0.05`). Checkpoint the plateau so you can branch cheap data-mixture annealing ablations or extend the token horizon later without restarting.
- **Budget for deployment, not just Chinchilla:** Compare compute-optimal (`~20N` tokens) vs. inference-optimal overtraining (`50N-100N+` tokens at smaller width) using `train_cost + expected_requests * measured_serving_cost`. Use µP coordinate checks or 130M-300M proxy sweeps before committing larger budgets.

### 4. Mid-training annealing and long-context extension
Consult `references/continuation-and-precision.md`:
- Branch from a verified plateau checkpoint (weights + optimizer + scheduler + RNG + exact data cursor). Compare annealing mixes (e.g., 50% baseline replay + math/code/verified synthetic) against baseline continuation at identical additional tokens and decay.
- For context extension (e.g., 4K -> 16K/32K), test RoPE base-theta increases and YaRN independently, mix genuine long documents with 40-50% short-context replay so short-context quality does not regress, and enforce block-diagonal packed masks plus per-segment position and state resets.

### 5. Gate low-precision training on measured writeback & parity
- Measure BF16 low-LR update underflow (`delta != 0 && after == before`) at your planned decay LR against FP32 master weights; do not assume stochastic rounding beats nearest writeback or FP32 master weights without a horizon-matched validation check.
- For FP8 (L4 `sm_89` / H100 `sm_90` / Blackwell `sm_120`), quantize hidden GEMMs first while keeping optimizer state, norms, reductions, attention softmax, loss, output head, and MoE routers in higher precision. Promote only on matched validation quality plus measured wall-time gain.

## Pitfalls

- **Comparing architectures by parameter count alone:** Tied embeddings, micro-MoE active params, SSM states, and looped depth decouple parameter count from FLOPs and inference memory. Always compare on all three axes.
- **Confusing missing kernels with slow architectures (or vice versa):** A custom recurrence running in eager Python on Colab T4/L4 measures kernel overhead, not architectural speed; label reference-implementation timings honestly.
- **Forgetting state resets at packed boundaries:** Non-attention mixers (depthwise convs, Mamba/DeltaNet/RWKV states) leak across packed documents unless explicitly reset at segment boundaries alongside attention masks.
- **Ignoring associative recall in pure linear/SSM models:** Test MQAR and multi-needle RULER early alongside perplexity; a few interleaved global attention layers often rescue exact recall cheaply.
- **Skipping step/mask preflight:** Always clear `dataset-ingestion-and-conversion` and `distributed-training` preflights before launching multi-hour pretraining.

## Verification Checklist

- [ ] Dense baseline, tokenizer, ordered data stream, and eval harness frozen before ablations.
- [ ] Three-axis metrics (FLOPs, wall time, KV/state bytes) and GPU kernel/compile probe recorded.
- [ ] Optimizer parameter groups checked disjoint, covering all trainables with tied weights deduplicated.
- [ ] Packed boundary mask + state-reset invariance and fresh-process resume parity verified.
- [ ] Short-context retention and MQAR/long-context recall checked for hybrids and extensions.

## References

- [base recipes and optimizers](references/base-recipes-and-optimizers.md) — Colab 50M-3B seed configs, AdamW/Muon/SOAP grouping and scaling math, WSD branching, overtraining, and µP coordinate checks.
- [nonstandard slm architectures](references/nonstandard-slm-architectures.md) — Dense modifications (Canon, ValRes, MTP, MLA, mHC), SSM/conv/DeltaNet/RWKV hybrids, looped depth, text diffusion/drafters, micro-MoE, BitNet/QAT, and latent specialists.
- [architecture comparison protocol](references/architecture-comparison-protocol.md) — 3-axis fair comparison envelope, 50M/150M-300M/1B scaling ladder, GPU kernel/`torch.compile` gate, and MQAR/RULER recall checks.
- [Public SLM research playbook](references/hf-labs-slm-playbook.md) gives examples of controlled experiments derived from public model releases.
- [continuation and precision](references/continuation-and-precision.md) — Mid-training annealing blends, 4K->16K/32K RoPE/YaRN extension, block-diagonal packing, and BF16/FP8 precision audits.
