# Extreme Quantization Landscape

Session 2026-06-24. Survey of 1-bit and ternary quantization approaches and what's actually published.

---

## PrismML / Bonsai (prismml.com)

Caltech spinout. Founded March 2025. 10.8K Twitter followers.

### What they actually do
- **Post-training compression** of existing models — NOT training from scratch
- Proprietary Caltech compression framework (mathematically grounded, not heuristics)
- Architecture is "unchanged" — novelty is in deployment stack + custom inference kernels
- They fork llama.cpp and MLX to add native 1-bit support

### Models released
| Model | Params | Quant | Size | Quality retained |
|---|---|---|---|---|
| 1-bit Bonsai 8B | 8.19B (Qwen3-8B) | Q1_0_g128 | 1.15 GB | ~87% of Qwen3-8B |
| Ternary Bonsai 8B | 8.19B (Qwen3-8B) | {-1,0,+1} | ~1.6 GB | ~90% of Qwen3-8B |
| Bonsai Image 4B | 4B (diffusion) | 1-bit | small | Image generation |

### Q1_0_g128 format
- Each weight is a single sign bit: {-1, +1}
- FP16 group-wise scale factors stored per 128 weights
- Effective bits per weight: 1.125 (native), 1.25 (MLX workaround)
- 14× compression vs FP16

### Key claims (whitepaper)
- 8.4× faster generation on iPhone vs FP16
- 5.6× lower energy per token
- 44 tok/s on iPhone 16
- Benchmarks: IFEval, GSM8K, HumanEval+, BFCL v3, MuSR, MMLU-Redux

### What's NOT published
- ❌ Training methodology (they don't train)
- ❌ The compression algorithm itself (proprietary)
- ❌ Any papers on HuggingFace or arXiv
- ✅ Inference kernels (open source: GitHub PrismML-Eng)
- ✅ Demo code (Bonsai-demo, Bonsai-Image-Demo repos)
- ✅ Whitepapers (PDFs in Bonsai-demo repo)

### Team
- Babak Hassibi (Caltech professor — control theory / signal processing background)
- Sahin Lale, Omead Pooladzandi, Reza Sadri, Shayan Ilbagian, Karim Mattar
- Ion Stoica (UC Berkeley, co-founder of Databricks)
- Buno Pati, Julie Schoenfeld

---

## BitNet (Microsoft Research)

The *actual* research on training from scratch with low-bit weights.

### BitNet (arXiv:2310.11453)
- Binary {-1, +1} weights trained from scratch
- Replaces standard linear layers with sign-based activation
- Uses LLM.int8() style mixed precision for activations

### BitNet b1.58 (arXiv:2402.17764)
- Ternary {-1, 0, +1} weights trained from scratch
- "All large language models are in 1.58 bits"
- ab = round(α) × round(W/α + 0.5) — ternary quantization of weights
- Matmuls become add/subtract operations — dramatically cheaper
- Scales to 100B+ parameters

### Key distinction
- **BitNet**: trains models *natively* with low-bit weights — architecture designed for it
- **PrismML/Bonsai**: compresses *existing* FP16 models post-training — architecture unchanged

---

## Theoretical Information Theory

Why lossless compression of model weights barely works:

1. Training already compressed ~15TB of data into ~140GB of weights (~100× ratio)
2. Weight values look pseudorandom (near-maximum entropy at byte level)
3. Adjacent weights encode different features (no spatial redundancy like images)
4. Kolmogorov complexity of weights ≈ raw bit count
5. Gzip on FP16 weights achieves only 5-15% compression

Lossy compression (quantization, pruning, distillation) is the only practical path for further size reduction.

---

## Reverse Engineering Quantization Methods

If you have both the original and compressed model weights (public on HuggingFace), you can reverse-engineer the compression method by comparing weight tensors directly — CPU-only, no GPU needed. Full methodology in `references/weight-format-reverse-engineering.md`.

Key finding: PrismML/Bonsai's 1-bit compression preserves sign for all weights with |w| >= 0.05 (100% agreement), only flipping signs of near-zero weights. Group scales are ~1.26× mean(|w|), not naive RMS. Energy is conserved to ~100.8% by design.

### Cross-Layer Analysis (June 2026 update)

Comparing all 7 `down_proj` tensors in Bonsai-8B-unpacked against Qwen3-8B layer-by-layer (50M+ weights per layer):

| Metric | Mean | Range |
|--------|------|-------|
| Sign flip rate | 24.5% | [17.1%, 33.8%] |
| RMS scale ratio | 0.992 | [0.924, 1.043] |
| mean(\|w\|) ratio | 1.431 | [1.265, 1.667] |
| RMS MAE | 0.00137 | [0.00117, 0.00158] |

**Critical finding**: Correlation r=-0.87 between sign flip rate and RMS scale ratio — signs and scales are jointly optimized, not independent. When energy is too low (RMS ratio < 1), more signs flip to compensate; when too high, fewer flip. This strongly suggests per-layer **distillation-based QAT** (not a closed-form formula).

| Layer | Flip rate | RMS ratio | Energy ratio | Implication |
|-------|-----------|-----------|-------------|-------------|
| 0 | 17.1% | 1.004 | 1.008 | Near-perfect RMS scale, few flips |
| 1 | 32.2% | 0.924 | 0.832 | Heavily optimized — 8% scale reduction, 3× more flips |
| 2 | 33.8% | 0.941 | 0.860 | Similar pattern |
| 3 | 29.6% | 0.989 | 0.971 | Closer to RMS, moderate flips |
| 4 | 19.8% | 1.012 | 1.021 | Back toward baseline |
| 5 | 20.1% | 1.043 | 1.092 | Scale inflated, flips reduced |
| 6 | 18.9% | 1.031 | 1.063 | Similar to layer 0 pattern |

### Reusable Q1_g128 Compressor

A working Python tool (`q1_compress.py`) was developed during this session that compresses any HF model to Q1_g128 binary weights. Four strategies:
- **`fast`** — sign(w) × mean(\|w\|): mathematically optimal PTQ (best MSE). ~14× per weight tensor.
- **`rms`** — sign(w) × RMS(w): energy-preserving variant. ~14× same ratio.
- **`refine`** — iterative joint sign/scale optimization (~Bonsai-like, needs calibration data).
- **`bonsai-like`** — interpolated scale with sign refinement (experimental).

Tested on Qwen2.5-0.5B: 1.26GB → 0.60GB (2.1× overall, 14× per weight tensor). Fast strategy achieves avg MSE=0.000200, avg CosSim=0.778.

**Limitation**: Pure PTQ matches Bonsai's large-weight sign preservation (100% for |w|>0.05) but cannot reproduce their per-layer scale variation without calibration data. The iterative methods need a small calibration dataset to converge to Bonsai-level quality.

---

## JEPA (Joint Embedding Predictive Architecture — LeCun)

Not quantization per se, but relevant to the compression question:

- Compresses inputs into *learned latent embeddings* before prediction
- Predicts in latent space, not pixel/token space
- The embedding is a lossy compression retaining only task-relevant information
- V-JEPA for video: 256-float embedding vs 1M pixels per frame
- Principle: "compress only what you need to predict the future"

## Qwen-AgentWorld

What it actually is vs what you might expect:

- **NOT** a simulated environment/playground
- **IS** an LLM that *pretends to be* an environment — generates plausible next states in text
- Trained on 10M+ real-world agent interaction trajectories across 7 domains
- 3-stage pipeline: CPT (world knowledge) → SFT (next-state prediction) → RL (fidelity)
- 35B-A3B variant: 35B total, 3B active per token (MoE)
- Open: model weights (HuggingFace), AgentWorldBench (2.17K eval trajectories), prompts
- NOT open: 10M training trajectories, training code, data collection framework
