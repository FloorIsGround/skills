# Multi-Model GPU Concurrent Load Test

Session date: 2026-06-22
GPU: Quadro K2200 (GM107 Maxwell, 4 GB VRAM, CUDA 12.2, Driver 535)
Driver: NVIDIA 535.309.01 (proprietary)
CUDA Toolkit: 12.2 (separate from driver)

## Models Tested

| Model | Format | Params | File size |
|---|---|---|---|
| `ibm-granite/granite-guardian-hap-38m` | transformers FP16 | 38M | ~76 MB |
| `SupraLabs/Supra-1.5-50M-instruct-exp-gguf` | Q4_K_M GGUF | 50M | ~28 MB |
| `unsloth/functiongemma-270m-it-GGUF` | Q4_K_M GGUF | 270M | ~152 MB | **Function-calling specialist** — NOT a general chat model. Use only with `tools` parameter for structured tool-call outputs. Raw output uses Google's custom `<start_function_call>` markup, not standard OpenAI `tool_calls`. |

## Key Techniques Discovered

### 1. VRAM Measurement Across Allocators

PyTorch CUDA and ggml CUDA (llama.cpp) use separate CUDA memory pools.
`torch.cuda.memory_allocated()` ONLY sees PyTorch's allocations.
Always use `nvidia-smi` when measuring total VRAM usage across frameworks:

```python
import subprocess
def get_vram():
    r = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,memory.total,memory.free",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=5
    )
    parts = [int(x) for x in r.stdout.strip().split(", ")]
    return {"used": parts[0], "total": parts[1], "free": parts[2]}
```

### 2. CUDA Build for llama-cpp-python

On Mint 22.3 with NVIDIA 535 driver (CUDA 12.2 runtime):

**Problem:** `CMAKE_ARGS="-DGGML_CUDA=ON" uv pip install llama-cpp-python --no-binary llama-cpp-python` fails
because CMake can't identify the CUDA compiler (GCC 13 + CUDA 12.2 incompatibility).

**Fix:** Install GCC 12, set host compiler, and pass `CMAKE_CUDA_HOST_COMPILER`:

```bash
sudo apt-get install -y gcc-12 g++-12 cuda-compiler-12-2 cuda-nvcc-12-2
export CC=/usr/bin/gcc-12
export CXX=/usr/bin/g++-12
export PATH=/usr/local/cuda-12.2/bin:$PATH
export CUDA_PATH=/usr/local/cuda-12.2
export CUDA_HOME=/usr/local/cuda-12.2
CMAKE_ARGS="-DGGML_CUDA=ON -DGGML_CUDA_F16=ON \
  -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/gcc-12" \
  uv pip install llama-cpp-python --no-binary llama-cpp-python
```

### 3. F16/BF16 vs Q4_K_M — Counterintuitive Speedup on Maxwell

On Maxwell GPUs (no tensor cores), **native F16/BF16 can be faster than Q4_K_M**
because the dequantization overhead of Q4 format outweighs the memory bandwidth
savings for small models:

| Model | Q4_K_M | F16/BF16 |
|---|---|---|
| Supra 50M | 0.21s per inference | **0.18s** (F16) |
| FuncGemma 270M | 0.41s per inference | **0.33s** (BF16) |

This is the opposite of typical GPU recommendations. Only use Q4 if VRAM is tight.

### 4. Concurrent Load — Real Results

```python
# Fresh session baseline: 6 MB used
# Load Granite HAP 38M (FP16):   +129 MB  (0.93s)
# Load Supra 50M (Q4_K_M):      +104 MB  (0.14s)
# Load Gemma 270M (Q4_K_M):     +757 MB  (0.95s)
# ──────────────────────────────────────
# Total: 990 MB / 4096 MB (24.2%)
# Free:  3100 MB
```

All three loaded simultaneously, inference on all three took **0.37s total**.

### 5. No Weight Compression Needed

At this model scale (38M–270M params), Q4_K_M GGUF files are already compressed.
No bitsandbytes, no 4-bit quantization tricks needed — the GGUF format handles it.
FP32 transformers at 38M params wastes 2x VRAM vs FP16 for zero accuracy gain.

## Test Script

A standalone test script (`gpu_model_test.py`) can be used to download models, run inference, measure VRAM, and test concurrent loading.
Run inside your test virtualenv: `source <venv>/bin/activate && python3 gpu_model_test.py`.
