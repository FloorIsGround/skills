---
name: model-release-recipe-analysis
description: Use when analyzing an AI model release's training recipe.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [research, model-releases, post-training, llm, arxiv, huggingface]
---

# Model-Release Recipe Analysis

Reconstruct the most plausible training/post-training recipe behind a model release
(especially a **same-architecture capability jump** between point releases) from primary
sources only. Produce labeled evidence (documented / probable / speculative / excluded)
and a small-budget reproducibility assessment. No hype, no folklore.

## Primary-source discovery ladder (no search required)

1. **HF org page** — `https://huggingface.co/<org>` lists models, collections, and a
   "Papers" section. Identifies exact release IDs, the base/preview/official variant
   family, and which papers attach to which release.
2. **Official changelog / API updates page** — e.g. `https://api-docs.deepseek.com/updates`.
   Most authoritative source for *what changed between point releases*. Read exact wording:
   e.g. "keeps the same model architecture and size ... and was only re-post-trained"
   settles whether continued pretraining was involved at all.
3. **arXiv tech report**: abs page → full text via `https://arxiv.org/html/<id>v1`.
   `web_extract` returns a head+tail window but **saves the complete page to
   `~/.hermes/cache/web/<host>-<hash>.md`** — grep that cache file for section headings
   (`Post-Training`, `Pre-Training`, `Inference`) with `search_files`, then `read_file` the
   matched line ranges. Do not re-extract the URL to page through. (Caveat: arXiv HTML
   truncates very long papers; fall back to PDF or e-print tarball for missing sections.)
4. **PDFs inside GitHub repos**: `https://raw.githubusercontent.com/<org>/<repo>/main/<file>.pdf`
   — `web_extract` handles PDFs directly (e.g. DeepSeek's `DeepSeek_V3_2.pdf`).
5. **Model cards of ALL adjacent variants** (preview vs official vs modified): the *delta
   between cards is itself a changelog* — params count, benchmark table vs the older card,
   new API params (`reasoning_effort`), recommended sampling config (temp/top_p), max
   output length, attached modules (e.g. a speculative-decoding card saying "not a new
   model, same checkpoint + module").
6. **Separate papers for components**: features often ship as their own paper (e.g. DSpark
   speculative decoding, arXiv:2607.05147), NOT inside the main tech report. Grep the
   org's HF Papers list for component names.

If `web_search` returns empty arrays repeatedly, skip search entirely — this ladder is
faster and more reliable for named releases.

## Evidence-labeling framework

For each candidate mechanism (continued pretraining, SFT, distillation, rejection
sampling, RL/GRPO, agent/tool-use environments, long-context training, MoE routing,
inference/test-time changes) assign exactly one label:

- **Documented** — stated in the tech report / changelog / model card.
- **Probable** — implied by the documented pipeline + the benchmark delta (agentic-only
  jump ⇒ large agentic GRPO run; consolidation stage ⇒ distillation re-run with better
  teachers).
- **Speculative** — no official evidence (e.g. MoE routing manipulation in post-training).
- **Excluded** — changelog rules it out explicitly ("only re-post-trained").

## Delta-reconstruction technique

- Compare the **new model card's benchmark table vs the previous card's**: which axis
  moved (agentic vs knowledge vs reasoning)? That constrains which training stage changed.
- New **API params / templates / sampling recommendations** reveal test-time changes.
- The card's **eval-config notes** (e.g. "max effort, temp 1.0, top_p 0.95, 384K output")
  hint at the RL config that produced it (reduced length penalty, long-context RL,
  effort-specialist training).

## Small-budget reproducibility playbook (ranked by capability-per-dollar)

1. **Test-time levers — free, immediate**: reasoning-effort tiers, persistent thinking
   across tool rounds, structured/XML tool-call schemas, best-of-N + self-consistency +
   verifier reranking, multi-attempt agent loops. DeepSeek-V4's own tables show reasoning
   effort alone moved the same weights 8.1→34.8 (HLE) and 1.0→33.0 (Apex).
2. **GRPO with rule-based rewards + an RL-trained generative reward model** (verl,
   OpenRLHF, TRL). The GRM-as-actor trick (judging + generation trained jointly) is
   documented and cheap to replicate at small scale.
3. **On-policy distillation (OPD)** with 2–4 domain specialists; token-level reverse KL is
   the budget entry point vs full-vocabulary logits.
4. **Sandboxed agentic trajectory capture** (~1–5K outcome-verified episodes from
   OpenHands/SWE-agent/Terminal-Bench harnesses, logged for replay) then SFT+GRPO; or
   distill from strong open models (licensing-safe vs closed APIs).
5. **FP4 QAT only if already serving quantized**: lossless FP4→FP8 dequant lets QAT run
   inside the existing FP8 training pipeline.
6. **Skip on small budgets**: MoE routing surgery (speculative), continued pretraining,
   million-token RL from scratch (use 32–128K).

## Case study: DeepSeek lineage and the V4-Flash-0731 jump

The verified DeepSeek knowledge bank (V3→R1→V3.1→V3.2→V4→0731 pipeline facts, GRPO/GRM/
OPD/DSpark/DSec/FP4-QAT details, sources) lives in
`references/deepseek-post-training-recipe.md`. Use it as both an example of the workflow
output and a ready-to-cite fact base for future DeepSeek questions.

## Pitfalls

- Treating a point-release benchmark jump as a new architecture — check the changelog's
  architecture/size wording FIRST.
- Mixing "documented" and "probable" in one sentence — keep labels explicit per mechanism.
- Searching when the changelog + model cards already answer the question.
- Assuming the main tech report covers every component (check for separate papers).
