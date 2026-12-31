---
name: q1-binary-compression
description: Compress any HF model to 1-bit Q1_g128 binary weights, matching PrismML Bonsai.
version: 1.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [quantization, compression, bonsai, 1-bit, weights, dgx-spark, time-series, anomaly-detection, serving]
    category: mlops
---

# Q1_g128 Binary Compression Skill

Compress any HuggingFace transformer model to 1-bit binary weights (Q1_g128 format — sign·scale with group size 128). This is the same format used by PrismML's Bonsai-8B model.

## Key Finding

A fresh full comparison of **6,945,767,424 internal matrix weights** across all 252 Qwen3-8B projection tensors supersedes the earlier 50M-weight down-projection analysis.

**Bonsai does not use plain RMS scaling. RMS is a useful baseline/initializer, but the released scales are learned or compensated and are generally amplified beyond source RMS.**

| Measurement | Full 8B result |
|---|---:|
| Binary/Qwen sign agreement | 74.776% |
| Sign flips | 25.224% |
| Weighted median of tensor scale/source mean-absolute medians | 1.769x |
| Weighted median of tensor scale/source RMS medians | 1.395x |
| Released/source energy ratio, weight-weighted | 1.969x |
| Released-vs-source MSE, weight-weighted | 0.000994 |
| Mean-absolute RTN MSE | 0.000264 |
| RMS RTN MSE | 0.000296 |

RMS has lower scale MAE than mean-absolute scaling in all 252 matrix tensors, but the stored scale is not equal to RMS. The strongest interpretation is a function-space-optimized checkpoint with learned group-scale compensation, substantial sign movement, and selective higher-precision norm movement. The earlier `r=0.99` result only showed that an across-layer multiplier tracked RMS/mean variation in a restricted down-projection sample; it did **not** identify the export scale formula.

The 8B release trims the embedding and LM head from 151,936 to 151,669 rows. This is now resolved: Qwen and Bonsai have the same byte-identical tokenizer with exactly 151,669 contiguous IDs, so Qwen's final 267 matrix rows are tokenizer-unaddressed padding. Bonsai deterministically retains rows `0:151669`. Across all 8,188,239,872 Q1 matrix weights, including embedding and head, sign agreement is 77.835% (22.165% flips); embedding/head alone preserve 94.934%.

## Tool

The research repository layout referenced below assumes **`<bonsai-repo>/`**. Core Q1 encode/decode logic is in `src/bonsai_re/q1.py`; the older exploratory compressor is preserved at `legacy/scripts/q1_compress.py`.

Current baseline families:
- `mean_abs` - sign(w) * mean(|w|), the MSE-optimal fixed-sign binary baseline.
- `rms` - sign(w) * RMS(w), an energy-preserving baseline and possible initializer.
- activation-optimal fixed-sign scales - minimize held-out layer-output error with source signs fixed.
- activation/Hessian-aware sign optimization - format-valid sign and scale updates with no residual metadata.
- structured incoherence controls - only valid when every transform is fixed/structured, fully accounted, and deployable without dense side matrices.
- mixed-precision salient controls - explicitly report full-checkpoint physical bpw and never label these pure Q1.

Do not call a baseline `bonsai` unless it reproduces a released artifact or is clearly named as a hypothesis.

## Usage

```bash
source <bonsai-venv>/bin/activate
cd <bonsai-repo>

# Build a complete strict-Q1 artifact, including embedding and LM head
python scripts/build_q1_artifact.py build \
  --source data/models/qwen3-8b \
  --output data/artifacts/qwen3-8b-trim151669-meanabs-q1 \
  --method mean_abs --group-size 128 --trim-vocab-to 151669

# Validate representation and actual complete-checkpoint bpw
python scripts/build_q1_artifact.py validate \
  --artifact data/artifacts/qwen3-8b-trim151669-meanabs-q1

# Build the activation-optimal fixed-sign baseline. This captures dense decoder
# and LM-head inputs from the fitting-only calibration split, rounds every fitted
# scale to deployable positive FP16, and atomically checkpoints each Q1 matrix.
python scripts/calibrate_activation_scales_q1.py \
  --source data/models/qwen3-8b \
  --calibration data/datasets/protocol-v1/calibration.npy \
  --dense-output data/tmp/qwen3-8b-activation-opt-dense \
  --artifact-output data/artifacts/qwen3-8b-activation-opt-q1 \
  --report results/baselines/qwen3-8b-activation-opt.json \
  --checkpoint-dir data/checkpoints/qwen3-8b-activation-opt \
  --device cuda --dtype bfloat16 --max-samples 512 --max-blocks 8 \
  --sequence-length 64 --sweeps 2 --scale-ratio-limit 4.0

# The scale ratio limit defines a distinct trust-region baseline: every deployment
# scale remains within 0.25x--4x its source-statistic initializer. Do not silently
# compare it as the same method as unconstrained activation-optimal scaling.

# After interruption, use the identical command plus --resume. Checkpoints are
# rejected if source tensor bytes, calibration tokens, or fitting settings differ.

# Independently prove that every exported bit still matches its source sign.
python scripts/verify_fixed_sign_artifact.py \
  --source data/models/qwen3-8b \
  --artifact data/artifacts/qwen3-8b-activation-opt-q1 \
  --output results/baselines/qwen3-8b-activation-opt-fixed-sign-verification.json

# Independently reconstruct source-statistic anchors and prove every calibrated
# FP16 scale obeys the declared trust region. Ratio-specific methods are labeled
# e.g. activation_optimal_fixed_signs_trust_region_r4; changing the ratio creates
# a different method, run root, and checkpoint fingerprint.
python scripts/verify_scale_trust_region.py \
  --source data/models/qwen3-8b \
  --artifact data/artifacts/qwen3-8b-activation-opt-q1 \
  --scale-ratio-limit 4.0 \
  --output results/baselines/qwen3-8b-activation-opt-scale-trust.json

# Build an explicit mixed-precision salient control. This is NOT pure Q1:
# each retained exception stores a uint32 flat index plus FP16 residual, and
# build/validation/evaluation include those bytes in complete runtime bpw.
python scripts/build_q1_artifact.py build \
  --source data/models/qwen3-8b \
  --output data/artifacts/qwen3-8b-meanabs-mixed-salient-f0.01 \
  --method mean_abs \
  --trim-vocab-to 151669 \
  --source-revision <revision> \
  --mixed-precision-fraction 0.01

# Build a deployable structured-incoherence control. Decoder projections store
# Q1 weights in a blockwise D-H basis and apply the matching runtime input
# transform. Embedding/head stay ordinary Q1; no dense transform is stored.
python scripts/build_q1_artifact.py build \
  --source data/models/qwen3-8b \
  --output data/artifacts/qwen3-8b-meanabs-incoherence-s0 \
  --method mean_abs --trim-vocab-to 151669 \
  --source-revision <revision> --incoherence-seed 0

# Evaluate one complete artifact. Match --trim-vocab-to to the artifact's
# embedding/head rows; otherwise teacher/student logit shapes differ.
python scripts/evaluate_artifact.py \
  --artifact data/artifacts/qwen3-8b-trim151669-meanabs-q1 \
  --ppl-dataset data/datasets/protocol-v1/perplexity_eval.npy \
  --device cuda --output results/evaluation/meanabs-q1.json

# Run the pinned zero-shot task-quality protocol. Install the exact benchmark
# extra in the disposable experiment environment, not the agent runtime environment.
# Manuscript runs must omit --limit and every compared row must have identical
# per-task and combined benchmark_identity hashes.
python scripts/evaluate_benchmarks.py \
  --artifact data/artifacts/qwen3-8b-trim151669-meanabs-q1 \
  --tokenizer data/models/qwen3-8b \
  --tasks gsm8k mmlu arc_challenge \
  --device cuda --dtype float16 --batch-size 8 \
  --output results/benchmarks/qwen3-8b-meanabs.json
```

## Output Format

Per original two-dimensional weight tensor, two tensors are stored:
- `{key}.__q1_bits`: uint8 `[n_groups, group_size/8]` — packed signs
- `{key}.__q1_scales`: float16 `[n_groups]` — one scale per group

All two-dimensional model weights, including embedding and LM head, must follow this policy in a pure-Q1 artifact. One-dimensional normalization tensors remain dense and must be included in complete physical bpw accounting.

## Known Results

The full 8B internal-matrix comparison is stored under `<bonsai-repo>/results/forensics/` as raw JSONL, a JSON summary, and per-tensor CSV. It establishes that the released model is farther from Qwen3-8B in Euclidean weight space than either fixed-sign baseline while preserving far more functional quality; this is evidence for function-space optimization, not a closed-form RMS export rule.

For a representative layer-0 down projection only:

| Method | MSE vs source | CosSim | Energy | Notes |
|---|---:|---:|---:|---|
| mean-absolute fixed signs | 0.000261 | 0.7928 | 0.6284 | LS-optimal fixed-sign weight MSE |
| RMS fixed signs | 0.000292 | 0.7924 | 1.0000 | Energy-preserving control |
| Bonsai release | 0.000442 | 0.6867 | 1.0083 | Released function-optimized weights |

The layer-0 energy figure is not representative of the whole model: the projection-weighted released/source energy ratio over all 252 internal matrices is approximately 1.969.

## Known Caveats

- **Vocabulary mapping is resolved.** Qwen's final 267 embedding/head rows have no tokenizer IDs; Bonsai retains the addressable prefix `0:151669` without token reordering.
- **Nominal and complete bpw differ.** The validated 8B RTN artifacts use 1.12556 tensor-payload bpw and about 1.14130 complete-runtime bpw after norms, headers, config, tokenizer, and manifest.
- **PrismML's conversion pipeline is proprietary.** First-party launch material says the 1-bit model was trained using Google v4 TPUs, but does not disclose whether that was QAT, distillation, another recovery process, or all of these.
- **Final weights do not identify the optimizer uniquely.** GPTQ/OBQ, projected/QAT training, distillation, equivalence transformations, and curvature-aware optimization can produce overlapping signatures.
- **Sign flips cannot change group energy.** For q = s*z with z in {-1,+1}, group energy is 128*s^2; only scales alter it.
- **Weight-space metrics are insufficient.** Require held-out perplexity, activation reconstruction, logit KL, task benchmarks, hard-export validation, and physical full-checkpoint bpw.
- **RMS is a control, not the recovered method.** It preserves source group energy but the released checkpoint generally uses larger learned/compensated scales and moves selected higher-precision norms.

## References

Full reverse-engineering report with methodology, per-layer data, and GPT 5.5 review: see `references/reverse-engineering-report.md` in this skill directory.

DGX Spark deployment guide — hardware sizing, multi-model serving architecture (vLLM + Triton), telecom anomaly detection pipeline design, and time-series foundation model integration: see `references/dgx-spark-deployment.md`.

BonsaiServe control layer design — scheduler/router for managing pools of small Q1 models on large-memory appliances, metric-to-model routing, score fusion, lifecycle automation, and v0.1 bootstrap sketch: see `references/bonsaiserve-control-layer.md`.

## Pitfalls

- bfloat16 models: load via PyTorch safetensors (`framework="pt"`) for bf16 support
- Requires `transformers`, `torch`, `safetensors`, `numpy` (install in a dedicated experiment virtual environment)
- Bonsai's internal sign refinement produces substantially worse raw weight reconstruction than fixed-sign RTN while retaining much greater functional quality; treat that as evidence for function-space optimization, not a known optimizer.
- Group size 128 is hardcoded (matching Bonsai's Q1_0 GGUF format)
- Activation-fitted scales must be optimized and scored on the positive FP16 deployment grid. Float32 values below the smallest positive FP16 silently become zero during export unless explicitly clamped and rounded.
- Positive finite FP16 scales are not sufficient for network stability. In the first controlled Qwen3-8B run, all 253 local objectives improved while unconstrained scales reached 156.5 and caused complete-model overflow after layer 2. Treat unconstrained activation-optimal scaling as a failed control; use an explicitly labeled source-relative trust region or regularizer, inspect scale-ratio tails, and make non-finite complete-model metrics a hard failure.
- Never hardcode a calibration/evaluation-disjointness claim. Derive it from pinned source partition identities and source-row hashes in the frozen protocol manifest, and bind each array to its role and token SHA-256.
- Captured dense activations directly define the scale-fitting objective; CUDA variation during capture is not benign. Pin model/data/software, seed execution, disable TF32, record hardware, and use artifact content hashes. Do not claim cross-GPU bitwise determinism without a replay control.
- Greedy OBQ sign-coordinate refinement is column-order dependent. Record the fixed order and test multi-sweep objective monotonicity; evaluate order sensitivity if OBQ becomes competitive.
- Safetensors file SHA-256 can differ across processes solely because metadata-map header ordering changes. For cross-run numerical identity, also compare a canonical content hash over sorted tensor name, dtype, shape, and raw bytes.
- The iterative methods (`refine`, `bonsai-like`) are 10× slower than `fast`/`rms` and need calibration data to be useful
- For task benchmarks, pin `lm-eval==0.4.12`, pass the already-loaded complete Q1 model to `HFLM(pretrained=model, tokenizer=tokenizer)`, and hash ordered sample identities (`doc_id`, document, prompt, target, filter hashes). Harness version alone does not prove that compared runs saw identical Hub rows or rendered prompts; reject rows whose identity hashes differ.
