---
name: llm-inference-workflows
description: "Use when serving models, utility inference, or gateways."
version: 1.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [mlops, inference, quantization, gguf, llama-cpp, constrained-generation, logits, classification, structured-output, provider-comparison, pricing, dgx-spark, time-series, multi-engine-serving, anomaly-detection]

---

# LLM Inference Workflows

## Overview

Use this umbrella for local and production inference decisions: quantized model formats, local runtimes, constrained output generation, and throughput optimization for small-label classification. It consolidates formerly separate skills for GGUF quantization, Guidance constrained generation, and binary-classification throughput.

Detailed legacy notes are preserved under `references/`.

## When to Use

- User wants to run an LLM locally on CPU, Apple Silicon, NVIDIA, or consumer hardware.
- User asks about GGUF, llama.cpp, Ollama/LM Studio, or quantization levels.
- User needs guaranteed JSON/XML/regex/grammar-constrained output.
- User has a classification workload dominated by prompt processing or TTFT.
- User wants to choose between generation, constrained decoding, and next-token scoring.
- User needs structured output via Pydantic models, JSON schemas, or regex constraints.
- User needs Hugging Face Hub model discovery, DSPy optimization, W&B tracking, or evaluation harnesses.
- User wants to run SWE-bench/DeepSWE benchmark evaluations.
- User asks about **choosing a cloud API provider** or routing hosted inference by workload, cache reuse, latency, cost, and required capabilities. Respect explicit model/provider choices when comparing hosted endpoints.

## Inference Strategy Router

| Need | Use | First recommendation |
|---|---|---|
| Local model on consumer hardware | GGUF + llama.cpp/Ollama/LM Studio | Start with `Q4_K_M` or `Q5_K_M`; use imatrix for low-bit quality |
| Guaranteed structured syntax | Guidance / grammar-constrained generation | Use regex/select/grammar when output must be syntactically valid |
| Binary/few-class classification | Native trained readout; next-token scoring for generative models | Preserve classifier/decision heads and publisher packing; use verified single-token labels only when the chosen model is generative |
| OpenAI-compatible high-throughput serving | vLLM/llama.cpp server | Pick based on hardware, model format, and logits/LoRA needs |
| Choosing a cloud API provider for open models | Cross-provider pricing research | See *Hosted API Provider Comparison* below |

## GGUF / Quantization Notes

- Convert HuggingFace models to FP16 GGUF, then quantize.
- `Q4_K_M` is the usual quality/size starting point; `Q5_K_M` or `Q6_K` when quality matters; `Q2/Q3` only under strong memory constraints.
- Use importance matrices for Q4 and below when quality matters.
- For long-context hosting comparisons above 32K, treat official NVFP4 as a typical compression floor rather than substituting sub-4-bit options as equivalent. Compare hardware at matched weight precision, context, KV-cache precision and concurrency; estimate hybrid sliding/full-attention cache explicitly and separate memory fit from measured long-context prefill/decode performance.
- For Apple Silicon, build/use Metal and offload as many layers as appropriate.
- For CPU, tune physical thread count and prompt batch size; do not assume GPU settings help.

## Quantized Adapter Precision Contract

1. Inspect the actual loader/config before recommending a lower quant: record quantized weight format, unquantized modules, compute dtype, adapter dtype, activation and KV-cache precision separately. A QLoRA run with BF16 compute can already have 4-bit NF4 base linear weights; neither all model tensors nor all training state are thereby 4-bit.
2. Distinguish NF4, bitsandbytes FP4 and NVIDIA NVFP4. NF4-to-FP4 changes the representation at the same nominal weight bit width, not a further bit-width reduction. Verify the target runtime's exact packing, scales and hardware path instead of treating all FP4 names as interchangeable.
3. Separate post-training quantization, higher-precision adapter training over a frozen quantized base, and quantization-aware training/distillation targeting deployment errors. Verify current framework and architecture support before proposing QAT; software fake-quant quality evidence does not establish native low-bit serving throughput.
4. Freeze behavior, prompts, data, decoding, preparation and cache precision while studying weight format. Compare the existing policy under the target quant first, then target-format recovery if authorized. Keep behavioral improvements on a fixed quant separate from a quantization-robustness round so effects remain attributable.
5. Re-evaluate the actual exported artifact after adapter merging and requantization; a successful adapter reload over its original quantized base does not prove exported-policy equivalence. Measure real multi-turn actions, correction retention, stopping, output completeness, memory and latency rather than prose plausibility alone.

## Constrained Generation Notes

- Use constrained generation for structured outputs that still require natural-language model reasoning.
- Use fixed selections for enum/class choices instead of unconstrained free text.
- Use regex/grammar constraints for IDs, dates, JSON fragments, code-like syntax, and strict forms.
- Do not overconstrain early: strict grammars can fail or slow generation if the model is not prompted into the right structure.

## Native decision models

For Liquid D1, preserve the publisher's `SystemOne` renderer, native packing and trained yes/no readout rather than replacing them with generated text or arbitrary `A/B` logits.

## Utility-Model Gateways

1. **Resolve the task before selecting the serving engine.** For utility gateway work, start with forecasting, classification, native decisions and explicitly configured service passthroughs, not a chat-LLM platform. Treat a tentative parameter ceiling as a sizing hint unless the user makes it a requirement; runtime compatibility and measured memory are the admission constraints. Keep hardware acquisition separate when deferred.
2. **Preserve native inputs and outputs.** Define capability-specific JSON contracts for series, features, labels and scores rather than converting everything to chat prompts. Keep chat compatibility optional. Record requests, samples, latency and actual backend usage in their native units; never report characters or classification results as generated tokens.
3. **Separate registry, routing and execution.** Make model/service IDs, aliases, capabilities and backend selection configuration-driven. Give adapters explicit load/readiness/infer/close contracts and concurrency limits. Reject unknown or unsupported capabilities before dispatch; do not infer support from stub method presence or inherit synthetic KV capacity from an LLM scheduler.
4. **Constrain service passthroughs at configuration time.** Accept only operator-configured destinations, methods and capabilities, not caller-supplied URLs or headers. Resolve backend credentials from protected configuration, never forward gateway keys/cookies, disable redirects and ambient proxies, bound request and response bytes, sanitize errors and avoid automatic retries for potentially mutating calls. Persist operational metadata without input/output bodies.
5. **Reuse legacy serving code selectively.** Inspect actual runtime paths and source/WIP before adopting an old gateway or worker. Preserve useful account/key and queue mechanisms, but do not port model-specific prompt formats, hardcoded model rosters or fabricated resource counters as universal abstractions. Keep development checkouts distinct from remote deployment; an authorized refactor does not imply restarting existing workers.
6. **Verify in layers and label them.** Run adapter/contract tests, bounded-concurrency and cancellation tests, disposable-database accounting tests, then a loopback HTTP smoke with an explicitly labeled fixture backend. Report that as transport evidence, not real-model inference. Resolve and pin an actual forecasting/decision artifact before claiming support for a casually named candidate; do not invent its repository ID or substitute a deterministic demo as model output. Keep implemented, fixture-tested, real-model-tested and deferred capabilities distinct.

Use `references/per-model-async-queue.md` for bounded admission, synchronous-execution ownership and shutdown requirements.

For demand-loaded publisher implementations, distinguish the inference API from the serving lifecycle: custom `system_one`/`generate` code supplies neither HTTP admission nor automatic unloading. Keep a small supervisor separate from a disposable model worker, coalesce simultaneous cold starts, bound queues and cancellation, and serialize GPU model ownership across switches. End the worker process to release its CUDA context rather than relying on `empty_cache` or unloading models while calls still run. Preserve native D1 schemas/readouts separately from generative chat; reviewed read-only checkpoint pins and offline local loading avoid fetching changed executable model code on each cold start. On Windows/Turing, verify eager FP16 and documented PyTorch fallbacks before attempting Triton/FlashAttention/compilation; fallback availability is not evidence of fast or memory-efficient long-context inference.

## Classification Throughput Notes

For classification, preserve a native trained classifier/decision readout when available. For a generative model used as a classifier, do **not** default to generating `yes`/`no`.

For that generative-model case, prefer:
1. Short fixed prompt ending in `Label:`
2. Candidate labels that tokenize to one token
3. One forward pass over the prompt
4. Compare next-token logits for label IDs
5. Batch by similar sequence lengths

This removes sampler, stop-sequence, grammar, and decode overhead when the answer is just a label.

## Optimization Order

1. Clarify output: free-form, structured, or fixed label.
2. Shorten prompt and remove unnecessary chat ceremony.
3. Choose runtime with required access: logits, grammar, LoRA, batching, server API.
4. Quantize only after quality target and hardware constraints are clear.
5. Batch/length-bucket before custom kernels.
6. Benchmark end-to-end with realistic prompt lengths.

## Structured Generation — Outlines

### Structured-output provider capabilities (json_schema vs json_object)

Not every OpenAI-compatible provider honors `response_format: json_schema` on every model — some silently ignore the schema and return prose. Cheaper "flash"-tier models often support only `json_object` (classic JSON mode), which guarantees valid JSON syntax but does NOT enforce a schema. When selecting a model for a structured-extraction pipeline:

1. Probe the exact capability the caller needs — a generic chat 200 proves nothing.
2. If the caller hard-requires `json_schema` (e.g. Vercel AI SDK `generateObject()`), filter the provider catalog on that; flash models may be excluded.
3. If the caller can tolerate `json_object` + prompt-described shape + local validation, the flash tier opens up — typically 3-10x cheaper.
4. As a last resort, patch the caller from `generateObject` to `generateText` + manual parse to downgrade the requirement. Document the patch so future upgrades re-assert it.

Probe the selected endpoint with the caller's actual schema/tool requirements; a low-cost flash model with JSON mode plus local validation may suffice. If Firecrawl is used only for markdown extraction, check whether its LLM path is needed before configuring another paid model. See the no-LLM self-hosted Firecrawl reference in `linux-service-operations` for the configuration workflow.

### Outlines

Outlines provides zero-overhead structured generation via Finite State Machines (FSM). Use when you need guaranteed valid JSON/XML/code output from local models.

**Core API:**
```python
import outlines
from pydantic import BaseModel

model = outlines.models.transformers("microsoft/Phi-3-mini-4k-instruct")

# Choice (classification)
generator = outlines.generate.choice(model, ["positive", "negative", "neutral"])

# JSON from Pydantic
class User(BaseModel):
    name: str
    age: int
generator = outlines.generate.json(model, User)

# Regex constraint
generator = outlines.generate.regex(model, r"[0-9]{3}-[0-9]{3}-[0-9]{4}")
```

**Supported backends:** Transformers (HuggingFace), llama.cpp (GGUF), vLLM (high throughput), OpenAI (limited).

**Key advantage:** FSM filters invalid tokens at each step — 100% valid outputs with zero retry overhead. 1.2-2x faster than post-generation validation.

**When to choose Outlines over alternatives:** Using local models, need maximum inference speed, want Pydantic support, require zero-overhead structured generation. For API models with retry, use Instructor instead.

**References:** See `references/extreme-quantization-landscape.md` for a survey of 1-bit/ternary quantization approaches (PrismML/Bonsai post-training compression vs BitNet native low-bit training), including what's actually published vs proprietary, and `references/weight-format-reverse-engineering.md` for the full cross-layer analysis methodology.

## Notebook GPU subscription entitlements

- Check the product FAQ's eligibility exclusions before transferring advertised paid-plan compute to student, promotional or extended-free-trial accounts. Google AI's public plan page can advertise Colab compute while the [Colab FAQ](https://research.google.com/colaboratory/faq.html) explicitly excludes Google One free trials. Distinguish AI-plan bundles from separately verified Colab education subscriptions; verify the actual account's subscription and compute balance before claiming entitlement.
- Treat compute units as metered credits, not fixed GPU hours. Refresh the selected runtime's consumption rate and distinguish idle allocation, session lifetime and accelerator availability. Separate notebook-based personal inference from unattended external serving: Colab's all-tier restrictions on web service offerings unrelated to interactive Colab compute remain distinct from extra free-tier restrictions on remote control and distributed workers. Do not recommend tunnels or alternate queue transports as a way around these restrictions.

## Dedicated GPU Rental Comparisons

- Compare the same resident weight precision, context/KV dtype, concurrency and single-node GPU count. Multiply per-GPU rates in code; distinguish on-demand, spot/bid floors, reserved commitments and serverless prices.
- Verify primary provider rate cards rather than aggregator snippets. An RTX PRO 6000 price may describe a 24/48 GB MIG slice instead of the full 96 GB GPU; headline shared/time-scheduled rates are not dedicated-card prices.
- Separate published SKU/rate, presently orderable single-node capacity, and measured workload throughput. Do not infer higher availability from fleet size, an SLA, a pricing page or animated availability counters; check count-specific inventory and quotas when authenticated access is available. An uptime SLA is not a capacity reservation.
- For multi-GPU inference require the GPUs in one supported instance/topology with P2P, enough host RAM/disk and compatible drivers/custom kernels. Four separately available GPUs do not establish a TP4 host. Include storage lifetime, setup/compile time and transfer fees, especially repeated model downloads after preemption.
- Read pricing terms through to deployment links. Packet.ai's public rate card at inspection distinguished waitlisted Dynamic RTX PRO 6000 pricing from whole-card Dedicated capacity; preserve that distinction rather than advertising the headline as a rentable cluster. Refresh all rates and stock before recommendations or rental.

## Hosted API Provider Comparison

1. **Preserve the requested model and routing intent.** Resolve a human model name to its exact catalog ID; keep a requested dated snapshot rather than substituting a floating alias. Record provider preferences separately for cache-reuse, cold, and latency-sensitive work. Do not replace an explicit provider choice with `:floor` or an unrestricted cheapest-provider policy.
2. **Discover endpoints before reading credentials.** Retrieve `GET https://openrouter.ai/api/v1/models` to identify the model and `GET https://openrouter.ai/api/v1/models/{author}/{slug}/endpoints` for that exact model's serving providers. Public catalog checks require no paid generation. Filter and save metadata programmatically; expose only the requested providers and relevant price/capability fields.
3. **Compare complete endpoint workloads.** Use one endpoint's uncached-input, cache-read, cache-write where applicable, output/reasoning, tier, and discount terms together. Convert per-token rates with `Decimal`. Do not stitch model-page minimum prices across providers, infer quality from a universal quantization ranking, or call a low cache-read rate the cheapest complete request.
4. **Make affinity and fallback explicit.** Verify current provider selectors and caching behavior in the official routing docs. Separate provider ordering, allowlists, fallback, and session affinity; an affinity hint is not an authorization boundary. Keep private role contexts isolated even when seeking cache reuse, and record any actual serving-provider switch.
5. **Bound experiments before dispatch.** Record the user's approved spending scope; a total initial allowance must not reset per country, child agent, retry, or restart. Include supporting calls and outstanding attempts. Shared-key account totals are not project totals. Explicit temporary API-key reuse does not authorize copying secrets into a repo, changing the source app's configuration, or borrowing OAuth credentials. Never silently change from free/subscription inference to paid billing.
6. **Separate discovery from verification.** Catalog declarations establish advertised capabilities, not live tool/schema behavior, cache hit rates, privacy eligibility, or successful provider pinning. Run separately authorized, bounded smoke tests and attribute every physical attempt; keep unavailable usage/cost distinct from zero and avoid double-counting nested rollups or token subsets. Preserve the provider's exact decimal cost alongside an upward-rounded integer authority charge; tiny rounding differences are not extra inference attempts. Verify the selected model/provider and private-tool-to-publish trajectory by reading back persisted attempts and domain effects, not merely an HTTP 200. A model may use indexed references without a suggested search or choose no initiative; record actual behavior instead of forcing a successful demo.

Refresh live rates and billing terms instead of relying on static price winners or fee percentages. Prefer concise labeled bullets over wide comparison tables in chat.

### Vercel AI Gateway free-model probes

Load `references/vercel-free-model-probes.md` for exact catalog/eligibility requests, free-only provider pinning, card-versus-paid-tier admission, reasoning-control validation, runtime rate-limit discovery and isolated sim concurrency tests. A successful `none` smoke with zero reasoning on a trivial task does not establish reasoning-off behavior on harder prompts; zero price does not establish account eligibility. Keep inference latency, admission waits and full actor time separate.

### Output allowance and completion integrity

Treat an output-limit increase as a cross-layer contract, not a one-line `max_tokens` edit. Use a workload-appropriate configurable allowance, honoring the user's requested range rather than carrying a tiny smoke-test cap into normal reasoning/tool use. Snapshot the selected limit per job; align endpoint support, conservative reservations, request/history bytes, final/tool-response limits, HTTP bounds and job lifetime without resetting the shared budget or replaying old work.

Classify normalized and native finish reasons before executing tools or declaring completion. A length-limited, empty, blocked or malformed response is not a successful final answer merely because it contains no tool calls. Validate a complete tool batch before effects, retain the actual charge or unresolved hold even when output is unusable, and require explicit authorization for another paid attempt. Persist safe finish metadata without dumping provider reasoning or response bodies into operational telemetry.

See `references/provider-pricing-comparison.md` for the endpoint discovery recipe, cache-aware cost equation, output-envelope change checklist, metadata reduction, and budget/telemetry checks. For ChatGPT plan OAuth, load `chatgpt-plan-oauth-diagnostics` rather than assuming an OpenRouter-compatible request body or billable-token accounting.

## Model Discovery, Serving, and Evaluation

Beyond inference optimization, this section covers the broader MLOps toolchain for model management:

### Hugging Face Hub

- Model search, download, and upload via `huggingface_hub` library.
- Always pin model revision/commit for reproducibility.
- Check VRAM requirements before downloading — `model.safetensors.index.json` has size info.

### DSPy

- Programmatic prompt optimization via modules and optimizers.
- Use when you have a pipeline of LLM calls that need joint optimization.
- Start with `dspy.ChainOfThought` and `dspy BootstrapFewShot`.

### Weights & Biases (W&B)

- Experiment tracking, model versioning, and hyperparameter sweeps.
- Integration: `wandb.init()`, `wandb.log()`, `wandb.finish()`.
- Useful for comparing training runs and sharing results.

### Evaluation Harnesses

- `lm-eval-harness` for standardized model evaluation (MMLU, HellaSwag, etc.).
- `inspect-ai` for task-specific evaluation with custom scorers.
- Always specify the exact eval version and model config for reproducibility.

### SWE-Bench / DeepSWE Evaluation

For evaluating coding models on software engineering tasks:

```bash
uv tool install git+https://github.com/datacurve-ai/pier
uv tool install mini-swe-agent
```

**Critical: Config passing.** Pier's `-c` flag loads its own JobConfig, NOT mini-swe-agent config. Use `--ak config_file=<path>` instead.

**Responses API trap:** Pier forces `litellm_response` (Responses API) for `openai/` models. Fix: embed `model_class: litellm` in the YAML config for Chat Completions.

**Cost tracking IS accurate** — Pier reads `usage.cost` from the provider API response directly, giving real costs in `trial/result.json` even for custom providers.

**References:** `references/swe-benchmark-evaluation.md` (full setup guide), `references/gpu-readiness-debugging.md` (Proxmox VM / Secure Boot driver troubleshooting).

### Model Editing / Refusal Work

- OBLITERATUS and related analysis workflows for studying model behavior.
- Use for understanding refusal patterns, knowledge localization, and targeted edits.

## Multi-Model Concurrent Serving on Limited VRAM

When running several small models (SLMs 38M–270M params) simultaneously on a single GPU with limited VRAM (e.g. 4 GB):

### Per-model async queue serving pattern

For a single-process FastAPI server serving multiple models with independent workloads, use **per-model `asyncio.Queue`s** so a long Granite inference doesn't block a short Supra response. Each model gets its own queue + background worker + thread pool slot. See `references/per-model-async-queue.md`.

### Using PyTorch + llama.cpp GGUF Together

These two allocators (PyTorch CUDA + ggml CUDA) do **not** share a memory pool. `torch.cuda.memory_allocated()` will not see llama.cpp's allocations. Always use **`nvidia-smi --query-gpu=memory.used`** when measuring total VRAM across frameworks.

### Real-world VRAM footprints (Quadro K2200, 4 GB)

| Model | Format | GPU VRAM | Load time | Notes |
|---|---|---|---|---|---|
| Granite Guardian HAP 38M | FP16 (transformers) | ~130 MB | ~1s | Binary toxicity classifier — outputs `{"label":"HAP"/"Not HAP", "score": <float>}` |
| Supra 1.5-50M | Q4_K_M GGUF | ~105 MB | ~0.14s | Tiny instruct model |
| Supra 1.5-50M | F16 GGUF | ~175 MB | ~0.14s | Faster than Q4_K_M on Maxwell GPUs (no tensor cores) |
| FunctionGemma 270M-it | Q4_K_M GGUF | ~760 MB | ~0.95s | ⚠️ Function-calling specialist, NOT a general chat model. Google's custom `<start_function_call>` markup. |
| FunctionGemma 270M-it | BF16 GGUF | ~1,063 MB | ~1.16s | Faster than Q4_K_M on Maxwell. 270M params. Deduplicate repeated calls in output. |
| FunctionGemma 270M-it | Q8_0 GGUF | ~800 MB | ~1s | (as above) |

**Expected concurrency on a 4 GB card:**
- Granite HAP + Supra 50M + Gemma 270M = **~990 MB total = ~24% VRAM**
- Remaining ~3 GB free for KV caches, inference, and more models
- You could fit 3–4 more similar-sized SLMs before hitting limits

### Strategy for always-loaded task queue

```python
# Load once at startup — keep warm on GPU
hap_model = AutoModelForSequenceClassification.from_pretrained(..., device_map="cuda:0")
supra_llm = Llama(model_path=supra_gguf, n_gpu_layers=-1, ...)
gemma_llm = Llama(model_path=gemma_gguf, n_gpu_layers=-1, ...)

# Dispatch tasks inline — 0 load latency
def guardrail(text):
    return hap_model(...)  # ~0.87s

def quick_answer(prompt):
    return gemma_llm.create_chat_completion(...)  # ~0.4s
```

### Precision Tiers (Maxwell / Pascal GPUs — No Tensor Cores)

Quadro K2200 (GM107, compute 5.0) lacks native BF16/FP8 tensor cores. This changes the optimization calculus:

- **F16/BF16 can be faster than Q4_K_M** on Maxwell GPUs because there are no tensor cores to accelerate quantized matmuls. The dequantization overhead of Q4_K_M outweighs its memory bandwidth savings for small models. Measured: Supra 50M Q4_K_M 0.21s vs F16 0.18s; FuncGemma 270M Q4_K_M 0.41s vs BF16 0.33s.
- Still, the absolute differences are small enough that format choice should prioritize ecosystem compatibility over raw throughput.
- **FP16 in PyTorch** works via software conversion — use `torch.float16` on model load.
- **GGUF quant levels** are baked into the file, run natively.
- **Q4_K_M** wins for fitting larger models into VRAM — the speed difference only shows up when VRAM isn't the bottleneck.
- **F16 GGUF** for tiny models (< 200 MB) is fine and avoids the dequant overhead.
- **FP32 transformers** (~150 MB for 38M params) wastes VRAM for no gain — always use FP16.

For this class of tiny SLM, there is never a reason to do weight compression (bitsandbytes 4-bit, etc.) — the raw Q4_K_M GGUF files *are* the compressed format, and they load fully on GPU with no extra tooling.

### Reference Script

The test notes at `references/multi-model-gpu-test.md` document the full procedure, VRAM measurements, CUDA build workaround, and a complete runnable test script.

## Local context and batch capacity measurements

1. **Turn a measurement request into target-host execution, not another estimate.** Select the smallest authorized checkpoint and runtime that preserves the required task API. Compare CPU and GPU using the same sealed inputs and explicit device-appropriate precisions; label a precision change instead of calling it a pure hardware comparison.
2. **Verify the weight storage before downloading or timing.** When NVMe placement is requested, trace the actual model path to its physical device on both test arms. On Windows, use `Get-Partition -DriveLetter <letter>` to obtain `DiskNumber`, then `Get-Disk -Number <number>` to verify `BusType`, and `Get-Volume -DriveLetter <letter>` for free space. Set model/download caches explicitly on that volume; a home-directory or SSD label does not establish NVMe placement.
3. **Freeze realistic inputs before starting the timer.** Capture actual authorized tool results once, retain source hashes and expected-answer rubrics separately, and reuse them offline across devices. Label repeated-source long contexts as synthetic capacity tests, not natural documents or broad task-quality evidence. Keep retrieval latency out of inference-only timings.
4. **Separate load, preparation and decision time.** Record process-cold loading, tokenization/packing, first-call warmup and repeated steady-state requests independently; synchronize CUDA at timed boundaries. Report input-processing throughput for non-generative models, not generated tok/s. Keep sample counts and median/range alongside timings; a handful of trials does not support tail-percentile claims. Call a fresh-process load OS-cache-uncontrolled unless disk-cache state was actually established; do not flush a shared machine's cache merely to obtain a cold number.
5. **Save each completed trial before advancing.** Append and flush raw answers, native usage, actual packed lengths, timing and errors. Run one compute owner at a time, finish the unmodified baseline before tuning, and retain OOM/timeout results with their exact reserve and deadline. Report setup/download as preparation until an actual model request has completed; pending long-context work is not a measured result.

- Record model-loaded allocation, live cache storage, peak PyTorch allocated/reserved memory and sampled whole-device VRAM separately. Context growth includes caches and temporary prefill workspace; weight precision alone does not predict fit, and other resident services must remain visible in the capacity claim.
- Measure a batch-one anchor and matched shared-weight batch sizes before recommending concurrency. Report aggregate and per-sequence decode separately, verify batch rows against the serial anchor, and distinguish equal-length synchronous batching, independently arriving requests and duplicated model processes. A fixed-length forward probe measures compute/memory feasibility, not clean task completion or a production concurrency limit.
- Preserve non-task VRAM headroom with an explicit per-process allocator budget when testing on a desktop. Record the reserve and initialization-time free memory; an OOM under this cap is a bounded test failure, not proof of the GPU's absolute capacity. Reuse the evaluation lock across capacity and quality queues so accidental competing models do not masquerade as context limits.

## vLLM architecture and platform admission

- Inspect existing native-runtime environments and saved target-host receipts before treating a missing packaged server as missing inference support. Check each manifest's exact checkpoint, quantization, compute dtype and hardware: NF4 linear weights with FP16 compute are not an unquantized FP16 fit proof, and old pinned success does not admit newer remote code. Separate saved runtime evidence from a newly executed test and from HTTP-serving readiness.
- Follow model-card recipe links through to their implementation PRs, cookbook source and development images before ruling out optimized inference. A main-branch registry miss proves neither a public support branch nor a runnable vendor image is absent. Query live PR merge status rather than trusting stale card prose; distinguish released support, available experimental implementation, upstream-reported validation and locally verified inference. Pin fetched PR heads and container manifest digests instead of floating branch/tag names.
- Verify the exact pinned checkpoint against the installed native model registry and a real short generation before optimizing serving flags. `--model-impl transformers` is not universal support: hybrid convolution/state-space layers may bypass the attention interface and be rejected before readiness. Never spoof a related architecture or skip non-attention layers to manufacture support; correct recurrent/convolution-state lifecycle and multi-turn cache behavior need a native implementation or validated plugin.
- Separate the failure stage: an obsolete CLI flag is launcher failure, a rejected hybrid layer is architecture failure, and neither establishes a VRAM/context ceiling. Read the installed CLI help, preserve failed-attempt logs, and record runtime versions and the successful/failed readiness boundary.
- Check superseding model PRs before reusing an earlier experimental branch. Closed LFM3 community ports can be superseded by still-open vendor series; inspect actual `merged` status, head SHA and stacked kernel/model dependencies rather than treating `closed` as released. Upstream measurements on the retired implementation do not validate the successor head or a Turing GPU.
- Discover Windows WSL distributions rather than assuming `wsl.exe` means a Linux environment exists. Verify the current engine's compute-capability requirements and per-kernel dtype/quantization constraints separately. Missing WSL is a platform prerequisite; installing a distribution cannot solve missing model support. Do not change OS features, drivers or reboot a desktop merely to pursue an engine already blocked by architecture.
- For maximum-context requests, gate a long-context ladder on actual generation and cached multi-turn correctness, then measure usable context before concurrency. Keep loopback validation servers isolated, preserve resident-service VRAM headroom and reuse the evaluation lock.

## Experimental SGLang hybrid-cache validation

- Validate cache *allocation*, not just attention semantics. A model can apply a sliding attention mask while allocating full-length KV slots for those layers. Inspect the exact config's layer-ID partitions and startup `hybrid_swa`/pool reports before promising window-bounded memory; compare bytes per token against the existing baseline. LFM3 experimental configs can list both full and sliding layers in `full_attention_layer_ids`, with `hybrid_swa=False` at runtime.
- Keep weight dtype, KV dtype and convolution/recurrent-state dtype separate. Probe FP16/BF16 KV first, then an explicitly labeled FP8 arm at matched memory reserve; more allocated token slots are capacity evidence, not correct retention or an overall speed win. Record missing KV scaling-factor warnings and do not infer long-context accuracy from a short successful generation.
- Gate long-context claims on exact-answer cold, repeated-prefix, correction, unrelated-session and resumed-history tests. Record native `cached_tokens`, prompt/completion counts, finish reason and observed latency. A nonzero cache-hit count cannot establish correct recurrent-state restoration; reject length-limited exact-looking answers.
- For nonintrusive trials, use a disposable digest-pinned container or task-local environment, no external network, read-only weights, explicit writable output/compiler caches, resource limits and the shared GPU evaluation lock. Use blocking `flock` when existing queues block on the same mutex; nonblocking polling can repeatedly lose every short handoff and starve the new test. Do not interrupt resident services or install WSL/driver/runtime features merely to obtain a smoke result.
- If Docker lacks NVIDIA runtime integration, do not silently reconfigure its daemon. A bounded manual-device experiment can mount only required `/dev/nvidia*` nodes, actual host driver libraries and `nvidia-smi` read-only, without privileges or a Docker socket mount. Verify real CUDA matmul and engine inference; missing `nvidia-smi` can break runtime admission even when CUDA already works. This is a diagnostic path, not a portable production deployment recipe.
- Handle installed API behavior explicitly: recent Transformers chat templating may return `BatchEncoding` by default. Rendering with `tokenize=False` then encoding without extra special tokens provides an unambiguous input-ID list. SGLang `/flush_cache` can return HTTP 200 with plain text instead of JSON; accept that acknowledgement only for the known endpoint rather than hiding malformed generation responses. Gate readiness on `/ready`, not just `/server_info`: metadata can be served while built-in warmup still occupies scheduler slots, making an immediate cache flush return HTTP 400. Preserve failed harness attempts separately from engine failures.

## Common Pitfalls

1. Optimizing decode kernels for workloads that only need one token.
2. Assuming `yes`/`no` are single tokens without checking the tokenizer.
3. Using grammar enforcement when simple logit scoring would solve classification.
4. Picking too-aggressive quantization and then debugging quality as if it were prompting.
5. Ignoring prompt prefill as the dominant cost for long-context classification.
6. **Weight duplication in CPU inference pools.** When a ggml-based C++ engine has a pool architecture (master model + N workers), VMM/CUDA IPC may be the only weight-sharing mechanism. On CPU-only builds this fails, causing each worker to load an independent copy of the model weights (~2.7 GB × N). Reference: `references/ggml-cpu-pool-weight-sharing.md`.
7. **Thread oversubscription.** Multiple concurrency layers (Python TPE × C++ pool workers × ggml CPU threads) compound destructively. On CPU, prefer one shared ggml backend with one thread pool instead of N independent backends.
8. **ggml CPU backend concurrent graph compute assert.** `ggml_backend_cpu_extra.h:244` asserts on concurrent `ggml_backend_graph_compute` even on separate backend handles. Fix with a pool-level mutex; do not attempt concurrent classify dispatch on CPU. See `references/ggml-cpu-pool-weight-sharing.md`.
9. **PF_NTHREADS=1 segfault in ggml_vec_dot_f16.** A pre-existing ggml bug causes a crash with single-threaded CPU backend. Floor `n_threads` to minimum 2 after env-var override. See `references/ggml-cpu-pool-weight-sharing.md`.
10. **GPU module not loaded even though driver package is installed.** Check `lsmod | grep nvidia` before running any CUDA workload. On Proxmox VMs with Secure Boot, `nvidia-smi` fails with "couldn't communicate with NVIDIA driver" even though the package is installed and DKMS built the module — this is a kernel lockdown / MOK enrollment issue, not a missing driver. See `references/gpu-readiness-debugging.md`.

11. **llama-cpp-python CUDA build fails with CMake CUDA compiler identification error.** CMake cannot identify nvcc when the host GCC is too new for the installed CUDA toolkit (e.g. GCC 13 + CUDA 12.2). Fix: install an older GCC (e.g. gcc-12), set `CMAKE_CUDA_HOST_COMPILER`, and export paths. See `references/multi-model-gpu-test.md` for the exact incantation.

12. **Verify engine support for the exact architecture and task.** Check the current engine's supported models and task APIs before choosing vLLM or another text-oriented server for forecasting, pooling or classification; OpenAI compatibility alone does not establish native utility-model support. When unsupported, evaluate a dedicated Python worker or a maintained general inference server such as Triton. Preserve the model's trained readout and numerical preprocessing rather than forcing it through text generation.

13. **DGX Spark (GB10 Grace Blackwell) has ~273 GB/s memory bandwidth, not 256 GB/s.** It pairs with vLLM for small-model batch inference but the key design constraint is that **training is limited** — no NCCL, limited FP8 compute, and Arm toolchain means most x86 CUDA binaries won't work. Use NVIDIA's official arm64 Docker images (nvcr.io). Load `q1-binary-compression` and consult its DGX Spark deployment reference for the deployment guide covering multi-engine serving, hardware sizing, and telecom anomaly detection pipeline design.

14. **DFlash = block-diffusion speculative decoding, available in vLLM Speculators** since vLLM 0.20.1 as the 4th method (eagle/eagle3/medusa/DFlash). z-lab publishes small BF16 block-diffusion drafters on HF (e.g. `z-lab/Qwen3.6-35B-A3B-DFlash`, 4 layers, ~0.88 GiB, `num_speculative_tokens=15`); vLLM PR #40898 wires up sliding-window support for Qwen hybrid (Gated DeltaNet) models. Measured on sm_120 Blackwell (RTX PRO 6000, Qwen 3.6 35B-A3B FP8): 2.29× at c=1 (207→484 tok/s), 2.49× at c=3 (357→888), 2.26× at c=4 (480→1083); saturates earlier on sm_120 than B200 (c=3 vs c=8). Bring-up fixes (Blackwell+WSL2 audit): launch from neutral cwd (repo root pulls Windows flash-attn stub), write `--speculative-config` JSON to a file (shell mangling), set `--max-num-batched-tokens 32768 --max-num-seqs 64` (defaults go negative), pin flashinfer + flashinfer-cubin to 0.6.7 (0.6.8.post1 regression), `pip install nvidia-cuda-cccl`. Caveats: TP=2 crashes on AWQ (stay TP=1); multimodal + DFlash unverified; 27B *dense* + DFlash acceptance historically poor (community: 12% at n_spec=15, 25–30% at n_spec=8) — the big wins were MoE; verify acceptance before adopting on dense models. For Qwen3.8-27B the native path is MTP (`--speculative-config '{"method":"mtp","num_speculative_tokens":3}'`), which needs the gated-delta-net speculative fix (vLLM nightly 0.27.2 at time of writing; stable 0.27.1 lacks it). NVFP4 checkpoints (e.g. `Inferact/...-NVFP4`) are the low-latency TP1 path on desktop Blackwell; MXFP4 does not load in vLLM (missing linear method) — use NVFP4 on NVIDIA.

## Verification Checklist

- [ ] Output mode selected: free-form vs structured vs fixed label.
- [ ] Candidate labels tokenized and verified when scoring logits.
- [ ] Quantization level justified by hardware/quality constraints.
- [ ] Runtime supports required features (logits, grammar, LoRA, batching, server mode).
- [ ] Benchmark includes realistic prompt lengths and batch sizes.
- [ ] For concurrent CPU inference: pool-level mutex in place, classify_concurrent falls back to serial, PF_NTHREADS floored to >= 2.
- [ ] Relevant reference consulted for quantization, constrained generation, or classification-specific recipes.
