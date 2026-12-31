---
name: diffusion-model-inference
description: "Use when benchmarking or serving diffusion/iterative models."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [mlops, inference, diffusion, sampling, benchmarking, serving, tesseract, stable-diffusion, time-series, anomaly-detection, cuda-graphs]
    related_skills: [llm-inference-workflows]
---

# Diffusion Model Inference (Benchmarking & Serving)

## When to Use

- User asks to benchmark, serve, or capacity-plan a diffusion / iterative-sampling
  model — image generation (Stable Diffusion, SDXL) or time-series anomaly
  detection (NV-Tesseract-AD, ImDiffusion).
- A bench/wrapper currently times "one forward pass per sample" but the model is
  actually a sampler (the numbers will be misleading by 100–1000×).
- User needs real per-item latency/throughput (not per-forward) to size a server
  or set batching timeouts.
- User is vendoring upstream diffusion model code into their own repo.

Do NOT use for: single-forward classifiers/LLMs (use `llm-inference-workflows`),
training loops (`llm-training-workflows`), or cloud-GPU market sizing
(`hf-model-vetting-and-deployment`).

## Overview

Use this umbrella whenever the model is a **diffusion / iterative sampler** rather
than a single-forward network. This changes the entire benchmarking and
capacity-planning calculus, and it's easy to get wrong by treating the model like
an ordinary one-pass network.

Key distinction:
- **Single-forward models** (MLPs, CNNs, transformers for classification) — one
  forward pass per item. A "one forward per sample" bench is meaningful.
- **Diffusion / iterative samplers** (Stable Diffusion, NV-Tesseract-AD,
  ImDiffusion, DDPM/DDIM/DPM-Solver family) — inference is a **sampling loop** of
  many denoiser forwards per item. A single-forward bench is meaningless.

## The cost model (why single-forward benches lie)

Real inference cost = `nsample × steps` denoiser forwards **per item**:

| Path | steps | nsample | forwards / item |
|------|-------|---------|-----------------|
| Full DDPM (accurate) | 500 | 15 | **7,500** |
| DPM-Solver (prod default) | 20 | 15 | **300** |

So a wrapper/benchmark that times "one forward pass per sample" underestimates
real per-item cost by ~100–1000×. Never size capacity or set batching timeouts
off a placeholder single-forward number.

## Benchmarking recipe

Benchmark **two things separately**, then report both:

1. **Denoiser forward** across a batch ladder (e.g. `[1,2,4,8,16,24,32,48,64,96,128]`).
   This is the CUDA-graph-compilable unit your batching machinery actually
   accelerates (`torch.compile(mode="reduce-overhead")` → CUDA graphs). Report
   p50/p99 ms and per-item ms. The per-item column's knee = the batch size that
   fills the GPU.
2. **Full per-item sampling loop** — both the fast path (DPM-Solver, e.g.
   `dpm_steps=20`) and the full path (DDPM, `num_steps=500`). This is the real
   per-item latency/throughput that determines serving capacity and
   `MAX_WAIT_MS`.

For a low-latency live-scoring server (e.g. anomaly flags on streaming data),
set `MAX_WAIT_MS` below ~half the p50 at your expected batch size — for
batch-1 live scoring that's a tiny number (don't wait, batch what arrives).
BUT: use the **full-window sampling number**, never the batch-1 denoiser
microbenchmark, for this — see "Batch-1 microbenchmarks are noise" below.

### Batch-1 microbenchmarks are noise — trust the full-window number

On identical code and GPU, batch-1 denoiser latency read 3.9 / 12.9 / 16.3 /
21.3 ms across runs (clock state, box load, cuDNN autotune variance). The
full-window sampling number was stable to ~2% run-to-run (1505 / 1540 / 1505 ms).
Rules:
- Never tune `MAX_WAIT_MS` or capacity off the batch-1 column of a ladder.
- Trust the full-window (bench 2) and batched-window numbers — they're stable.
- The batch-8+ per-item column is also stable; batch-1 is the unreliable one.

### Bench config must match the server's runtime settings

A bench that runs without `torch.backends.cudnn.benchmark = True` and
`torch.backends.cuda.matmul.allow_tf32 = True` is not measuring what serving
does — the FastAPI server's lifespan sets both. Set them in the bench's `main()`
too, or the numbers mislead (esp. bf16 conv1d kernel selection on Blackwell).

### No ladder padding for samplers

The placeholder-era transport padded requests to fixed ladder batch sizes to
keep CUDA-graph shapes stable. That is WRONG for a diffusion sampler: scoring
padded dummy rows through a sampler wastes `nsample × steps` forwards per dummy
row (4–13× per batch with a 400→100 window adapter). Score exactly the real
`n` rows; let the scorer sub-batch internally (see the window adapter section)
so VRAM stays bounded regardless of server `MAX_BATCH`.

### Batched-window scoring is the real serving mode

For live anomaly detection you score many windows, and running them **one at a
time is the worst option**: the denoiser's per-item cost drops steeply with
batch (measured ~6× from batch 1→8 on a 5070 Ti: 21.3 → 3.6 ms/item). Score `B`
windows **concurrently through one sampler call** (pass a `(B, K, L)` batch to
`dpm_solver_impute`) — far cheaper than B sequential single-window runs. The
server's queue + batch ladder should drive this mode, not per-request
single-window calls.

### VRAM grows with batch — and multi-process weight sharing won't save you

Diffusion AD models with per-channel attention (NV-Tesseract reshapes `B×K`
into the sequence dim) see VRAM scale with `batch × channels × attention` —
OOM at moderate batch (batch 32–48 OOMs a 16 GB card in fp32) even though the
weights are tiny (10 MiB). The memory is **activations, not weights**.

Do NOT reach for multiple processes sharing weights (MPS / process replication)
to fix this: each process still allocates its own activation space, so you OOM
*sooner*, plus each process costs ~1 GiB CUDA context. The GPU-native pattern is
**one process, N worker threads on separate CUDA streams, sharing one set of
weights** (activations per-stream). That's what the low-latency FastAPI server
pattern in `references/nv-tesseract-ad.md` uses.

### Benchmark hygiene: stop the ladder on OOM, empty_cache between sections

- Wrap each ladder step in `try/except torch.cuda.OutOfMemoryError` and stop the
  ladder there instead of crashing the whole run.
- Call `torch.cuda.empty_cache()` **between bench sections**. The allocator
  keeps large ladder segments reserved after an OOM — without this, a later
  section (e.g. the DDPM full-sampling bench) OOMs at batch 1 that it could
  otherwise run.

## Derive the real contract from the checkpoint, not the model card

Model cards frequently misstate size and omit input dims. Derive from the actual
checkpoint:

- **Feature/target dim** ← `embed_layer.weight.shape[0]` (or the embedding table
  of the conditioning encoder).
- **Window length / sequence length** ← the training config's `dataset.window_length`.
- **num_steps, layers, channels, heads** ← the config (`diffusion:` section).
- **Param count** ← `sum(p.numel() for p in model.parameters())`, or sum of
  state_dict tensors. Trust the config's own comments over marketing numbers
  (a card claimed "8M" but the config + checkpoint confirmed 2.44M).

## Dtype constraints

**Check the training config for `use_mixed_precision` before assuming fp16/bf16
is safe.** LayerNorm-heavy diffusion models can hard-fail in half precision
(`RuntimeError: mixed dtype ... expect parameter to have scalar type of Float`).
NV-Tesseract-AD's config pins fp32 (`use_mixed_precision: False`), so default
benchmarks to fp32.

**But before concluding "this model can't do bf16", check the upstream code for
hardcoded-float32 tensors.** The classic failure is a `time_embedding()` (or any
embedding builder) that hardcodes `torch.zeros(...)` / `torch.arange(...)` in
float32 regardless of model dtype — side_info then comes out fp32 while the
model is bf16 → LayerNorm dtype mismatch that LOOKS like "bf16 unsupported" but
is actually a code bug. On CUDA, bf16 LayerNorm works fine once dtypes match.

Fix: make the embedding builder dtype-following —
```python
pe = torch.zeros(shape, dtype=pos.dtype, device=pos.device)
div_term = 1 / torch.pow(10000.0, torch.arange(0, d_model, 2, dtype=pos.dtype, device=pos.device) / d_model)
```
and pass `dtype=dtype` when building timepoint tensors in the benchmark. After
this fix, bf16/fp16 work and roughly halve VRAM (Blackwell bf16 matmuls run at
2× fp32 rate) — worth one bench run before settling on fp32.

**Second dtype trap: DPM-Solver's fp32 noise schedule promotes the sample
mid-sampling.** The solver builds its schedule with `dtype=torch.float32`, so
its update arithmetic promotes the sample `x` back to fp32; the denoiser's
conv1d then sees fp32 input against bf16 weights →
`RuntimeError: Input type (float) and bias type (c10::BFloat16) should be the
same` at `input_projection`. Fix: cast at the model boundary inside the solver's
`model_fn` (the closure `dpm_solver_impute` passes to DPM_Solver):
```python
noise_pred = self.diffmodel(diff_input.to(observed_data.dtype), side_info, t_tensor, strategy_type)
```
`observed_data` is the pre-cast input, so `.to(observed_data.dtype)` restores
the model dtype. Without this, bf16 works for a plain forward but crashes in the
sampling loop — the failure shows up in `bench 2`, not `bench 1`.

**Third: bf16 speed is batch-dependent — measure both ends.** On a 5070 Ti the
bf16 denoiser is ~2× faster than fp32 at batch ≥8 (1.87 vs 3.29 ms/item), BUT
~3–5× *slower* at batch 1 (21 ms vs 3.9 ms) — a fixed per-call dtype-churn
overhead dominates at small batch. Full-window numbers: fp32 1.5 s/window
single, bf16 4.7 s single (worse!) but 0.62 s/window at batch 16 (better).
Rule: **fp32 for low-latency single-window, bf16 + batch ≥8 for throughput.**
Never assume "bf16 is faster" — bench the actual batch sizes you'll serve.

## Vendoring upstream model code

When you vendor a model's source into your repo (instead of installing the SDK):

- Copy the model files into a package dir (e.g. `tesseract_ad/`), add
  `__init__.py`.
- **Fix absolute imports**: upstream code often uses `from models.x import y`
  and `from utils.z import w` → make them relative (`from .x import y`).
- Watch for `sys.path.append` hacks in upstream code — harmless after the
  relative-import fix.
- Keep license headers intact (Apache-2.0 / MIT attribution).

## Window adapter (data source ↔ model window)

When your data window (e.g. 400 SNMP observations) doesn't match the model's
native window (100 steps), the scorer must slice and reassemble. Two strategies,
shipped as separate git branches so the user can A/B them:

- **consecutive**: split 400 into 4 disjoint 100-step chunks, score each,
  concatenate → 4 sub-scores, cheapest, coarse.
- **sliding** (stride 25): 100-step windows every 25 steps → 13 overlapping
  windows; average scores at each position → finer localization, ~3.25× the
  sampler work.

Implementation pattern (verified end-to-end):
1. Pad channels up to `target_dim` with zeros if the data has fewer series
   (16 → 40); error if more.
2. Per-window z-normalize each sub-window (`model._normalize_observed_data`).
3. **Run BOTH mask strategies and merge residuals** — the SDK uses two
   dataloaders (even/odd quarter masks) precisely so every timestep gets a
   score; a single strategy leaves half the window unscored. Per-timestep
   residual = `mean over channels of |recon - target|` on masked positions only.
4. **Sub-batch internally** (e.g. chunk=16 sub-windows per sampler call) so
   VRAM stays bounded regardless of server `MAX_BATCH` — sliding × many
   concurrent requests can exceed the model's batch-OOM point.
5. Reassemble with an overlap-averaging accumulator (add segment, count += 1,
   divide at the end).

The server `Model.__call__` contract stays `(B, TOTAL_LEN, C) -> (B, TOTAL_LEN)`;
all slicing/scoring lives in the scorer, transport stays untouched.

## Workflow: CPU-only dev box + real GPU box

The dev box may be CPU-only. You can still **verify** the model loads, shapes are
right, and both sampling paths run on CPU — only the latency numbers need the
real GPU. Ship the benchmark to the GPU box for representative numbers. On CPU,
shrink `num_steps` (e.g. to 50) for a fast smoke test of the sampling paths.

## Pitfalls

1. **`os.replace()` fails cross-device** when HF's cache lives on a different
   mount than the project (`Invalid cross-device link`, e.g. HF cache on
   `<hf-cache-dir>`). Use `shutil.copyfile(local, dest)` instead.
2. **Don't trust the model card** for param count or input dims — derive from
   the checkpoint's embedding table and the config's own comments.
3. **fp16/bf16 failures may be a code bug, not a hardware limit** — a
   `mixed dtype ... expect parameter to have scalar type of Float` error can
   come from hardcoded-float32 tensors in upstream embedding code, not from
   LayerNorm itself. Check for `torch.zeros(...)`/`torch.arange(...)` without
   `dtype=` in the model, fix to dtype-following, then re-test before assuming
   half precision is impossible (see "Dtype constraints").
4. **Window-length mismatch** when adapting a real-time data source to a model
   with a different native window (e.g. 400-obs analysis windows vs a 100-step
   model window). Build a window adapter (multiple sub-windows or overlapping
   windows); shapes won't line up on their own. See the "Window adapter"
   section below for the tested pattern.
5. **CUDA graphs across multiple streams can be fragile** with
   `torch.compile(mode="reduce-overhead")`. If you see wrong numbers/crashes at
   `WORKERS>1`, set `COMPILE=0` to isolate before chasing anything else.
6. **OOM at moderate batch on small cards** — per-channel attention reshapes
   `B×K` into the sequence dim, so VRAM grows fast with batch even for a tiny
   model. Stop the bench ladder on `OutOfMemoryError` and `torch.cuda.empty_cache()`
   between bench sections (reserved ladder segments can starve later benches).
7. **Don't fix "slow single-window" by replicating processes** — each process
   duplicates activation space and ~1 GiB CUDA context. Batch windows through
   one sampler call instead; the per-item cost drops several× with batch.
8. **CPU-only dev boxes break CUDA-only server code** — `torch.cuda.Stream()`,
   `torch.cuda.mem_get_info()`, and `.pin_memory()` all raise on a CUDA-less
   host (torch 2.11: `pin_memory()` fails with "No CUDA GPUs are available"
   even for CPU tensors). Guard every CUDA call behind `DEVICE.startswith("cuda")`
   (stream = None + `nullcontext()`, skip mem_get_info, pin only when CUDA) so
   the server can be smoke-tested on CPU and run on the GPU box unchanged.

## Cross-reference

- `llm-inference-workflows` pitfall: vLLM does NOT serve time-series /
  anomaly-detection models (NV-Tesseract, MOMENT, Chronos, LSTM-AEs). Use
  Triton or TorchServe for those.
- `mlops-model-workflows` covers Stable Diffusion / Diffusers image generation.

See `references/nv-tesseract-ad.md` for the verified NV-Tesseract-AD session
details (target_dim=40, window=100, num_steps=500, fp32) and a reusable
`bench_real.py` structure.
