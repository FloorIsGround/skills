# NV-Tesseract-AD: verified facts + bench_real.py recipe

Session-derived detail for benchmarking NVIDIA's NV-Tesseract-AD diffusion
anomaly-detection model on a local GPU (RTX 5070 Ti). Verified by loading the
actual HF checkpoint on a CPU-only dev box; latency numbers from repeated GPU
runs (torch 2.11.0+cu128).

## Model & assets

- HF repo: `nvidia/nv-tesseract-ad-diffusion` (Apache-2.0, released 2026-06-29)
- Files: `final_model.pth` (29.6 MB) + `curriculum_medium.yaml`
- SDK source: `github.com/NVIDIA/NV-Tesseract` → `ad_diffusion/` module
  - API: `from sdk.anomaly_analysis import perform_anomaly_analysis_with_diffusion`
  - Model class: `from models.main_model import TSDiffuser_Generic` (flat imports)
- Project repo: `<serving-harness-repo>`;
  GPU box: `<user>@<gpu-host>` at `<project-path>` (RTX 5070 Ti).

## Verified facts (from the checkpoint, not the card)

- **`target_dim = 40`** — read from `sd['embed_layer.weight'].shape[0]`.
  The config default says 18 but is "overridden based on dataset"; the real
  checkpoint is 40. Never assume.
- **window length `L = 100`** — `config['dataset']['window_length']`.
- **`num_steps = 500`**, diffusion layers=6, channels=128, nheads=8,
  `diffusion_embedding_dim=256`, timeemb=256, featureemb=64.
- **2.44M params** — the HF card claims "8M" but the config's own comment says
  "~2.4M parameters" and the checkpoint confirms 2.44M. Trust the checkpoint.
- **fp32 by default** — `use_mixed_precision: False`.
- Denoiser input contract: `(B, 2, K=40, L=100)` + side_info `(B, 320, 40, 100)`.
  `input_dim=2` because `is_unconditional=0` (conditional model).

## Dtype bugs found in vendored code (all three, fixed)

1. **`time_embedding()` hardcoded float32** — `torch.zeros(...)` /
   `torch.arange(...)` without `dtype=` made side_info fp32 against a bf16
   model → spurious `mixed dtype ... expect parameter to have scalar type of
   Float` at LayerNorm. Fix: dtype-following tensors
   (`dtype=pos.dtype, device=pos.device`) + pass `dtype=` for timepoints.
   Verified bf16 runs after this fix.
2. **DPM-Solver fp32 promotion** — the solver's noise schedule is fp32, so its
   update arithmetic promotes the sample to fp32 mid-sampling; the denoiser's
   conv1d then sees fp32 input vs bf16 weights →
   `Input type (float) and bias type (c10::BFloat16) should be the same` at
   `input_projection`. Fix: inside the solver's `model_fn` closure,
   `noise_pred = self.diffmodel(diff_input.to(observed_data.dtype), side_info, t, strat)`.
   This failure appears in bench 2 (sampling loop), not bench 1 (plain forward).
3. **bf16 speed is batch-dependent** (not a bug, a behavior): ~2× faster than
   fp32 at batch ≥8, ~3–5× SLOWER at batch 1 (fixed per-call dtype churn).
   fp32 for low-latency single-window; bf16 + batch ≥8 for throughput.

## Measured on RTX 5070 Ti (stable numbers across runs)

- **Single window, DPM-Solver 20 × nsample=15 (300 fwd): ~1.5 s/window fp32**
  (stable: 1505 / 1540 / 1505 ms). The earlier 5.1 s reading was inflated by a
  ladder OOM starving bench 2 — empty_cache() between sections fixed it.
- Batched windows fp32: ~1.0 s/window at B=4–8 (ms/fwd scales ~linearly with B:
  5.1 → 8.3 → 14 → 28 → 61 — latency-bound per forward, NOT throughput-bound;
  batching buys only ~1.5×).
- bf16 batched: 830 ms/window @ B=8, **0.62 s/window @ B=16** (~1.85× vs fp32).
- Denoiser per-item (batch ≥8): **~3.4–3.9 ms fp32, ~1.9–2.4 ms bf16**.
- **Batch-1 denoiser microbenchmark is NOISE** — read 3.9 / 12.9 / 16.3 / 21.3 ms
  on identical code across runs (clock/load/autotune variance). Never tune off it.
- **OOM at batch 48 fp32 / 96 bf16** on 16 GB (activations, not weights — the
  model is only 10 MiB; attention reshapes B×K into the seq dim).
- Bench must set `cudnn.benchmark=True` + `allow_tf32=True` to match the
  server's lifespan settings, or numbers mislead (esp. bf16 conv1d on Blackwell).

## Serving config (what the user settled on)

Per-window cost = `nsample × dpm_steps × per-forward`. Server defaults:
`SEQ_LEN=400` (SNMP window), `N_CHANNELS=16`, `STRATEGY=consecutive|sliding`,
`NSAMPLE=5`, `DPM_STEPS=10` (~250 ms/window target fp32), `DTYPE=fp32`,
`COMPILE=0`. Stacked levers: bf16 (2×, at batch) × nsample 15→5 (3×) ×
dpm_steps 20→10 (2×) × batch 4–8 (1.5×) ≈ 1.5 s → 150–250 ms/window.

## Inference cost model

- Full DDPM: `nsample × num_steps` denoiser forwards per window
  (15 × 500 = **7,500**)
- DPM-Solver: `nsample × dpm_steps` (15 × 20 = **300**)
- Anomaly score = reconstruction residual (MAE) between the median of `nsample`
  imputed samples and the target window — computed post-sampling, not from the
  denoiser directly.

## bench_real.py structure (reusable)

```python
# 1) load
config = yaml.safe_load(open("weights/curriculum_medium.yaml"))
ckpt = torch.load("weights/final_model.pth", map_location="cpu", weights_only=False)
sd = ckpt["model"] if isinstance(ckpt, dict) and "model" in ckpt else ckpt
target_dim = sd["embed_layer.weight"].shape[0]
model = TSDiffuser_Generic(config, device=device, target_dim=target_dim, ratio=0.7)
model.load_state_dict(sd); model = model.to(device, dtype).eval()

# 2) build a batch (dtype-following timepoints — see dtype bug note above)
obs = torch.randn(B, K, L, dtype=dtype); gt = torch.ones_like(obs); gt[:, :, L//2:] = 0.0
tp = torch.arange(L, dtype=dtype, device=device).unsqueeze(0).expand(B, -1)
side = model.get_side_info(tp, gt)
strat = torch.zeros(B, dtype=torch.long)
x = model.set_input_to_diffmodel(obs, obs, gt)   # (B,2,K,L)

# 3) denoiser forward (bench unit)
out = model.diffmodel(x, side, torch.full((B,),50,dtype=torch.long), strat)

# 4) full sampling paths (shrink num_steps for fast CPU smoke test)
norm, mean, std = model._normalize_observed_data(obs)
model.dpm_solver_impute(norm, gt, side, nsample, strat, num_steps=20)  # fast path
model.impute(norm, gt, side, nsample, strat)                            # full DDPM
```

Benchmark two things: (a) the denoiser forward across a batch ladder (CUDA-graph
unit), and (b) full per-window sampling (DPM + DDPM) for real per-window latency.
Also bench **B windows concurrently through one sampler call** — that's the real
serving mode. Set `MAX_WAIT_MS` below ~half the full-window p50 (NOT the noisy
batch-1 microbenchmark).

## Window adapter (400 obs → 100-step model windows)

- **consecutive**: 4 disjoint 100-step chunks, scores concatenated (cheapest).
- **sliding** (stride 25): 13 overlapping windows, scores averaged (finer).
- Both were shipped as separate git branches (`feat/window-consecutive`,
  `feat/window-sliding`) so the user could A/B them on the GPU box.
- Scorer pattern: pad channels 16→40, per-window z-normalize, run BOTH mask
  strategies (even/odd quarters) and merge for full per-timestep coverage,
  sub-batch ≤16 sub-windows per sampler call (VRAM guard), overlap-average on
  reassembly. Contract stays `(B, 400, 16) -> (B, 400)`.
- Server transport notes: NO ladder padding (scoring dummy rows through a
  sampler wastes 4–13× compute); device-aware worker/start/stats so the server
  runs on CPU for smoke tests (`torch.cuda.Stream` / `mem_get_info` /
  `pin_memory()` all fail on CUDA-less hosts — guard behind
  `DEVICE.startswith("cuda")`).

## Adapting to a real-time data source

The user's SNMP analysis windows are **400 observations**; the model's native
window is **100**. The adapter must reconcile 400 → 100 (see above). Shapes
won't line up on their own.
