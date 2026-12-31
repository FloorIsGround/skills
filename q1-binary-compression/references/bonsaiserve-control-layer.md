# BonsaiServe: Multi-Model Control Layer Design

**Context:** Design research session (July 2026) exploring a control/scheduler layer for managing many small Q1-binary models and time-series models on a DGX Spark or similar large-capacity inference appliance.

**Status:** Concept notes — implementation not started.

---

## The Gap

No off-the-shelf control layer exists for managing many small models on a single large-memory GPU appliance. Existing serving stacks (vLLM, Triton, NIM) handle the inference plane, but none provide:

1. **Model pool management** — deciding which models to keep resident, which to load on demand, and which to evict
2. **Metric-to-model routing** — directing each metric stream or request to the appropriate model endpoint
3. **Score fusion** — combining anomaly scores from multiple models into a single decision
4. **Lifecycle automation** — spinning up/down model instances based on load or schedule
5. **Batching across models** — grouping requests across different models into efficient GPU batches

## Architecture Concept

```
┌─────────────────────────────────────────────────────────┐
│                  BonsaiServe Control Layer                 │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Input Sources    Routing Layer        Inference Pool    │
│                                                          │
│  ┌──────────┐    ┌──────────────┐    ┌────────────────┐ │
│  │ Metrics  │───▶│ Router/      │───▶│ Model Pool     │ │
│  │ Streams  │    │ Scheduler    │    │ (Resident in   │ │
│  │ (Kafka/  │    │              │    │  128 GB memory)│ │
│  │  HTTP)   │    │ • Dispatch   │    │                │ │
│  └──────────┘    │ • Load mgmt  │    │ ├─ Bonsai-8B   │ │
│                  │ • Batch fmt  │    │ ├─ Q1 binary   │ │
│  ┌──────────┐    │ • Scheduling │    │ │   classifiers │ │
│  │ API      │───▶│              │    │ ├─ NV-Tesseract│ │
│  │ Requests │    └──────────────┘    │ ├─ TTM/MOMENT  │ │
│  └──────────┘                       │ └─ Custom LSTM │ │
│                                      └────────────────┘ │
│                                              │           │
│                                      ┌───────▼────────┐ │
│                                      │ Score Fuser    │ │
│                                      │ • Weighted avg │ │
│                                      │ • Voting       │ │
│                                      │ • Threshold    │ │
│                                      │ • Alert router │ │
│                                      └────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## Building Blocks That Already Exist

| Component | Existing Tool | Gaps |
|-----------|--------------|------|
| **Model loading/unloading** | Triton REST API (`POST /v2/repository/models/{name}/load`) | No automatic scheduling |
| **Ensemble pipelines** | Triton ensemble mode | Static DAG — can't reroute dynamically |
| **Metrics** | Prometheus (vLLM + Triton both expose) | No cross-model fusion logic |
| **Multi-model serving** | Triton concurrent model execution | No batching acros models |
| **NIM microservices** | NV-Tesseract NIM container | Single-model focused |

## What This Means for Q1 Binary Models

BonsaiServe is the natural extension of Q1 compression. The compression makes models tiny (~15 MB for a 100M-param classifier). The control layer makes them usable at scale. Without the control layer, you just have a pile of GGUF files; with it, you have a self-managing inference fleet that:

- Keeps the 50 most-used models hot in DGX Spark memory
- Loads less-used models on demand (~150ms cold start from disk for a 15 MB Q1 model)
- Routes each incoming metric to the right model(s)
- Reports anomaly scores per-model and fused
- Scales horizontally across multiple DGX Sparks via the 200GbE network

## v0.1 Suggestion

A Python script that:
1. Polls a Kafka topic or HTTP endpoint for metrics
2. Builds requests per configured routing rules (YAML config)
3. Calls Triton REST API for each model
4. Fuses scores via configurable strategy (max, weighted avg, voting)
5. Writes results back to a Kafka topic / HTTP endpoint / database

```python
# bonsaiserve_v0_1.py — minimal bootstrap
# Config: YAML defining {model_name: {trigger, input_map, threshold, weight}}

import yaml, requests, json

TRITON_URL = "http://localhost:8001"

def route(metric_stream):
    with open("routing.yaml") as f:
        config = yaml.safe_load(f)
    scores = {}
    for model_name, cfg in config["models"].items():
        inp = {k: metric_stream[k] for k in cfg["input_map"]}
        resp = requests.post(
            f"{TRITON_URL}/v2/models/{model_name}/infer",
            json={"inputs": inp}
        )
        scores[model_name] = resp.json()["outputs"][0]["data"]
    # Fuse logic here
    return fused_score
```

## Key Pitfalls

- **Latency hiding:** Model pool management must pre-load or keep hot to avoid stalling inference on model load. Q1 models' tiny size helps (millisecond load), but the scheduler still needs to predict which models are needed.
- **Cross-model batching:** vLLM batches requests to the same model. Batching across different models requires a custom scheduler or running multiple vLLM/Triton instances. The 128 GB memory favors "one instance per model" for small models.
- **State management:** Time-series models have internal state (forecast horizon, history window). Stateless binary classifiers don't. The router needs to know which is which.
- **Arm toolchain:** DGX Spark runs on Arm64. Custom Python deps need arm64 wheels or source builds.
