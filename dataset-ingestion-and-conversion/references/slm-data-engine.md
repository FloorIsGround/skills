# SLM Data Engine: Curation, Mixtures, Synthetic Data & Tokenizers

Reference for `dataset-ingestion-and-conversion` (evidence cutoff: Nov 25, 2026). Focused on 1B-50B token SLM pretraining/mid-training and high-signal post-training data engines feasible on a workstation or Google Colab.

## 1. Eight-Stage Curation Pipeline (Cheap-to-Expensive)

Start from released, reviewed shards when possible; apply the full pipeline to raw sources and rerun deduplication + decontamination on the final joined mixture (including synthetic derivatives).

| Stage | Recommended Stack & Acceptance Check |
| --- | --- |
| 1. Extraction | DataTrove WARC reader + `trafilatura` or `resiliparse`. Compare both on a domain-stratified slice; preserve code indentation, math markup, and article boundaries. |
| 2. Language ID | `fastText` (`lid.176.bin`) on prose with an explicit low-confidence/mixed bucket; route code/formulas separately. |
| 3. Exact doc dedup | SHA-256 on conservative normalized text; keep higher-fidelity representative deterministically while preserving group aliases. |
| 4. Fuzzy near-dedup | DataTrove MinHash LSH (e.g., 5-word normalized shingles, 112 hashes / 14 bands x 8). Audit bridge/cluster false positives, handle short docs separately, and use code-aware normalization for code. |
| 5. Heuristics | Length, repeated-line/ngram, boilerplate, charset, and link-density filters calibrated per source/content type; inspect both kept and dropped slices. |
| 6. Quality scoring | `FineWeb-Edu` classifier (GPU) or `DCLM` fastText quality scorer (CPU-fast). Retain multiple quality bins for stylistic diversity; calibrate thresholds against held-out validation. |
| 7. PII & secrets | Local Presidio-style recognizers + deterministic email/phone/secret scanners; replace low-context identifiers with typed placeholders, quarantine high-risk docs, and check false positives on code/math. |
| 8. Benchmark decontamination | Freeze eval prompts/solutions/tests first. Run exact long n-gram + shingle + AST/problem-family scans on both pre-redaction (restricted lane) and final text, including synthetic outputs. Quarantine the entire linked family on confirmed overlap. |

## 2. High-Signal Open SLM Corpora

| Corpus | Primary Role & Caveat |
| --- | --- |
| **FineWeb-Edu** | Strong educational web baseline (`sample-10BT` for compact pilots); recount emitted tokens with your tokenizer. |
| **DCLM-Baseline** | Alternate classifier-filtered web baseline for breadth; check cross-corpus overlap with FineWeb. |
| **Nemotron-CC** | Natural quality tiers + tracked synthetic rephrasing; test HQ transfers explicitly at 1-50B scale. |
| **SmolLM-Corpus** | FineWeb-Edu + Python-Edu + Cosmopedia v2; do not treat as independent of its constituent parents. |
| **FineMath / MegaMath / Nemotron-CC-Math** | Worked math (`finemath-4plus` for dense concise reasoning); group by problem family and preserve math formatting. |
| **Stack-Edu** | Educational code with repo/language caps; enforce repo-level holdouts and retain license notices. |
| **Common Pile** | Provenance- and license-first open supplement/replacement. |

## 3. Proposed 1B-50B Token SLM Mixtures

Percentages are **emitted tokens** in one shared tokenizer. Always keep a `0% synthetic` control (moving synthetic share into general web) and a `no-mix-change` LR-decay control to isolate data effects from cooldown effects.

| Total Budget | Base Mixture (Web / Math / Code / Verified Synthetic) | Suggested Final Annealing Phase |
| --- | --- | --- |
| **1B tokens** | `75 / 10 / 10 / 5` (FineWeb-Edu + 1 math + 1 code) | Last 10% at `60 / 17 / 18 / 5` |
| **10B tokens** | `72 / 10 / 13 / 5` (add DCLM/Nemotron web after overlap check) | Last 10% at `55 / 20 / 20 / 5` |
| **50B tokens** | `70 / 12 / 13 / 5` (broader quality tiers with sufficient unique tokens) | Last 5-10% at `55 / 20 / 20 / 5` |

**Colab & storage arithmetic:** `uint16` token shards (valid only if `vocab_size <= 65535`) take ~2 GB / 20 GB / 100 GB for 1B / 10B / 50B tokens (`uint32` doubles this). On Colab, stream pinned Parquet/token shards with deterministic file ordering and document-hash selection, cache compact blocks on `/content`, and track exact shard cursor.

**Mandatory provenance columns:** `source_revision, shard_sha256, doc_id, group_id, origin(human|synthetic), upstream_ids, language, classifier_version, quality_bin, redaction_policy, decontam_policy, split, tokenizer_sha, emitted_tokens`.

## 4. Verifier-Backed Synthetic Data

1. Target an unmet capability bucket (textbooks from reviewed passages, licensed math rationales, standalone code tasks, schema-grounded tool traces). Hold out entire problem/tool families before generation. Pin teacher revision, prompt template, decoding params, and seed hashes.
2. Vary topic, difficulty, length, style, and format; sample multiple candidates per seed; audit random accepted **and** rejected slices manually for factuality and generic filler.
3. **Executable verification & shortcut immunity:** Math -> normalized exact/symbolic equivalence + step audits (watch right-answer/wrong-reasoning); Code -> hidden unit tests + adversarial edge cases + resource caps; Tool traces -> schema validation + deterministic mock sandbox execution where observations come from actual execution. Domain-separate visible fixture IDs and candidate/revision ordering from oracle labels and hidden status draws — counterfactually vary status and permute candidate positions across seeds, rejecting invariant ID, position, or order shortcuts.
4. Deduplicate across seeds, generations, and real corpora (exact + MinHash + embedding near-duplicates); cap samples per problem family/template/teacher.
5. Keep a fixed natural-data reservoir to prevent recursive collapse; ablate 0% vs. 5% (then 10%) emitted synthetic tokens and monitor general held-out real-text loss alongside target gains.

## 5. Tokenizer Sizing for From-Scratch SLMs

At hidden size `d=768` with tied input/output embeddings, the embedding matrix has `V * 768` parameters (untied doubles it):

| Vocab `V` | Tied Params (`d=768`) | Share of 350M Model | Practical Fit |
| --- | ---: | ---: | --- |
| `32,768` | 25.2M | 7.2% | English-first tiny baseline (fits `uint16` shards) |
| `49,152` | 37.7M | 10.8% | Strong mixed-domain baseline (SmolLM2/3 compatible; fits `uint16`) |
| `65,536` | 50.3M | 14.4% | Code/math/multilingual compression candidate (max `uint16`) |
| `131,072` | 100.7M | 28.8% | Only if measured compression or teacher-KD tokenizer alignment justifies projection/VRAM cost |

Reuse a vetted byte-level BPE tokenizer (e.g., SmolLM 49k or Qwen when doing same-tokenizer logit distillation) unless custom domain fertility gains justify training your own. Always compare tokenizers via **bits per byte (BPB)** on fixed held-out bytes at matched compute, and test reserved special tokens embedded in user text.

## Sources

- [FineWeb (2406.17557v2)](https://arxiv.org/abs/2406.17557v2) · [DCLM (2406.11794v4)](https://arxiv.org/abs/2406.11794v4) · [DataTrove](https://github.com/huggingface/datatrove)
- [Nemotron-CC (2412.02595v2)](https://arxiv.org/abs/2412.02595v2) · [SmolLM2 (2502.02737)](https://arxiv.org/abs/2502.02737) · [Olmo 3 (2512.13961v2)](https://arxiv.org/abs/2512.13961v2) · [Common Pile (2506.05209)](https://arxiv.org/abs/2506.05209)
- [Apple Mixture Scaling Laws (2026)](https://machinelearning.apple.com/research/scaling-laws-mixture-pretraining) · [Cosmopedia](https://huggingface.co/blog/cosmopedia) · [Model Collapse & Real-Data Accumulation (2404.01413)](https://arxiv.org/abs/2404.01413)
- [lm-evaluation-harness Decontamination](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/decontamination.md)
