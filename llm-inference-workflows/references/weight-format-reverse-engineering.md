# Weight Format Reverse Engineering

Session 2026-06-24. Methodology and findings for comparing model weight formats.

---

## Overview

Given an original FP16/BF16 model and a compressed (quantized, binary, ternary) variant, you can reverse-engineer the compression method by comparing weight tensors element-by-element — **without a GPU**, using only CPU + NumPy + safetensors.

This is particularly powerful when you have both the input (original) and output (compressed) of the compression function, as with PrismML/Bonsai (public FP16 Qwen3-8B + public 1-bit Bonsai 8B).

## Requirements

- **CPU only** — no GPU needed for weight analysis
- **RAM**: peak ~2-3 GB if doing layer-by-layer (load one shard at a time)
- **Disk**: ~5-6 GB (shard files cached temporarily, deleted after comparison)
- **Python**: numpy, safetensors, huggingface_hub (all pip-installable)
- **48 GB RAM machine**: comfortably handles this workflow

## Practical Methodology

### Step 1: Discover the compressed format

Read the safetensors header (first 8 bytes + JSON) to identify tensor dtype, shape, and layout without loading the full file:

```python
import struct, json

with open(shard_path, 'rb') as f:
    header_len = struct.unpack('<Q', f.read(8))[0]
    header = json.loads(f.read(header_len))

for name, info in header.items():
    if name == '__metadata__': continue
    start, end = info['data_offsets']
    nbytes = end - start
    nparams = 1
    for s in info['shape']: nparams *= s
    print(f"{name}: dtype={info['dtype']}, shape={info['shape']}, "
          f"bytes={nbytes}, bytes/param={nbytes/nparams:.2f}")
```

Bytes/param tells you the format immediately:
- 2.0 → FP16/BF16
- 1.125 → Q1_0_g128 (1-bit + FP16 group scale)
- 0.5 → pure binary (no group scales)
- 0.58 → ternary with pack

### Step 2: Detect group-wise structure

For suspected 1-bit formats, read the first few groups and check for unique absolute values per group of 128:

```python
from safetensors import safe_open

with safe_open(shard_path, framework="numpy") as f:
    tensor = f.get_tensor(key)
    flat = tensor.flatten()
    n_groups = len(flat) // 128

    groups_pure = 0
    for i in range(min(n_groups, 100)):
        group = flat[i*128 : (i+1)*128]
        if len(np.unique(np.abs(group))) <= 1:
            groups_pure += 1

    print(f"Pure binary groups: {groups_pure}/100")
```

If ~100% of groups have exactly 1 unique absolute value → it's Q1_0_g128 format.

### Step 3: Handle BF16 conversion (if original model uses it)

Some models (Qwen3) use BF16 which NumPy can't decode natively. Convert manually:

```python
def bf16_to_fp32(raw_bytes):
    """BF16 = upper 16 bits of FP32. Shift left 16 bits."""
    bf16_u16 = np.frombuffer(raw_bytes, dtype=np.uint16)
    fp32_u32 = bf16_u16.astype(np.uint32) << 16
    return fp32_u32.view(np.float32)
```

### Step 4: Sign agreement analysis

Compare sign preservation as a function of original weight magnitude:

```python
qwen_signs = np.sign(qwen_weights)
bonsai_signs = np.sign(bonsai_weights)
qwen_abs = np.abs(qwen_weights)

for threshold in [0.001, 0.005, 0.01, 0.02, 0.05, 0.1]:
    mask = qwen_abs >= threshold
    if mask.sum() > 0:
        agree = (qwen_signs[mask] == bonsai_signs[mask]).mean()
        print(f"|w| >= {threshold}: {agree*100:.1f}% sign preservation")
```

This curve tells you whether the method preserves large-weight signs and only optimizes small ones.

### Step 5: Scale formula investigation

Compare the compressed group scales against candidate formulas:

```python
for g in range(n_groups):
    s, e = g*128, (g+1)*128
    qwen_scale = np.mean(np.abs(qwen_flat[s:e]))  # candidate
    bonsai_scale = np.unique(np.abs(bonsai_flat[s:e]))[0]  # actual

# Test: mean, RMS, max, median, sqrt(max*mean), etc.
# Correlation and ratio analysis
corr = np.corrcoef(candidate_scales, actual_scales)[0, 1]
ratio = (actual / candidate).mean()
```

### Step 6: Reconstruction error

Measure how much information the compression preserves:

```python
original = qwen_weights.astype(np.float32)
reconstructed = bonsai_weights.astype(np.float32)

cosine_sim = np.dot(original, reconstructed) / (
    np.linalg.norm(original) * np.linalg.norm(reconstructed))

energy_ratio = np.sum(reconstructed**2) / np.sum(original**2)
```

## Key Finding: PrismML/Bonsai Reverse Engineering

### Sign preservation (Layer 0 MLP down_proj, 50M weights)

| Weight magnitude | Sign agreement | Interpretation |
|---|---|---|
| |w| >= 0.050 | 100.0% | Large weights: signs never flipped |
| |w| >= 0.020 | 97.3% | Almost always preserved |
| |w| >= 0.010 | 91.9% | Mostly preserved |
| |w| >= 0.005 | 87.8% | Some flips |
| |w| >= 0.001 | 83.9% | More flips |
| All weights | 82.9% | Near-zero: ~50/50 coin flip |

**100% of sign flips happen in weights with |w| < 0.05.** Method preserves direction of important weights, optimizes sign of noise to minimize reconstruction error.

### Cross-layer pattern (June 2026 analysis)

Comparing all 7 `down_proj` tensors across layers 0-6 revealed a clear pattern:

| Layer | Sign flip rate | RMS ratio | Energy ratio |
|-------|---------------|-----------|-------------|
| 0 | 17.1% | 1.004 | 1.008 |
| 1 | 32.2% | 0.924 | 0.832 |
| 2 | 33.8% | 0.941 | 0.860 |
| 3 | 29.6% | 0.989 | 0.971 |
| 4 | 19.8% | 1.012 | 1.021 |
| 5 | 20.1% | 1.043 | 1.092 |
| 6 | 18.9% | 1.031 | 1.063 |

**Correlation r=-0.87 between sign flip rate and RMS ratio** — signs and scales are NOT independent. They are jointly optimized per layer (soft QAT-style distillation, not a closed-form formula). Deeper layers flip more signs when the scale is compressed, and flip fewer when inflated.

### Detecting coupled optimization vs pure PTQ

If the method is pure PTQ, sign flip rate stays constant (~0% for optimal PTQ) regardless of scale. If it's coupled joint optimization, sign flips increase as scale deviates from optimal. Check with:

```python
# If you have multiple layers' data
sign_flip_rates = [layer_0_flip_pct, layer_1_flip_pct, ...]
rms_ratios = [layer_0_rms_ratio, layer_1_rms_ratio, ...]
corr = np.corrcoef(sign_flip_rates, rms_ratios)[0, 1]
# |r| > 0.5 → coupled optimization (QAT, distillation)
# |r| < 0.2 → independent PTQ per layer
```

## Full Reverse-Engineering Script (q1_compress.py)

A reusable tool was built during this session that implements both PTQ strategies AND cross-layer validation:

**Location:** `<local-path>/q1_compress.py`

**Strategies:**
- `fast` — sign(w) × mean(|w|): mathematically optimal per-group PTQ. ~14× compression.
- `rms` — sign(w) × RMS(w): energy-preserving. About same ratio.
- `refine` — iterative sign/scale optimization (needs calibration data).
- `bonsai-like` — interpolated MSE/RMS scale with sign refinement (experimental).

**Commands:**
```bash
python q1_compress.py analyze <model_path> --limit 5    # Weight distribution
python q1_compress.py fast <model_path> --out ./q1_out  # Pure PTQ compression
python q1_compress.py rms <model_path> --out ./q1_out   # RMS-based
python q1_compress.py validate <bonsai_fp16_dir> <original_dir>  # Compare methods
```

### Group scale formula

- Scales are ~1.26× the mean absolute value of the group (r=0.896 correlation)
- Not exactly mean(|w|), not RMS, not max — something in between
- Energy is preserved to ~100.8% (by design — scales calibrated for energy conservation)
- For lm_head: 540 unique scales across 4.8M groups → scales themselves are quantized

### Format details confirmed

- Group size: 128 weights
- Each group: 128 sign bits + 1 FP16 scale = 16 + 128 bits = 144 bits → 1.125 bits/weight
- Layernorms NOT compressed (stay in FP16)
- All projection weights (q/k/v/o_proj, gate/up/down_proj) fully binarized
- Embeddings and LM head fully binarized

### Notable: vocab size difference

Qwen3-8B: 151,936 tokens
Bonsai 8B: 151,669 tokens (267 fewer — likely tokenizer normalization)

## Pitfalls

1. **Shard mismatch**: Different repos shard tensors differently. Check which tensors are in which shard before comparing — you can't always load the same layer from both without downloading different shards.

2. **BF16 vs FP16**: Original models may use BF16 (Qwen3) while compressed models use FP16. These need different dtype handling. NumPy doesn't support BF16 natively — manual conversion needed.

3. **Vocab size mismatch**: Compressed models may truncate rare tokens. Align comparisons on the smaller vocab dimension.

4. **Disk space**: Full Qwen3-8B is ~16GB across 5 shards. Download only the shards containing your target layers to save space. Shard headers tell you which tensors are where.

5. **Large shards time out**: Some shards are 2-4 GB. HuggingFace downloads may timeout at default settings. Use cached downloads and check partial availability.
