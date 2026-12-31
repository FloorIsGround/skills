# Standard and Non-Standard SLM Architectures

Test one architectural variable at a time against a matched dense GQA baseline. Choose proxy configurations that fit the available hardware.

## 1. Dense Baseline & High-Signal Modifications

Start with pre-RMSNorm, causal GQA, RoPE, SwiGLU, and tied embeddings. Isolate modifications individually:
- **QK-Norm / Logit soft-capping:** Use when attention logits or grad norms spike; distinguish L2-normalized QKNorm from RMS-normalized QKNorm and record exact scale.
- **Value Residual & Canon layers:** Value residual feeds early layer values into deeper attention. Canon adds lightweight causal local mixing across adjacent tokens (verify packed-document boundary resets!). Note that Canon's Nov 2026 scaling study saw larger separations at longer horizons than tiny short runs, so pair perplexity with local-composition/recall probes.
- **Multi-Token Prediction (MTP):** Predict `k` future offsets via auxiliary heads; mask pads and packed boundaries, charge auxiliary FLOPs honestly, and measure target acceptance + verifier cost separately if used for speculative decoding.
- **Multi-head Latent Attention (MLA):** Low-rank KV compression + decoupled RoPE. Profile both cache-native absorbed decode and expanded reference decode against GQA at equal context and quality.
- **Manifold-Constrained Hyper-Connections (mHC):** Multi-stream residual mixing constrained toward doubly stochastic matrices. Add only atop an already tuned deep baseline and measure memory-bandwidth overhead.

## 2. Linear-Attention, SSM & Conv-Attention Hybrids

| Family | Mechanism & Colab-Scale Experiment |
| --- | --- |
| **Liquid Short-Conv + Attention (LFM2/LFM3 style)** | Interleave causal gated depthwise short convolutions with GQA (and optional sliding-window local attention). First 12-layer ablation: `12 full GQA` vs. `3 global + 9 short-conv` vs. `3 global + 3 local-window + 6 short-conv`. Easy to implement cleanly in pure PyTorch/Triton with no exotic scan bugs. |
| **GLA, DeltaNet & Gated DeltaNet** | GLA uses gated decay on linear-attention state; DeltaNet applies delta-rule error correction to overwrite stored key-value associations; Gated DeltaNet adds forgetting (used in Qwen3.5 hybrids). Use `fla-org/flash-linear-attention` Triton kernels; stress-test repeated-key overwrites and MQAR associative recall. |
| **Mamba-2 / Mamba-3** | Structured state-space duality (SSD) chunked training + recurrent single-token decode (Mamba-3 adds refined discretization/complex state/MIMO). Verify chunk-scan vs. single-token step parity and log SSM channels, state dim, and conv state bytes. |
| **RWKV-7 ("Goose")** | Dynamic recurrent matrix-state updates with parallel training path. Verify exact fused-training vs. token-step decode parity and packed-document state resets. |
| **StripedHyena / Samba / Jamba** | Interleaved Hyena/Mamba + sliding-window/global attention (+ selective MoE FFNs). Borrow block ratios at proxy scale; always test chunk/padding edge cases. |

**Hybrid rule of thumb:** Pure recurrent/SSM models have constant-in-length state that can still be large per layer and suffer associative-recall interference under high key-value load. Interleaving periodic global attention layers (e.g., 1 in 4) is the highest-leverage first hybrid test.
- **Chunk-scan numerical extreme & cache-parity gate:** Test chunk-scan vs. token-step parity on a **near-zero-decay, longest-chunk** fixture with finite output and gradient assertions (small cumulative decays can underflow both numerator and denominator into `0/0` NaNs even in FP32 unless computed in log space). Whenever cache/chunk parity fails, run pristine-base and hard-off controls in the same dtype first, then repeat in a fresh process changing dtype alone before blaming the hybrid/recurrent mechanism.

## 3. Looped / Recurrent-Depth Models (Test-Time Compute)

References: **Huginn**, **Ouro**, **NVIDIA Dory1.0-4B**, and *Towards Looped Models Done Right* (Oct 2026).
- **Proxy ablation (50M):** Compare an untied 12-block dense control against `2 input + 4 shared (looped 2x) + 2 output` blocks at matched width and tokenizer.
- Separate **topology**, **input injection**, and **recurrent state organization** as independent variables; report pointwise final-state readouts separately from token-mixing shared layers.
- Gate both **pristine and adapted checkpoints** in the exact target dtype/backend across full, chunked, and cached decoding at window boundaries (including per-virtual-depth KV and conv state) — preserve pristine failures before attributing drift to recurrence.
- Train with fixed loop count first before testing randomized/curriculum loops or intermediate-depth losses.
- At inference, sweep `1 / 2 / 4 / 8` loops and plot accuracy vs. actual compute/latency (including recomputation/KV semantics across logical depth), alongside both a narrower untied parameter-matched control and a latency-matched dense control.

## 4. Discrete / Block Text Diffusion & Diffusion Drafters

- **LLaDA / Dream (Masked Diffusion):** Sample noise level, mask target tokens, predict originals with bidirectional attention over noisy target + visible prompt (inverse-rate loss weighting). Compare from-scratch vs. AR warm-start separately; log remasking policy (random vs. confidence) and denoising steps (NFEs).
- **BD3-LM (Block Diffusion):** Autoregressive across blocks, masked diffusion within each block using block-causal masks (enables KV caching of finished blocks). Sweep block sizes `4/8/16/32` and passes/block; verify zero leakage from future clean blocks and profile custom mask cost.
- **DFlash / dSpark (Speculative Diffusion Drafters):** Lightweight parallel drafter conditioned on target hidden features (DFlash) or learned commitment (dSpark). Benchmark against the fixed target alone: report accepted tokens/round, draft+verify+rollback latency, and exact greedy/sampling distribution preservation.

## 5. Micro-MoE & Native Low-Bit (QAT / BitNet)

- **Micro-MoE:** Example small budget: ~180M shared params + 16 tiny expert banks (~80M each across MoE layers) -> ~1.46B resident, ~340M active (top-2). Start proxy with 4-8 experts, top-1 or top-2. Compare **auxiliary-loss-free dynamic load-balancing bias** (DeepSeek-V3: bias alters routing selection only, not gating weights) + small sequence balance loss / router z-loss against standard aux loss. Monitor expert utilization, max-to-mean load, dropped tokens, grouped-GEMM occupancy, and total resident optimizer RAM.
- **Native Low-Bit / BitNet b1.58:** Ternary `{-1, 0, +1}` linear weights + quantized activations trained via STE with higher-precision master weights/optimizer. Always compare start-to-finish QAT vs. late QAT vs. PTQ of an identical BF16 model, and measure real packed bytes + target-runtime speed (`bitnet.cpp`, or PrismML Bonsai binary `Q1_0` as a separate deployment reference). Note: fake-quant QAT still pays FP training cost on Colab GPUs.

## 6. Latent Specialists & Coprocessors

When a domain benefits from non-text compression (e.g., **V-JEPA 2** visual/video latents, **xRAG** single-vector document compression, or deterministic arithmetic coprocessors), keep the encoder/specialist frozen first and train only a compact prefix projector or structured tool interface. Certify any fixed executor on a bounded exhaustible domain first; then, holding the original question and output head fixed, vary only supplied result content (`correct`, `coherent wrong`, `disabled`) before testing autonomous extraction/routing separately. Audit gradient reach across hard argmax/routing decisions, and measure resident state, synchronized latency, and inactive-bypass cost in the deployed precision against raw-text/full-feature baselines.

## Sources

- [GQA (2305.13245)](https://arxiv.org/abs/2305.13245) · [SwiGLU (2002.05202)](https://arxiv.org/abs/2002.05202) · [QKNorm (2010.04245)](https://arxiv.org/abs/2010.04245) · [Value Residual (2410.17897)](https://arxiv.org/abs/2410.17897) · [Canon Layers Part 4.2 (2611.24963)](https://arxiv.org/abs/2611.24963) · [mHC (2512.24880)](https://arxiv.org/abs/2512.24880)
- [LFM2 (2511.23404)](https://arxiv.org/abs/2511.23404) · [Mamba-2 (2405.21060)](https://arxiv.org/abs/2405.21060) · [Mamba-3 (ICLR 2026)](https://proceedings.iclr.cc/paper_files/paper/2026/hash/8abd2043b71a074278d5f687947bff9c-Abstract-Conference.html) · [Gated DeltaNet](https://github.com/NVlabs/GatedDeltaNet) · [Flash Linear Attention](https://github.com/fla-org/flash-linear-attention) · [RWKV-7 (2503.14456)](https://arxiv.org/abs/2503.14456) · [Samba (2406.07522)](https://arxiv.org/abs/2406.07522) · [Jamba (2403.19887)](https://arxiv.org/abs/2403.19887)
- [Huginn](https://github.com/seal-rg/recurrent-pretraining) · [Ouro (2510.25741)](https://arxiv.org/abs/2510.25741) · [Dory1.0-4B (2611.03998)](https://arxiv.org/abs/2611.03998) · [Looped Models Done Right (2610.23036)](https://arxiv.org/abs/2610.23036)
- [LLaDA (2502.09992)](https://arxiv.org/abs/2502.09992) · [Dream 7B (2508.15487)](https://arxiv.org/abs/2508.15487) · [BD3-LM](https://github.com/kuleshov-group/bd3lms) · [DFlash](https://z-lab.ai/projects/dflash) · [dSpark](https://github.com/VILA-Lab/dSpark)
- [OLMoE (2409.02060)](https://arxiv.org/abs/2409.02060) · [BitNet b1.58 2B4T (2504.12285)](https://arxiv.org/abs/2504.12285) · [V-JEPA 2](https://github.com/facebookresearch/vjepa2) · [xRAG](https://huggingface.co/Hannibal046/xrag-7b)
