---
name: dataset-ingestion-and-conversion
description: "Curate, convert, tokenize, or release ML datasets."
license: MIT
metadata:
  author: FloorIsGround
  version: "2.0.0"
  hermes:
    category: mlops
    tags: [mlops, datasets, curation, synthetic-data, tokenization, decontamination, preflight, huggingface]
    related_skills: [llm-pretraining, llm-training-workflows, distributed-training, training-experiment-methodology, ai-benchmark-design]
---

# Dataset Ingestion, Curation & Tokenized Preflight

Own the complete data path from raw intake through SLM corpus curation, verifier-backed synthetic data, tokenization, packed-batch preflight, and reviewed release. The training recipe (`llm-pretraining` or `llm-training-workflows`) chooses what exposure and objective should achieve; this skill owns verified source identity, leakage-free splits, exact token/label semantics, and deterministic data replay.

## When to Use

- Auditing provenance, licenses, schemas, label mappings, or exact byte identity of external or private datasets.
- Building an SLM pretraining/mid-training corpus (1B-50B tokens) with 8-stage curation, decontamination, and mixture budgeting.
- Generating and verifier-filtering synthetic textbook, math, code, or tool-use datasets without model collapse or eval leakage.
- Choosing or benchmarking a tokenizer for a from-scratch SLM (vocabulary size vs. embedding share vs. bytes/token).
- Running the mandatory **decoded chat-template, stop-token, label-shift, and packed-document isolation preflight** before any training step.
- Refreshing private workbooks or staging a reviewed private/public Hugging Face Hub dataset release.

## Procedure

### 1. Triage, verify identity, and lock provenance
- Resolve exact upstream release, immutable commit/revision, license (including upstream share-alike terms), and SHA-256 of raw bytes before ingesting. Never infer identity from filenames or ID columns; verify content and explicit label bijections (`references/conversion-contracts.md`, `references/dataset-identity-verification.md`).
- Keep label semantics explicit in code via independent decode/encode tables — never pass raw source integer IDs through silently. Refuse unknown/out-of-range labels rather than dropping them quietly.
- For trajectories, distinguish an observed action from an optimal-action target; only an independent verifier, reward oracle, or human review justifies optimal-action labels.

### 2. Assign dataset-independent group splits before tuning
- Key splits on the **underlying example, episode, document, problem family, repo, or entity** alone — never `(dataset, id)`. Keep parent and derived/synthetic rows on the same side of the split.
- Use a deterministic hash of the group key (order-independent) plus exact-text deduplication as a secondary guard. Reserve at least one entire task/problem/tool family for held-out transfer evaluation before cleaning or tuning.
- When growing a training set, freeze evaluation populations against the largest superset first so leak filtering does not mutate the evaluation set across rungs.

### 3. Curate SLM pretraining & synthetic corpora (cheap-to-expensive)
Consult `references/slm-data-engine.md`:
1. Extraction (`trafilatura`/`resiliparse` via DataTrove) -> 2. Language ID (`fastText`) -> 3. Exact doc dedup (SHA-256) -> 4. Fuzzy MinHash LSH dedup -> 5. Heuristic filters -> 6. Model quality scoring (FineWeb-Edu / DCLM) -> 7. Local PII & secrets redaction -> 8. **Benchmark decontamination** (exact long n-gram + shingle + AST/family scan against frozen eval suites; rerun on the final joined mix including synthetic data).
- Track mixtures by **emitted tokens** in the target tokenizer (not record counts), maintain per-source token deficits with deterministic tie-breaking, and log unique tokens vs. effective repeats.
- For synthetic data, keep a stable real-data reservoir, verify math/code/tool outputs in isolated sandboxes, cap examples per problem family/template, and ablate 0% vs. 5% verified synthetic at matched emitted tokens.
- For from-scratch SLMs, weigh vocabulary size against embedding parameter share and bytes/token (e.g., 32K vs. SmolLM 49,152 vs. 65K), comparing models by bits-per-byte on held-out text at matched compute.

### 4. Run the executable tokenized-batch & packing preflight
Before **any** training step, run the actual tokenizer, chat template, packer, and collator through `scripts/preflight_data.py` (`references/tokenized-data-preflight.md`):
- **Chat & label audit (`audit_chat`):** Decode full `input_ids` alongside `labels != -100` visually; assert zero loss on system/user/tool-observation/padding spans, single label shift (`-100` ignore index), and explicit supervision on every emitted assistant EOS/end-of-turn stop token (including when `pad_token_id == eos_token_id`).
- **Cross-document packing isolation (`audit_packing`):** Perturb segment 0 of a packed sequence and assert segment 1 logits, loss, and reset `position_ids` match a standalone control within tolerance.
- **Deterministic iterator replay:** Record shard revision, sampler epoch/permutation, cursor, and shuffle/pack buffer state; verify resumed batches match uninterrupted batches across a process restart.

### 5. Reviewed staging and Hub release
- Keep private source material, raw transcripts, and sensitive logs local unless remote staging is explicitly authorized (`references/private-workbook-refresh.md`).
- For Hub releases, upload only a hash-verified file allowlist (`private=True` for review staging), read back visibility and commit SHA, re-download and SHA-256 check every file, and verify anonymous access is denied on private repos (`references/hub-release-verification.md`).

## Pitfalls

- **Healthy loss with broken stopping:** Masking the assistant's end-of-turn/EOS token (especially when `pad_token_id == eos_token_id`) lets SFT loss drop smoothly while the trained model never stops generating.
- **Silent cross-document packing leakage:** Concatenating documents without block-diagonal masks (`cu_seqlens`/4D masks), per-segment `position_ids` resets, and boundary-token label masking corrupts both attention and conv/SSM state.
- **Record-count mixtures:** Mixing by row count instead of emitted tokens lets verbose synthetic or long-document sources silently dominate training.
- **Unclean decontamination on synthetic data:** Teacher-generated paraphrases of benchmark items bypass exact string matching unless checked by shingle/family overlap and quarantined with their parents.
- **Passing source integer labels through:** Different dataset releases reuse integers for different classes; decode to explicit semantic names first.

## Verification Checklist

- [ ] Source revision, license (including upstream), raw SHA-256, and schema verified.
- [ ] Dataset-independent group split and decontamination audit run on the final joined mix.
- [ ] Emitted token counts, unique groups, and effective repeats logged per source.
- [ ] `scripts/preflight_data.py` (`audit_chat` + `audit_packing`) passed on production collator with decoded spans inspected.
- [ ] Resumed dataloader batches verified identical to uninterrupted batches.

## References & Scripts

- [slm data engine](references/slm-data-engine.md) — 8-stage curation pipeline, high-signal SLM corpora, 1B-50B token mixtures, verifier-backed synthetic data, and tokenizer tradeoffs.
- [tokenized data preflight](references/tokenized-data-preflight.md) — Chat-template, stop-token, shift, packing, and iterator-resume contracts.
- [preflight_data](scripts/preflight_data.py) — Executable PyTorch preflight module (`audit_chat` and `audit_packing`) with built-in self-test.
- [conversion contracts](references/conversion-contracts.md) — Canonical byte identity, explicit label tables, round-trip golden fixtures, licensing, and release rules.
- [dataset identity verification](references/dataset-identity-verification.md), [hub release verification](references/hub-release-verification.md), [private workbook refresh](references/private-workbook-refresh.md), and [sensor stream adapters](references/sensor-stream-adapters.md) — Specialized verification, Hub staging, workbook refresh, and sensor adapter recipes.
