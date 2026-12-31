# DGX Spark Deployment for Q1 Binary Models & BonsaiServe

**Generated:** July 2026  
**Context:** Research session evaluating DGX Spark (NVIDIA GB10) as deployment target for Q1-g128 compressed models, telecom time-series anomaly detection, and multi-model serving alongside small LLMs.

---

## DGX Spark Hardware Summary

| Spec | Value |
|------|-------|
| SoC | GB10 Grace Blackwell (20-core Arm + Blackwell GPU) |
| Memory | **128 GB unified CPU-GPU** (NVLink-C2C coherent) |
| Bandwidth | **~273 GB/s** |
| Compute | 1 PetaFLOP AI (FP4), 31 TFLOPS FP32 |
| TDP | 240W |
| Price | ~$4,699 |
| Networking | 2× 200GbE QSFP (can cluster 2 units) |
| Preloaded | NVIDIA AI Enterprise stack: vLLM, Triton, NIM, TensorRT, CUDA |

## Why It Fits Q1 Binary Models

Q1 binary models are tiny (1.15 GB for an 8B-param model). The DGX Spark's 128 GB unified memory is the only sub-$5K system that gives GPU-accessible capacity like this:

| Model | Q1 Size | Models that fit in 128 GB |
|-------|---------|--------------------------|
| Qwen2.5-0.5B Q1 | ~80 MB | ~1,600 |
| Qwen2.5-1.5B Q1 | ~240 MB | ~530 |
| Qwen3-8B Q1 | ~1.15 GB | ~110 |
| Custom 100M classifier Q1 | ~15 MB | ~8,500 |

The 273 GB/s bandwidth is the bottleneck vs consumer GPUs (RTX 4090: 1,008 GB/s) or Apple Silicon (M2 Ultra: 800 GB/s), but that doesn't hurt as much for tiny models — the entire model fits in cache-friendly chunks and continuous batching can saturate GPU compute.

**Real benchmarks (Kubesimplify Day 2):**
- Qwen2.5-3B BF16: 26 tok/s single → 477 tok/s aggregate at concurrency=16 (8× scaling)
- Gemma 4 31B NVFP4: 6 → 92 tok/s aggregate

## BonsaiServe Architecture on DGX Spark

The ideal deployment serves **both** LLM-style classifiers (via vLLM) and time-series / anomaly models (via Triton) on the same box:

```
DGX Spark (BonsaiServe node)
├── vLLM (port 8000) — autoregressive models
│   ├── Bonsai-8B Q1 (general reasoning / routing)
│   ├── Custom Q1 classifiers (×N, each ~15-100 MB)
│   └── Continuous batching for concurrent users
│
├── Triton Inference Server (port 8001) — non-LLM models
│   ├── MOMENT-1 forecasting (0.3B params, ~600 MB FP16)
│   ├── LSTM-AE per metric stream (×40, each ~1M params)
│   ├── Anomaly scoring → alert pipeline
│   └── Python backend ensembles for model chaining
│
└── 128 GB unified memory → all models resident at once
```

### Serving Stack Decision Table

| Model Type | Best Engine | Why |
|-----------|-------------|-----|
| Autoregressive LLM (text gen, next-token scoring) | **vLLM** | PagedAttention, continuous batching, Q1 GGUF support |
| Time-series forecasting | **Triton Python backend** or **TorchServe** | Fixed-window forward pass, no KV cache needed |
| Binary classifier (scikit-learn, XGBoost) | **Triton Python/ONNX** | Simple forward pass, tiny models |
| LSTM-AE anomaly detector | **Triton ONNX** | Export from PyTorch → ONNX, fast inference |
| Any HuggingFace transformer (not text-gen) | **Triton Python** or **HuggingFace TGI** | Not vLLM-compatible unless autoregressive |

## Time-Series Foundation Models for Anomaly Detection

### MOMENT (open source, best for PoC)
- **Size:** MOMENT-1-large = **0.3B params** (~600 MB FP16)
- **Capabilities:** forecasting, classification, anomaly detection, imputation
- **Stack:** Pure PyTorch via `momentfm` package on PyPI
- **Deployment:** TorchServe, Triton Python backend, or raw FastAPI
- **DGX Spark fit:** 200+ MOMENT instances in 128 GB

### NVIDIA NV-Tesseract (NIM-optimized)
- **nv-tesseract-forecasting:** Transformer with MOMENT encoders + forecasting head
- **nv-tesseract-ad-diffusion:** Diffusion-based anomaly detection model
- **Deployment:** NVIDIA NIM microservices (pre-optimized containers)
- **DGX Spark fit:** First-class support via NVIDIA AI Enterprise stack

### Amazon Chronos-2
- **Architecture:** T5 encoder (NOT decoder-only) — runs via HF Transformers
- **Size:** 200M–1.5B param variants
- **Deployment:** Standard PyTorch serving (not vLLM-compatible)
- **DGX Spark fit:** Good, small enough to batch many variants

## Time-Series and vLLM: Important Limitation

**vLLM does NOT natively support time-series models.** Its architecture (PagedAttention, KV-cache, continuous batching) is designed for autoregressive text generation. Time-series models like MOMENT, Chronos, and NV-Tesseract do not:
- Generate tokens autoregressively
- Use KV caches
- Benefit from PagedAttention

**Workaround:** Serve time-series models through **Triton Inference Server** (part of DGX Spark's bundled stack), and run LLMs through vLLM alongside it. They coexist on the same memory pool.

For pure classification from structured features (e.g., anomaly/no-anomaly from extracted metrics), you CAN use vLLM's next-token logit scoring on a tiny Q1 language model. The key insight: treat a small Q1 model as a classifier by scoring tokens, not generating text.

## Telecom Anomaly Detection Pipeline (Proven Architecture)

From recent literature, the most practical pipeline for telecom network monitoring:

```
Network metrics (40+ streams)
    │
    ├─ LSTM-Autoencoder (per-metric or multi-metric)
    │     → Reconstruction error → anomaly score
    │     (Achieves F1=0.843 on edge devices — tiny model)
    │
    ├─ MOMENT-1 or Chronos foundation model
    │     → Multi-metric multi-horizon forecast
    │     → Deviation from forecast = anomaly signal
    │
    └─ Binary classifier on concatenated anomaly features
          → Final anomaly/no-anomaly per time window
```

### Datasets for PoC

| Dataset | Description | Best For |
|---------|-------------|----------|
| **CESNET-TimeSeries24** | 40 network flow metrics from real ISP, 4+ months, labeled anomalies. Published in Nature Scientific Data Feb 2025. Available in Parquet on Zenodo. | **Primary choice** — real telecom data |
| **CESNET-CompoundMetric24** | Companion dataset, richer compound flow features | Anomaly detection |
| **Kaggle Network Traffic Anomaly** | Network traffic with normal/malicious labels | Binary classification baseline |
| **KDD Cup 1999** | Classic, dated — baseline only | — |

CESNET-TimeSeries24 is the gold standard: it's from an actual ISP (CESNET3, Czech NREN), spans months of continuous monitoring, and explicitly includes both forecasting and anomaly detection tasks.

## Pricing / Alternatives Comparison

| | DGX Spark | Mac Studio (M2 Ultra) | RTX 4090 PC | Used RTX 3090 ×2 |
|---|---|---|---|---|
| **Price** | $4,699 | $3,699 (64 GB) / $5,699 (128 GB) | ~$3,500 | ~$1,200–1,600 |
| **Memory BW** | 273 GB/s | 800 GB/s | 1,008 GB/s | 1,862 GB/s combined |
| **GPU memory** | 128 GB unified | 128 GB unified | 24 GB VRAM | 48 GB VRAM |
| **Small-model capacity** | ✅ Hundreds of Q1 models | ✅ Hundreds | ❌ VRAM-limited | ❌ VRAM-limited |
| **Single-seq latency** | Average | ✅ Excellent | ✅ Excellent | ✅ Excellent |
| **Training** | Limited (Arm, no NCCL) | ❌ (Metal) | ✅ Best | ✅ |
| **Power** | 240W | ~200W | ~450W | ~700W |

**The tradeoff:** DGX Spark wins on memory capacity/price and power efficiency. It loses on bandwidth/compute density per dollar. For BonsaiServe's use case (many small models resident simultaneously), it's the best option at the price point — no other $4,700 system offers 128 GB of coherent GPU-accessible memory.

## Key Pitfalls

- **Arm toolchain:** CUDA binaries built for x86 won't work. Stick to NVIDIA's official Docker images (nvcr.io) which ship arm64 builds of vLLM, Triton, PyTorch, etc.
- **vLLM max-num-seqs:** Keep low on DGX Spark. vLLM's own blog says it's better suited to **small-batch inference** than high-concurrency serving. Increase concurrency via multiple vLLM instances on different ports, each handling a subset of models.
- **Training is not the focus:** The GB10 lacks NCCL and has limited FP8 compute. Use it as a **dedicated inference appliance** — train models on cloud GPUs, deploy the Q1 compressed versions here.
- **Two-unit clustering:** The 200GbE QSFP ports let you link two Sparks, doubling capacity for larger models. Realistic for 180B+ parameter models across 2 units.
- **Time-series model deployment:** Plan for Triton, not vLLM. vLLM cannot natively serve MOMENT/Chronos/NV-Tesseract. Design the serving layer as a multi-engine stack from the start.

## Key References

- LMSYS DGX Spark review: https://www.lmsys.org/blog/2025-10-13-nvidia-dgx-spark/
- vLLM on DGX Spark blog: https://vllm.ai/blog/2026-06-01-vllm-dgx-spark
- Kubesimplify Day 2 (throughput benchmarks): series on blog.kubesimplify.com
- "Four Inference Engines One Box" (Michael Hannecke): Medium, June 2026
- MOMENT: https://huggingface.co/AutonLab/MOMENT-1-large + https://github.com/moment-timeseries-foundation-model/moment
- NV-Tesseract forecasting: https://huggingface.co/nvidia/nv-tesseract-forecasting
- NV-Tesseract AD: https://huggingface.co/nvidia/nv-tesseract-ad-diffusion
- CESNET-TimeSeries24: https://zenodo.org/records/13382427
- Bonsai-8B GGUF (Q1_0): https://huggingface.co/prism-ml/Bonsai-8B-gguf
- NVIDIA DGX Spark User Guide: https://docs.nvidia.com/dgx/dgx-spark/
