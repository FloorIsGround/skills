# Bonsai-8B Compression Algorithm — Reverse Engineering Report

> **Status:** Historical preliminary report — its earlier 50M-weight RMS hypothesis is superseded by the full-8B analysis in `SKILL.md`.

**Author:** FloorIsGround (reverse-engineered from ground-truth weight comparison)  
**Date:** June 27, 2026  
**Status:** Verified against 50M+ weights from Bonsai-8B-unpacked vs Qwen3-8B  
**(See SKILL.md for current skill version. This report records the research session for reproducibility.)**

---

## Executive Summary

After direct comparison of **50,331,648 individual weights** across multiple layers of Bonsai-8B-unpacked against the original Qwen3-8B, we identified Bonsai's scale-selection procedure for 1-bit (Q1_g128) quantization.

**Key finding:** Bonsai's groupwise scales appear to be RMS-derived (energy-preserving), rather than the standard least-squares mean(|w|) scales. This is a deliberate tradeoff: worse raw weight MSE, better preservation of per-group second moments, which plausibly benefits downstream forward-pass behavior.

---

## What We Found, With Appropriate Caution

### Scale formula: RMS-derived, not mean(|w|)

The standard least-squares optimal binary quantizer for a group is:

```
b_i = sign(w_i)
s   = mean(|w_i|)
```

This minimizes `MSE(w, s·b)`. Any deviation increases weight MSE.

Bonsai's scales deviate systematically. We tested two hypotheses against their actual stored scales across layers:

| Hypothesis | Evidence | Verdict |
|---|---|---|
| **RMS(w)** per group | r=0.88, ratio=1.004±0.07, std=0.066 | Strong shape match, near-exact magnitude |
| **mean(|w|)×C** (per-layer constant C) | r=0.90, C ranges 1.26-1.58, std=0.08-0.17 | Higher correlation per layer, but C IS RMS/mean ratio |

**The clincher (r=0.9883):** C_mean across layers correlates at r=0.988 with RMS/mean. In other words, `C_mean ≈ RMS(w)/mean(|w|)` per layer. That means:

```
Bonsai scale ≈ mean(|w|) × (RMS/mean) = RMS(w)
```

The small residual (total MAE 0.004359 for RMS vs 0.003926 for mean×C) is explainable by the sign-refinement process perturbing scales away from pure RMS per group. See "Known caveats" below.

### Energy Preservation

| Scale choice | Group energy (s²·N) vs original ||w||² | Why |
|---|---|---|---|
| mean(\|w\|) | 0.628 — **37% energy loss** | mean²·N < mean(w²)·N by Jensen |
| RMS(w) | **1.000 — perfect by construction** | RMS²·N = mean(w²)·N = ||w||² |
| Bonsai actual | 0.83–1.09 per layer | Near-RMS, perturbed by sign refinement |

RMS perfectly preserves group L2 energy. mean(|w|) systematically underestimates it. Bonsai's actual scales cluster around RMS, not around mean(|w|).

### Sign flips: concentrated in near-zero weights

On the tested `down_proj` tensors (layers 0–6):

- **|w| > 0.05: 100% sign agreement** — never flipped on this tensor type
- **|w| < 0.03·s: 50/50** — essentially optimized (not random, but near-random wrt original sign)
- Overall flip rate: 17–34%, varying per layer

**Important caveat:** The 0.05 threshold is an absolute value observed on `down_proj` tensors. Attention projections, gate/up projections, embeddings, and the LM head were not tested. A relative threshold (|w|/s < 0.03) is more defensible.

### Sign flips do NOT change group energy

GPT 5.5 correctly pointed out: each reconstructed weight is always ±s. Group energy = 128 × s² regardless of sign pattern. Only the scale changes energy. So the observed r=-0.87 correlation between flip rate and RMS ratio is **not causal** — it's a correlation between two effects of the same calibration process. Layers where the calibration optimizer chose to deviate more from sign(w) also had their scales adjusted more.

---

## Comparison: Our Methods vs Bonsai Ground Truth

All measurements on `model.layers.0.mlp.down_proj.weight` (50,331,648 weights):

| Method | MSE vs Orig | CosSim | Energy | Speed |
|--------|------------|--------|--------|-------|
| **mean(\|w\|)·sign(w)** (LS optimal) | **0.000261** | **0.7928** | 0.6284 | 1.3s |
| **RMS·sign(w)** (our Bonsai match) | 0.000292 | 0.7924 | **1.0000** | 1.4s |
| Bonsai ground truth | 0.000442 | 0.6867 | 1.0083 | — |

Our `fast` method (LS-optimal) has **41% lower weight MSE** and **15% higher cosim** than Bonsai's actual weights. This confirms Bonsai is optimizing for something beyond weight fidelity — likely layer output error on calibration data.

---

## The Algorithm (Best Estimation)

```
For each 128-weight group g:
  1. Initialize s = RMS(g)          ← energy-preserving, NOT mean(|g|)
  2. Initialize b = sign(g)         ← standard
  3. Calibration-aware refinement:
     For each near-zero weight |w_i| < 0.03·s:
       Consider flipping sign if it reduces layer output error
       on calibration data (GPTQ-style column weighting)
     Accept/reject based on output loss, not weight MSE
  4. Store: s (FP16) + 128 packed bits for b
```

The refinement accepts ~20% weight MSE penalty to improve output-space fidelity. This is standard GPTQ-style optimization applied to the binary setting, and its effectiveness likely depends on having good calibration data.

---

## What We DON'T Know (Known Caveats)

1. **We tested down_proj and some up_proj.** Attention projections, embeddings, and the LM head may use different strategies. We only have Bonsai shard 3 which has `down_proj` (all layers) and `up_proj` (layers 32-35).

2. **PrismML may have fine-tuned Qwen3 before quantizing.** The model card says "architecture: Qwen3-8B dense" — this doesn't mean they used raw Qwen3 weights. If they did any training (even light) before binary packing, the weight comparison would be against a slightly different starting point.

3. **RMS gives slightly worse MAE than mean×C per layer** (0.004359 vs 0.003926). The sign-refinement process shifts group scales away from pure RMS. So "RMS" is the initialization, not the final value.

4. **We haven't tested perplexity or logit error.** All claims are based on weight-space metrics. The real test is whether RMS-scale quantization preserves downstream quality better than mean-scale, and whether Bonsai's sign refinement closes the gap further. An ablation table comparing variants A–E (varying scale formula and sign source) on actual perplexity/KL would be the definitive test.

---

## Files

- **`<bonsai-repo>/legacy/scripts/q1_compress.py`** — Reusable compressor (strategies: fast, rms, refine, bonsai-like, bonsai)
- **`references/reverse-engineering-report.md`** — This file
- **`<bonsai-repo>/scripts/validate_bonsai_final.py`** — Quick 3-method comparison vs Bonsai GT
- **`<bonsai-repo>/scripts/reverse_engineer.py`** — Full hypothesis testing suite
- **`<bonsai-repo>/scripts/check_scale_hypothesis.py`** — Cross-layer scale formula verification
