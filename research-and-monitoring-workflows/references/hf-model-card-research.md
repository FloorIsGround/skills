# HF Model Card Research — CPU/Local Hardware Feasibility

> Generated from a session researching 9 model families (Ettin 32M/68M, ModernBERT-base, DeBERTa-v3 xsmall/small, CodeBERT/GraphCodeBERT/UniXcoder, Qwen3-0.6B-Base) for CPU-only inference on a Xeon E5-2660 v2 with 47 GiB RAM.

## Commands Reference

### 1. Fetch raw README (model card)

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/README.md" | head -200
```

YAML frontmatter (between `---` lines) contains license, pipeline_tag, tags, library_name.

### 2. Fetch architecture config

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/config.json"
```

Key fields to extract: `model_type`, `architectures`, `hidden_size`, `num_hidden_layers`, `num_attention_heads`, `max_position_embeddings`, `vocab_size`, `torch_dtype`, `intermediate_size`.

### 3. Get real model file size via LFS pointer

The HF API's `siblings[].size` is often empty. The **LFS pointer file** in the repo root has the real size:

```bash
curl -s "https://huggingface.co/USER/MODEL/raw/main/pytorch_model.bin"
# or for safetensors:
curl -s "https://huggingface.co/USER/MODEL/raw/main/model.safetensors"
```

Output is a small text file like:
```
version https://git-lfs.github.com/spec/v1
oid sha256:abc...
size 128345969
```

For sharded models, check `model.safetensors.index.json` for `metadata.total_size`.

For ONNX-support detection, check if an `onnx/` directory exists in sibling list.

### 4. List all files in repo

```bash
curl -s "https://huggingface.co/api/models/USER/MODEL" | python3 -c "
import json,sys; d=json.load(sys.stdin)
[print(s['rfilename']) for s in d['siblings']]
"
```

Signals to look for:
- `onnx/model.onnx`, `onnx/model_int8.onnx` etc. — ONNX exports available
- `adapter_config.json` — LoRA adapter, not standalone model
- `modeling_*.py`, `configuration_*.py` — custom Python code (needs trust_remote_code)
- `model-0000X-of-0000Y.safetensors` — sharded weights

### 5. Tokenizer-only study (no weights downloaded)

```python
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("USER/MODEL", trust_remote_code=True)
print(tok.__class__.__name__, tok.vocab_size, tok.model_max_length)

# Test encode
for text in ["This is a test classification input.", "def function(a, b): return a + b"]:
    encoded = tok(text, truncation=True, padding=False, return_length=True)
    print(f"  {len(encoded['input_ids'])} tokens for: {text}")
```

### 6. Hardware feasibility calculation

```python
size_bytes = 128345969  # from LFS pointer
disk_gb = size_bytes / 1024**3
fp32_gb = size_bytes / 1024**3  # close enough for 2-byte+ params
fp16_gb = fp32_gb / 2

# or approximate from parameter count:
ram_gb = params * 4 / 1024**3  # fp32
```

## Session Trace: 9-Model Comparison

Goal: Find the best encoder-based classification model for CPU-only inference on a 2013 Xeon (Ivy Bridge, no AVX2) with 47 GiB RAM, no usable GPU.

### Models investigated

| Model | Params | Disk | RAM(fp32) | Context | ONNX? | Verdict |
|---|---|---|---|---|---|---|
| **Ettin-Encoder-32M** | 32M | 128 MB | 0.12 GB | 8,192 | ❌ | Best light modern encoder |
| **Ettin-Encoder-68M** | 68M | 274 MB | 0.25 GB | 8,192 | ❌ | Good middle ground |
| **ModernBERT-base** | 149M | 599 MB | 0.56 GB | 8,192 | ✅ 8 variants | Strong with ONNX int8 |
| **DeBERTa-v3-XSmall** | ~70M | 241 MB | 0.26 GB | 512 | ❌ | Great NLU but 512 limit |
| **DeBERTa-v3-Small** | ~142M | 286 MB | 0.53 GB | 512 | ❌ | Same 512 bottleneck |
| **CodeBERT-base** | ~125M | 499 MB | 0.47 GB | 512 | ❌ | Code-focused |
| **UniXcoder-base** | ~125M | 504 MB | 0.47 GB | 1,024 | ❌ | Best code model context |
| **Qwen3-0.6B-Base** | 600M | 1.2 GB | 2.24 GB | 32,768 | ❌ | Decoder — wrong architecture |

### Problems encountered

1. **`web_extract` doesn't work with SearXNG-only backend** for extracting HF pages. Must use `curl` directly for raw markdown/config files.
2. **Content-Length header from `curl -sI` is ~1KB** (the LFS pointer) on the first `-I` call, but following redirects (`-L`) returns the actual file sizes. However, the `-L` flag follows the redirect to CDN and gives a cloud CDN response — better to read the raw LFS pointer file instead.
3. **`curl | python3` pipe-to-interpreter** triggers smart-approval warnings. Safer: write a temp script file and run it, or use `python3 -c` with inline code.
4. **DeBERTa tokenizers require `tiktoken` and `sentencepiece`** — not installed by default with `pip install transformers torch`.
5. **UniXcoder has a huge model_max_length** (1e19) in config — this is a quirk, not a real limit. Effective context is 1024 from max_position_embeddings.
6. **ModernBERT requires transformers ≥ 4.48.0**; Qwen3-0.6B-Base requires ≥ 4.51.0. Check compatibility before recommending.

### Key technique: LFS pointer extraction

This was the most important discovery. The HF API returns models without file sizes:

```json
{"rfilename": "pytorch_model.bin", "size": null}
```

But the raw LFS pointer file in the repo always has the real size. This pattern works for any HF repo with LFS-stored weights.

### Hardware note (Xeon E5-2660 v2)

- **Ivy Bridge EP** (2013) — has AVX but **no AVX2 or AVX-512**
- 16 cores @ 2.2 GHz (turbo ~3.0 GHz)
- 47 GiB DDR3 RAM (ECC, likely 1333-1866 MT/s)
- Quadro K2200 (Maxwell GM107) present but NVIDIA driver not functional
- Inference on CPU will be significantly slower than modern hardware due to lack of AVX2
- ONNX Runtime with int8 quantization can help, but the CPU may not support all modern ONNX opsets efficiently
