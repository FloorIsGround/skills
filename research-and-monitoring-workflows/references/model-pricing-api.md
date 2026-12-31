# Model Pricing & Capability Research via OpenRouter API

## Why OpenRouter

OpenRouter aggregates 300+ models across 30+ providers under a single API. Their `/api/v1/models` endpoint returns structured JSON with architecture, pricing, and context windows — ideal for programmatic comparison without scraping each provider individually.

## Key Endpoint

```
GET https://openrouter.ai/api/v1/models
```

Returns a `data` array. Each model object has:

```json
{
  "id": "provider/model-name",
  "architecture": {
    "modality": "text->text",                // or "text->text,image->text"
    "input_modalities": ["text", "image"],     // tells you it's vision-capable
    "output_modalities": ["text"]
  },
  "pricing": {
    "prompt": "0.00000010",   // per-token (convert to $/M * 1,000,000)
    "completion": "0.00000040",
    "input_cache_read": "0.00000005"  // cached-prompt discount
  },
  "context_length": 1048576,
  "vendor": { "name": "google" }
}
```

## Filtering Vision Models

The single-field check is fragile — some models lack `input_modalities` or use a different schema. Use the **multi-strategy approach** below for robust detection:

```python
import json, requests

models = requests.get("https://openrouter.ai/api/v1/models").json()["data"]
vision = []

for m in models:
    mid = m.get("id", "")
    arch = m.get("architecture", {}) or {}
    inputs = arch.get("input_modalities", [])
    modal = arch.get("modality", [])
    desc = str(m.get("description", "")).lower()

    # Strategy 1: input_modalities (most reliable)
    if isinstance(inputs, list) and "image" in inputs:
        vision.append(m); continue

    # Strategy 2: known prefix list (catches providers with non-standard schemas)
    if any(mid.startswith(p) for p in VISION_PREFIXES):
        vision.append(m); continue

    # Strategy 3: description keyword + modality (fallback)
    for kw in ["vision", "multimodal", "visual", "image understanding"]:
        if kw in desc and isinstance(modal, list) and "text" in modal and "image" in modal:
            vision.append(m); break

# Sort by input price
for m in vision:
    p = m["pricing"]
    m["prompt_per_M"] = float(p["prompt"]) * 1_000_000
vision.sort(key=lambda m: m["prompt_per_M"])
```

The reusable script `scripts/openrouter-vision-pricing.py` under this skill packages the above with CLI flags (`--top`, `--min-context`) and outputs a formatted table including cost per 1M images.

## Practical Cost Metric: $/1M Images

Vision model costs are easier to reason about as "cost per million images" than per-token. With ~1K tokens per image (typical for Gemini/GPT-4o-mini encoding of a moderate-res image):

```
cost_per_1M_images = float(model["pricing"]["prompt"]) * 1_000_000  # via 1K tokens/image
```

The `$/1M img` column in the script's output uses: `prompt_price * 1000` (i.e., 1K tokens × $/token × 1M images ÷ 1K = prompt_price × 1000).

## CAPTCHA Avoidance When Researching

Search engines (DuckDuckGo, Google) may CAPTCHA bot-driven searches. For model/pricing research, skip the browser and hit the API directly:
- **OpenRouter**: `curl -s https://openrouter.ai/api/v1/models | python3 or_vision_pricing.py`
- **HuggingFace**: `curl -s "https://huggingface.co/api/models?search=vision&sort=downloads&direction=-1"`
- **Artificial Analysis**: direct API or `artificialanalysis.ai/models` as a structured data target
```

## Benchmark Cross-Reference Sources

Once you have candidate models, cross-reference against:

- **Open VLM Leaderboard** (HuggingFace): `opencompass/open_vlm_leaderboard` — 285 VLMs across 31 benchmarks (MMMU, MathVista, OCRBench, ChartQA, MMBench, MMStar, etc.)
- **Artificial Analysis** (`artificialanalysis.ai/models`): Intelligence index + price + speed charts per model
- **LMSys Chatbot Arena (Vision)**: Elo ratings for vision tasks (lmarena.ai, but currently redirects to arena.ai)
- **OpenRouter Rankings** (`openrouter.ai/rankings?category=images`): Usage-volume-based rankings for image-capable models

## Useful Filters for Dev Work

For a development-focused vision model, filter for:

```python
good = [
    m for m in vision
    if 0 < m["prompt_per_M"] <= 2.0           # affordable
    and m.get("context_length", 0) >= 100_000  # usable context window
    and "free" not in m["id"]
    and "deprecated" not in m["id"]
]
```

## Pricing Tiers Reference (as of July 2026)

| Tier | Input $/M | Representative Models |
|------|-----------|----------------------|
| 🟢 Budget | $0.04–0.12 | Amazon Nova Micro ($0.04), Nova Lite ($0.06), Qwen3-VL-8B ($0.08), Reka Edge ($0.10), Gemini 2.5 Flash Lite ($0.10), Llama 4 Scout ($0.10), GPT-4o-mini ($0.15) |
| 🟡 Mid | $0.12–0.50 | Qwen3-VL-32B ($0.10), GPT-5.4 Nano ($0.20), Gemini 3.1 Flash Lite ($0.25), Claude 3 Haiku ($0.25), Gemini 2.5 Flash ($0.30), Llama 3.2-11B Vision ($0.35), Kimi K2.5 ($0.38) |
| 🔶 Value | $0.50–2.00 | Claude 3.5 Haiku ($0.80), o4-mini ($1.10), Gemini 2.5 Pro ($1.25), GPT-5 Chat ($1.25), Gemini 3.5 Flash ($1.50) |

## Known Quirks

- **Free models** (`:free` suffix) have rate limits and may route through slower providers — useful for prototyping but not for production.
- **OpenRouter pricing differs from direct API pricing** (OpenAI direct vs OpenRouter marked-up). For production workloads, check the provider's own pricing after identifying candidates.
- **Context length in OpenRouter's response** is the raw maximum; actual per-provider limits may differ — check `top_provider.context_length`.
- The `modalties` field (`text->text` vs `text->text,image->text`) is less reliable than checking `input_modalities` for vision capability.
