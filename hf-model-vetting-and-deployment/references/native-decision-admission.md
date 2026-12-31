# Native decision adapters: staged admission and parity

Use when a checkpoint publishes custom decision serialization/readout code but the benchmark must execute only locally owned code and installed builtin architectures.

## 1. Audit the readout contract without execution

- Pin the repository commit and bind config, tokenizer configuration, serving metadata and example-source digests. Read example code as bounded text or AST, never import it.
- Extract exact system/state/question templates, answer cue, criteria order, output token rows, bias, temperature lookup and rounding behavior.
- Preserve segmented tokenization when the native contract encodes prefix and suffix separately; encoding their concatenation can change boundary tokens.
- Preserve the original named question and generic temperature selection; do not borrow a task-category temperature or fit one against benchmark labels.
- Distinguish selected-option probability from concentration diagnostics. Record both if available; use the selected-option probability for the existing probability guard.

## 2. Preflight completeness before weights

Derive the full expected tensor namespace from the pinned builtin architecture. Check key coverage, exact shapes, dtype and nonoverlapping contiguous offsets against file size. Bound metadata/header parsing independently from tokenizer and embedded audit receipt sizes.

For an untied causal model, require both saved input embeddings and output head matrices. Do not replace the output head with input embeddings or infer tying from a class attribute. Header validation proves advertised structural completeness, not the downloaded bytes, training provenance or behavioral safety.

Keep an extension narrow: pin its approved model/revision and metadata, retain the inherited gate and approval binding, and do not relax an unrelated rejection such as custom `auto_map` merely because a builtin class exists.

## 3. Implement a dormant owned adapter

Use explicit builtin classes and local-only safetensors loading. Reject missing/unexpected/mismatched keys, uninitialized heads, precision drift, automatic placement/quantization and unintended offload. For untied models, check output/input module identity and storage independence after loading.

Reject state or full-input overflow instead of truncating. Freeze explicit dtype and limits in the arm specification. Start with an uncached forward path when cached numerical equivalence has not been established; do not claim that equivalence from mocked tests. Record whether logits were promoted to float32 before bias/temperature/softmax.

Keep the adapter unregistered until preparation, admission and runtime fingerprint routing all support it. A loader function is defense in depth, not a substitute for admission.

## 4. Verify offline, then obtain a separate security verdict

Cover these with CPU-only mocks and fixtures:
- Literal serializer and segmented tokenization parity, preserved criteria order and token-row identity.
- Temperature/bias, ties, winning probability versus concentration, finite normalized distributions and overflow rejection.
- Exact model/revision/spec matching; metadata digest drift and custom mappings.
- Missing saved head, missing/unexpected load keys, shared storage, wrong shapes/dtype and implicit offload.

Have the parent rerun the focused suites and existing backend regressions in the pinned environment, for example:

```bash
UV_OFFLINE=1 PYTHONPATH=src uv run --no-project .venv/bin/python -m pytest -q -p no:cacheprovider tests/<adapter-tests>.py tests/<security-tests>.py tests/<existing-backend-tests>.py
```

Compare adapter canonical metadata hashes to the audited source independently of its own fixtures. Hash the complete review scope and preserve historical executable hashes. Freeze disjoint delegate file ownership and review only finished artifacts; require findings with severity, file/line, reproduction and minimum fix. Re-review changed code rather than treating an earlier verdict as approval of new bytes.

## 5. Activate only after the remaining gates

After independent approval, download only the reviewed asset allowlist into a fresh directory without symlink ancestors. Verify full file hashes and live inventory, then use the maintained safetensors parser to verify complete key/shape coverage without constructing a model. Bind preparation to the sealed review and exact arm plan; local review digests establish consistency, not publisher authenticity.

Freeze all executable helpers, package versions and runner routing in a new protocol/run namespace. Before copying new payloads, refresh retained storage on both hosts, deduplicate hard links by filesystem identity, charge unknown caches pessimistically, and reserve local archives, remote archive copies, extracted destinations and bounded evidence growth; checking only snapshot sizes misses the retained transport copies. Avoid cleanup when verified headroom is sufficient, and never remove results, evidence, resident models or unknown ownership to make the budget fit. Include load-path initialization helpers such as `transformers.initialization.no_init_weights` when directly imported; these change construction behavior even though they are outside the model implementation. Construct real nonpersistent rotary buffers, strict-load every saved parameter and persistent buffer, and verify device/dtype inventories before a forward pass; meta schema validation alone does not establish usable runtime buffers.

For Windows/Linux execution, capture each host's raw installed-source map and separately compare CRLF-to-LF-normalized bytes. Bind both maps and the independent parity evidence into the reviewed freeze. Enforce the selected host's raw map before loading, reject incomplete or stale maps, and compare imported Windows manifests against the Windows graph during parent replay rather than the parent's Linux graph. Keep immutable transfer archives, exact per-file size/SHA256 readback and create-only destination namespaces.

Exercise the complete evaluator and scorer with a mocked new backend before real inference; an adapter can pass its unit suite while a closed backend allowlist still rejects it. Run an actual complete-load gate and a forward pass on the longest frozen input under the host's fresh headroom cap before screening; label this fit probe separately from predictions. Use an owned controller with PID creation time and ancestry receipts, an arm-wide timeout and the user's absolute cutoff. Match the exact Windows script argument and creation-bound venv launcher chain; recognize versioned benchmark worker filenames when excluding unrelated workers. Reap every owned child, verify remote result hashes, check complete ordered case coverage, replay guards and recompute summaries before calling a bounded batch complete.

Report separate statuses for header preflight, offline adapter tests, independent review, prepared bytes and real inference. Do not present a downloaded or mocked checkpoint as a completed benchmark, or an exposed synthetic screening result as held-out calibration. When reporting guarded unsafe counts, include review count/rate and automatic coverage on the same panel, because near-total abstention can hide poor decision quality. For cutoff-bound sweeps, finish and replay small batches before starting another adapter, and preserve an executable handoff before exhausting the turn budget; a verified batch before the cutoff is not completion of the whole sweep.

## Native encoder choice heads

For Laya-style checkpoints, audit the nested encoder config, tokenizer, agent config and full saved encoder/head inventory rather than treating a masked-language-model architecture label as the decision loader. Derive the candidate's complete builtin schema, including transformer head layers, type embedding, slot scorer, act head and persistent temperature buffer. Compare tensor keys and shapes, not an inherited sibling's count: ModernBERT-large and mmBERT-base have different complete inventories.

Render ordered choice instructions and each `[MASK]`-prefixed option separately, append the supplied state string without parsing JSON-looking text, and preserve the native mask-token neutralization. Reject inputs that would trigger option, instruction-head or total-sequence caps; test all frozen jobs with the candidate's own context and head budgets. Preserve its `choice:6-10` temperature override when present, otherwise the native choice scalar, and disclose the pinned source's clamp behavior. Do not borrow a temperature fitted for a different option-count bucket or apply unrelated class-prior corrections.

Replace publisher ONNX-export attention wrappers with stock installed Torch operations only after reviewing the pinned equations and testing synthetic projection/SDPA/output parity. Freeze the installed attention and initialization sources alongside the owned adapter; synthetic equivalence does not prove checkpoint-level numerical equality. Fully load and evaluate the trained act head, but do not let its escalation decision silently replace the benchmark's unchanged guard. Report unrounded native categorical probabilities and separate diagnostic act outputs. Disclose saved F16/BF16-to-FP32 conversion, disabled autocast and any difference from the publisher's serving precision.

Fetch tokenizer data under a separately reviewed metadata-size bound derived from the pinned tree, because multilingual vocabularies can exceed small English-tokenizer caps. On collection retry, reuse only existing files whose full size/hash still match pinned evidence, append candidate outcomes durably, and preserve the original failed attempt; never weaken weight admission to recover a metadata-only collection.
