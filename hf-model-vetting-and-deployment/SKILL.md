---
name: hf-model-vetting-and-deployment
description: "Use when vetting HF models for local or cloud inference."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [huggingface, cloud-gpu, vast-ai, model-vetting, safety, deployment, vllm, sglang, tensor-parallelism, gpu-sizing, autonomous-agent]

---

# HF Model Vetting & Deployment

## Overview

Use this umbrella to vet third-party Hugging Face checkpoints before local benchmarking or cloud deployment. Pair it with `llm-inference-workflows` for local execution and the relevant benchmark skill for scoring, especially for:
- Large models (70B+) requiring multi-GPU or tensor parallelism
- Third-party finetunes or community uploads where safety is uncertain
- Autonomous-agent models advertised for security/research use
- Understanding what's actually in a repo before downloading 300GB

The skill is a pipeline: **vet the model → size the hardware → pick a deployment engine → write the startup script.**

## When to Use

- User links a HuggingFace model and asks "what GPUs do I need?"
- User asks about running a model on Vast.ai or similar GPU hosts
- User is unsure if a community model is safe to run
- User encounters a model with "offensive security", "autonomous agent", or "red team" in its description
- User needs to serve a large MoE model (Mixtral, DeepSeek V4, Qwen MoE, etc.)
- User asks whether two checkpoints are the same model, what changed between releases, or whether a mirror/renamed repo holds the original weights (lineage forensics)

Do NOT use this for:
- Local inference mechanics after model admission (use `llm-inference-workflows`; keep this skill for checkpoint vetting)
- API provider comparisons (use `llm-inference-workflows`)
- Training or fine-tuning (use `llm-training-workflows`)

## Pipeline

### Phase 1: Vet the Model

#### 1A. Check the repo surface

```bash
# List all files in the repo
curl -sL "https://huggingface.co/api/models/USER/MODEL" | python3 -c "
import json,sys
d = json.load(sys.stdin)
for s in d.get('siblings', []):
    print(s['rfilename'])
"
```

Key things to look for:
- **Custom Python files** (`modeling_*.py`, `configuration_*.py`, `*.py` in root) — these execute arbitrary code on model load via `trust_remote_code=True`. The safest repos have NO custom Python code, using only standard architectures.
- **Shell scripts, binaries, `.so`, `.exe`, `.pt`, `.pth`, `.onnx` files** — suspicious.
- **`adapter_config.json` + `adapter_model.safetensors`** — this is a **LoRA adapter**, NOT a standalone model. It needs a base model.
- Review tokenizer templates as sandboxed data before rendering: permit declared nonrecursive local text macros only after auditing all calls and private attribute/item accesses. A standard Qwen template can contain a `render_content` macro; do not mistake its presence for external executable code, and do not broadly whitelist arbitrary callables.
- Check saved classifier-head tensor names and output shapes before loading; reject missing or unexpected trainable weights instead of accepting a randomly initialized classifier. Saved head presence establishes completeness, not training provenance.
- Keep native decision readouts and adapted NLI/label-logit arms distinct. Preserve published temperatures and exact serializers; label score-normalized adaptations explicitly rather than calling them calibrated native probabilities.
- Parse expanded Hub tree scanner evidence from `securityFileStatus`, retaining literal aggregate/component statuses, messages and raw-response hashes. A missing legacy `security` field does not establish missing scanner evidence. Preserve incorrect projections and supersede them in a fresh artifact; never rewrite historical receipts. Distinguish `unscanned`, unavailable/nonapplicable and explicit findings without silently requiring every scanner to apply or treating aggregate `safe` as blanket approval. Apply the existing candidate-bound independent admission, full-byte/parser and separate runtime gates after correcting extraction.
- **`model-XXXXX-of-XXXXX.safetensors`** shards — full merged model weights.
- **`merge_info.json`** — confirms a merged model (base + LoRA merged into full weights).

#### 1B. Read the config

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/config.json"
```

Extract:
- `architectures` — the model class (e.g., `DeepseekV4ForCausalLM`)
- `model_type` — the architecture family
- `hidden_size`, `num_hidden_layers`, `num_attention_heads` — model dimensions
- `n_routed_experts`, `num_experts_per_tok`, `moe_intermediate_size` — MoE params
- `quantization_config` — native precision (FP8, FP4, etc.)
- `torch_dtype` — target dtype
- `vocab_size` — tokenizer size
- `max_position_embeddings` — context length

#### 1C. Check adapter_config.json (if LoRA)

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/adapter_config.json"
```

Key fields:
- `base_model_name_or_path` — the base model this LoRA is for
- `peft_type` — should be "LORA"
- `r`, `lora_alpha` — rank and alpha
- `target_modules` — which weight matrices are adapted
- `task_type` — should be "CAUSAL_LM"

#### 1D. Check merge_info.json (if merged)

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/merge_info.json"
```

Key fields:
- `base_model` — cache path of the base model used during merge
- `lora_r`, `lora_alpha`, `scaling` — the LoRA params used
- `output_dtype` — target dtype after merge
- `num_shards` — how many weight shards were produced

#### 1E. Check the weight index for total size and architecture confirmation

```bash
curl -sL "https://huggingface.co/USER/MODEL/raw/main/model.safetensors.index.json" | python3 -c "
import json,sys
d = json.load(sys.stdin)
print(f'Total weight keys: {len(d.get(\"weight_map\", {}))}')
print(f'Total size: {d[\"metadata\"][\"total_size\"]} bytes ({d[\"metadata\"][\"total_size\"]/1e9:.1f} GB)')
# Look at first few weight names to understand structure
wmap = d.get('weight_map', {})
for k in list(wmap.keys())[:10]:
    print(f'  {k}')
"
```

Treat index `metadata.total_size` as a publisher assertion, not measured storage. Sum safetensors payload offsets and actual file sizes independently. If the index disagrees but every shard matches pinned Hub sizes and full LFS SHA256, record the discrepancy explicitly rather than calling the download corrupt or silently replacing publisher metadata. Keep strict runtime/admission gates separate. Run NumPy-backed `safe_open` probes with both `safetensors` and `numpy` installed, even if reading only keys.

#### 1F. Assess model safety

**Weight-level risk** (checking if the binary data itself is malicious):
- Reduce executable-loading risk by downloading only reviewed data assets from an exact commit, validating file sizes/LFS SHA256 and safetensors headers, and loading installed builtin architectures with `trust_remote_code=False`, `local_files_only=True`, and `use_safetensors=True`. Do not call safetensors or missing custom Python proof of malware-free weights: parser/runtime vulnerabilities, unsafe tokenizer templates, custom config mappings, and behavioral backdoors remain possible.
- Custom Python (`modeling_*.py`, root-level `*.py`, `tokenizer_config.json` with custom class references) → HIGH risk. These execute arbitrary code when loaded with `trust_remote_code=True`.
- Suspicious binaries → don't run.

**Behavioral risk** (what the model will do at inference time):
- Read the README/model card carefully. Pay attention to:
  - Training data domains (cybersecurity, CTF, exploitation)
  - Reinforcement learning objectives (reward functions for hacking)
  - Agent capabilities (autonomous tool use, long-horizon planning)
  - Explicit warnings about not deploying unsupervised
- For "autonomous security agent" models: the danger is not the weights being malicious, but what the model will *try to do* when given a prompt in a real environment. It's been RL-trained to chain reconnaissance → exploitation → verification.
- Mitigation: sandbox the instance (no outbound except to pull the model), don't mount private data, don't give it API keys.

#### 1G. Gate locally owned native decision adapters

1. Pin model/revision and audit config, tokenizer, serving metadata and publisher examples as bounded text; never execute publisher examples to establish parity. Implement reviewed semantics in a locally owned adapter without registering runner dispatch yet.
2. Derive the complete expected safetensors key/shape/dtype/offset inventory from each candidate's pinned encoder and trained-head configuration before downloading weights. Build a builtin meta-device schema and compare every saved key and shape; do not compare only tensor counts to a previously admitted sibling, because backbone depth, vocabulary and head variants change a complete inventory. For untied language-model heads, require saved independent input and output matrices; a class's tied-weight declarations do not override `tie_word_embeddings=false`.
3. Keep header preflight, downloaded-byte/parser validation, strict admission and real inference as separate gates. A passing header or mocked load test does not authorize weights, demonstrate trained behavior, or prove real numerical parity.
   - Require an independently captured full weight SHA256 and exact size before preparation; a verifier that compares LFS hashes only when present silently weakens the gate when LFS metadata is omitted. Test missing-hash rejection after resealing receipts.
   - Bind every inference-critical asset, including the complete tokenizer vocabulary, to independently captured byte size and SHA256; pin parsed configuration, serving and tokenizer documents to audited canonical digests or retained hash-verified original bytes. Equality between duplicated documents and recomputable receipt seals cannot establish decoded-byte binding. Test jointly substituted manifests and decoded vocabulary plus missing-tokenizer-LFS rejection. Regenerate and validate duplicated inventory, weight-byte totals and tensor summaries rather than trusting receipt fields.
4. Have the parent rerun focused adapter/security tests and existing backend regressions, compare canonical metadata digests against the independently audited source, and bind review receipts to exact source hashes. Require a fresh independent security verdict before enabling downloads or dispatch; reject stale verdicts if reviewed code changes. Validate the complete literal review schema before any downloader or loader call: require every expected project and installed-library source binding, reject absent/empty/incomplete/mismatched maps, and never hide a misspelled field behind an optional-map fallback. Copy the exact per-candidate reviewed spec, including explicit precision, quantization, context limit and trained label mapping; NLI entailment IDs are checkpoint-specific, not a universal zero. Pass candidate-specific total-input and head budgets explicitly at every preflight, fit, prediction and replay call, because an adapter's defaults can conceal a sibling-specific overflow boundary. When cloning a reviewed batch, replace inherited target paths and literal evidence hashes in staging and dispatch with independently verified new candidate/runtime reviews; unchanged worker logic does not authorize new pins. Regression-test wrong-label, missing-spec-field and missing/mismatched-binding cases with assertions that download/load were never called.
5. Only after approval, download the exact allowlist into a fresh private directory and validate full hashes and inventory. Freeze the complete executable dependency graph, including directly imported initialization/context-manager implementations, not just model and attention modules. Bind exact installed-library raw source hashes separately for every host; use independently verified LF-normalized equality only to explain CRLF packaging differences, never to replace host-specific raw admission checks. Require new review bindings and negative tests for missing initialization dependencies, incomplete host maps and source drift before dispatch. Exercise evaluator/scorer routing before GPU inference. Retain failed attempts and use fresh run namespaces.

Keep winning probability separate from concentration diagnostics and use the former for probability-based guards. Label publisher temperatures as native readout settings, not evidence of calibration on a new task. For serialization, mocked loader negatives, and readout checks, see `references/native-decision-admission.md`.

#### 1H. Establish lineage: compare against predecessor checkpoints (no weight downloads)

When asked "is this the same model as X / what changed between releases / is this mirror legit?", treat it as forensics, not speculation. Workflow (fully worked in `references/dsv4-flash-0731-lineage.md`, reusable tool `scripts/compare_checkpoints.py REPO_A REPO_B`):

1. **Enumerate candidates**: `https://huggingface.co/api/models?author=ORG&sort=lastModified` and `?search=...`; record `createdAt`/`lastModified`/`sha`/`downloads`/tags per repo.
2. **Commit history**: `GET /api/models/{id}/commits/main` — the weight-release commit is usually titled "Release …" and preceded by an `upload-large-folder` commit; later commits are often doc-only (README/SGLang cookbook).
3. **Full JSON deep-diff of `config.json` and `tokenizer_config.json`** across candidates. Do NOT compare a hand-picked field list — new keys (e.g. DeepSeek V4's `dspark_*`, `compress_ratios` length, `expert_dtype`) are invisible to a fixed field table. Diff the whole dict recursively.
4. **Compare weight manifests** (`model.safetensors.index.json`): `weight_map` equality (tensor→shard mapping), `total_size`, tensor-namespace counts, shard count. A byte-identical config + manifest means the *structure* is identical — NOT the bytes.
5. **Verify bytes without downloading** (the step that catches everything else):
   - Hash shard prefixes via HTTP `Range: bytes=0-65535` on `resolve/main/` URLs.
   - For any "DIFF" shard, parse the safetensors header (8-byte little-endian length + JSON) and sample each tensor's data via its `data_offsets`.
   - For big tensors (e.g. `embed.weight`), sample individual rows to determine whether the change is partial (fine-tune delta) or wholesale.
6. **Chat template check**: `tokenizer_config.json` may have `chat_template: null` while the real encoding lives in Python (`encoding/` folder) — diff those scripts too.

Key pitfalls: identical manifest + identical per-shard sizes still hid a 4-tensor weight delta in the DSV4 case; shard filenames encode the total (`-of-00048` vs `-of-00046`) so cross-repo file comparison needs normalization; a 64 KB prefix hash may cover only the header for high-tensor shards — check header length first; a shard can hold a single tensor (shard 1 was just `embed.weight`). The model card is primary evidence but always confirm claims at byte level.

### Phase 2: Size the Hardware

#### 2A. Compute VRAM needs

The basic formula: **model weights + KV cache + overhead = total VRAM**.

**Model weights:**
- `total_size` from `model.safetensors.index.json` gives the exact byte count
- If unavailable, estimate: `total_params × bytes_per_param`
  - FP32: 4 bytes/param
  - FP16/BF16: 2 bytes/param
  - FP8: 1 byte/param
  - FP4: 0.5 bytes/param
  - Q4_K_M (GGUF): ~0.5 bytes/param

**For MoE models:**
- Size resident weights using all experts, not active parameters. Routing selects only `num_experts_per_tok` experts for computation per token; ordinary GPU-resident inference still keeps all expert weights across the device group. CPU expert offload is a separate memory/performance tradeoff.
- Check the engine's actual tensor/expert/pipeline parallel support and divisibility constraints for the exact checkpoint; memory capacity alone does not establish a runnable GPU count.

**KV cache per token:**
- For standard GQA/MHA: `2 × num_hidden_layers × num_key_value_heads × head_dim × bytes_per_value`, multiplied by resident tokens and concurrent sequences. Use KV heads, not query heads.
- For hybrid sliding/full attention, sum each layer's retained token count. Sliding-window memory savings depend on the runtime's cache implementation. MLA and other compressed/stateful architectures require their own cache formulas.
- Budget KV cache, kernel workspaces, CUDA graphs, communication buffers and any speculative drafter separately. Do not assume a fixed 2 GB per GPU is sufficient. Read exact checkpoint index bytes, report GB versus GiB explicitly, and label capacity estimates as untested until an actual load and generation succeed.

#### 2B. Map to specific GPU configurations

| Model Size | Minimum | Recommended | Comfy |
|---|---|---|---|
| 7-8B (FP16) | 1x RTX 3090/4090 (24GB) | 1x A10 (24GB) | 1x A100-40GB |
| 13-14B (FP16) | 1x A100-40GB | 1x A100-80GB | 1x H100 |
| 30-34B (FP16) | 2x A100-40GB | 2x A100-80GB | 2x H100 |
| 70-72B (FP16) | 2x A100-80GB | 4x A100-80GB | 4x H100 |
| 120-180B (FP16/Q) | 4x A100-80GB | 4x A100-80GB | 8x A100-80GB |
| 280-300B (FP8 MoE) | 2x H100 (80GB) [tight] | 4x A100-80GB | 4x H100 |
| 600-700B (FP8/Q) | 4x H100 (80GB) | 8x A100-80GB | 8x H100 |
| 1T+ (FP8/Q) | 8x H100 | 8x H200 | 16x H100 |

**For DeepSeek V4-Flash class (284B total / 13B active, FP4+FP8 MoE):**
- Release weights are FP4 experts + FP8 elsewhere (NOT all-FP8): `DeepSeek-V4-Flash` = 159.6 GB (46 shards); `DeepSeek-V4-Flash-0731` / `-DSpark` (integrated MTP speculator) = 166.9 GB (48 shards); pure-FP8 `-Base` = 294.7 GB (46 shards). Always take `total_size` from the actual repo's index rather than estimating.
- vLLM with TP=4 on 4x A100-80GB: fits with room for KV cache
- vLLM with TP=2 on 2x H100-80GB: tight but works
- vLLM with TP=8 on 8x A6000 (48GB): works with expert parallelism
- **Cheapest on Vast.ai**: 4x A100-80GB (~$3-5/hr) or 4x A6000 (~$2-3/hr)

#### 2C. Vast.ai template selection

When picking a specific Vast.ai instance:
- **Template type**: PyTorch (has CUDA, Python, common ML libs) or vLLM dedicated template
- **Storage**: Need 1.5-2x the model size free. 298 GB model → need ~600 GB disk
- **Bandwidth**: Fast download matters for large models. Check "Download / Upload" in the listing
- **Interruptible**: Cheaper, can be terminated any time, but saves state
- **Verified**: Runs official Docker images, more reliable

### Phase 3: Deploy

#### 3A. Choose an inference engine

| Engine | Best for | Notes |
|---|---|---|
| **vLLM** | Production serving, high throughput, OpenAI-compatible API | Best FP8/PagedAttention/MLA support. Use for DeepSeek V4. |
| **SGLang** | Research, flexibility, DeepSeek V4 | Also supports DeepSeek V4 well. Slightly more flexible scheduling. |
| **Transformers** | Single-GPU, prototyping | Too slow for multi-GPU serving of large models. |

For **DeepSeek V4-Flash/Fable**: Both vLLM and SGLang support it natively. vLLM is slightly more battle-tested for production.

#### 3B. Write the startup script

```bash
# Install vLLM
pip install vllm

# Download model (takes a while for 300GB+)
huggingface-cli download USER/MODEL --local-dir /workspace/model

# Serve with tensor parallelism
vllm serve /workspace/model \
  --tensor-parallel-size 4 \
  --dtype auto \
  --port 8000 \
  --host 0.0.0.0 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90
```

Key flags:
- `--tensor-parallel-size N` — match to GPU count
- `--dtype auto` — automatically uses model's native dtype (FP8 for V4)
- `--gpu-memory-utilization 0.90` — leave 10% headroom for KV cache
- `--max-model-len` — reduce from native 1M if you don't need it (saves KV cache memory)
- `--trust-remote-code` — ONLY if you've vetted there's no malicious custom code
- For MoE models, vLLM also supports expert parallelism (`--pipeline-parallel-size`, `--expert-parallel-size`)

**Pinning the commit hash:**
```bash
huggingface-cli download USER/MODEL --local-dir /workspace/model --revision COMMIT_HASH
```

#### 3C. Verify the deployment

```bash
# Health check
curl http://localhost:8000/v1/models

# Test completion
curl -X POST http://localhost:8000/v1/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "/workspace/model", "prompt": "Hello", "max_tokens": 50}'

# Monitor GPU usage
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv -l 5
```

### Phase 4: Security for Agent/Offensive Models

When deploying models advertised for autonomous security research:

1. **Network isolation**: No outbound internet except during model download. Vast instances can be launched with restrictive firewall rules.
2. **No private data**: Don't mount volumes with personal/production data.
3. **No real credentials**: Don't give the model API keys or tokens to anything real.
4. **Sandboxed prompt source**: Only serve prompts from controlled test scripts, not from untrusted users.
5. **Logging**: Log all prompts and completions for audit.
6. **Instance lifecycle**: Use disposable instances — tear down after testing.

## Common Pitfalls

1. **Assuming a LoRA adapter can be run standalone.** If the repo has `adapter_config.json` but no `model-X-of-Y.safetensors` (or very small ones), it's a LoRA that needs the base model. Check `base_model_name_or_path`.
2. **Confusing "merged LoRA" with "not a LoRA."** `merge_info.json` + 47 full-weight shards = the LoRA was merged into the base. It runs as a standalone model, but the weights include the full base.
3. **Not pinning revisions for 300GB+ models.** If `main` is a moving tag and the repo updates, re-downloading 300GB is painful. Always pin a commit hash or tag.
4. **Underestimating download time.** 300GB at typical Vast bandwidth (100-400 MB/s for NVMe instances, 10-50 MB/s for HDD) takes 15-60 minutes. Budget accordingly.
5. **Forgetting KV cache overhead on large-context models.** DeepSeek V4 has 1M context. Even with MLA compression, serving at full context uses significant memory. Reduce `--max-model-len` if you don't need it.
6. **Conflating reduced executable-loading risk with model safety.** Use reviewed data-only assets and installed builtin loaders to avoid executing repository Python, but retain parser/runtime, tokenizer-template and behavioral-backdoor checks; safetensors and offline loading are not malware-free or behavioral-safety guarantees.
7. **Not checking `nvidia-smi` for multi-GPU interconnect.** On Vast, check that multi-GPU instances have NVLink/NVSwitch; without it, tensor parallelism across GPUs is bottlenecked by PCIe bandwidth.
8. **Vast.ai "verified" vs "unverified" instances.** Unverified instances may have modified Docker images. Prefer official templates or verified publishers for sensitive workloads.

## Verification Checklist

- [ ] Repo files listed and checked for custom Python, binaries, suspicious content
- [ ] `config.json` read — model type, sizes, precision confirmed
- [ ] LoRA vs merged determined from `adapter_config.json` / `merge_info.json` / shard count
- [ ] Total weight size from `model.safetensors.index.json`
- [ ] (If lineage/identity question) `scripts/compare_checkpoints.py` run: config deep-diff, manifest comparison, byte sampling — manifest equality alone is NOT byte proof
- [ ] VRAM calculation done against available GPU configs
- [ ] Vast.ai (or similar) instance type selected with enough GPU memory + disk + bandwidth
- [ ] Inference engine chosen (vLLM or SGLang)
- [ ] Tensor parallel size set to GPU count
- [ ] For agent/offensive models: sandboxing plan in place
- [ ] Commit hash pinned for download
- [ ] Health check and test completion command specified

## References

> **Note:** The dated model-specific case studies below (`dory-long-context.md`, `beam-nvfp4-rtx-recipes.md`, `session-dsv4-fable-vetting.md`, and `dsv4-flash-0731-lineage.md`) are illustrative worked examples captured on their respective dates. Always re-verify live Hugging Face metadata, pricing, commit hashes, and inference-engine support before deploying.

For Dory BF16 at 256K, load `references/dory-long-context.md`: native PR/release checks, CUDA driver/nightly compatibility, recurrent hybrid KV sizing and bounded benchmark defaults.

For Beam NVFP4 on four RTX PRO 6000 Blackwell cards, load `references/beam-nvfp4-rtx-recipes.md`: exact-hardware benchmark evidence exists, but distinguish it from the official datacenter-Blackwell launch recipe and from a fully pinned reproducible RTX deployment.

See `references/session-dsv4-fable-vetting.md` for the real session that generated this skill — a full walkthrough of vetting `Chunjiang-Intelligence/DeepSeek-v4-Fable`, a 298 GB merged LoRA on DeepSeek-V4-Flash, including autonomous agent risk assessment and Vast.ai deployment sizing.

See `references/dsv4-flash-0731-lineage.md` for the checkpoint-lineage forensics case (DeepSeek-V4-Flash-0731 vs Flash/DSpark/Base) and `scripts/compare_checkpoints.py` for the reusable no-download comparator (config deep-diff + manifest comparison + Range-request byte sampling + per-tensor/row drills).
