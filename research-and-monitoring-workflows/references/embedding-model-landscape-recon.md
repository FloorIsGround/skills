# Embedding / Retrieval Model Landscape Recon

Recipe for answering "what's new in text embedding models / retrieval architectures / embedding inference" — the class of question where the MTEB leaderboard + HuggingFace Hub are the ground truth, and search is the slow path.

## When search fails (it often does here)

SearXNG-backed `web_search` returns `[]` on multi-term queries like `"embedding model" release 2026 (Qwen OR Gemini OR Jina)`, and `web_extract` hard-fails on this backend. Don't loop on query variants — go direct:

1. **MTEB models page (release-ordered catalog).** `browser_navigate("https://leaderboard.mteb.org/models")` sorts by release date descending by default. The card text per model includes: architecture type (`dense` / `late-interaction` / `cross-encoder` / `sparse`), params, embed dim, max tokens, release date, license, instruction-tuned flag, languages. One page = the last ~2 months of releases.
2. **Extract the full list programmatically** via `browser_console`:
   ```js
   (function(){ const links=[...document.querySelectorAll('a')].map(a=>a.textContent.trim()).filter(t=>t.length>5); const seen=new Set(); const out=[]; for(const t of links){ const k=t.slice(0,60); if(!seen.has(k)){seen.add(k); out.push(t.slice(0,110));}} return out.slice(0,60); })()
   ```
   Yields one line per model card (dedup by prefix). Use `var` or a fresh IIFE per call — the console context persists and `let`/`const` redeclaration throws (see SKILL.md pitfall 16).
3. **MTEB homepage = current leaders per board.** `browser_navigate("https://leaderboard.mteb.org/")` shows featured leaderboards (Multilingual v2, RTEB Multilingual, English) with the top model per size bracket (>5B / 1–5B / 500M–1B / <500M). This is the fastest way to answer "who's winning" without scraping tables.
4. **Model cards for architecture details.** `curl -sL https://huggingface.co/ORG/MODEL/raw/main/README.md | head -120` — the YAML frontmatter gives `base_model`, `license`, `tags` (look for `late-interaction`, `colpali`, `MaxSim`); the body gives pooling strategy (mean vs last-token), embedding dim + Matryoshka truncation support, training recipe (contrastive, distillation), and benchmark claims. Cross-check claims against the leaderboard, not the card.
5. **HF Hub search API for family discovery.** `curl -s "https://huggingface.co/api/models?search=NAME&limit=10"` → JSON with `id` + `createdAt`. Good for finding all size variants of a family (e.g. `harrier-oss-v1`, `jina-embeddings-v5`) and dating them.
6. **arXiv export API** for preprints: `https://export.arxiv.org/api/query?search_query=all:%22QUERY%22&sortBy=submittedDate&sortOrder=descending&max_results=15`. HTTPS only, and pass `--max-time 30` — it hangs without a timeout on some networks. Grep `<title>` / `<published>` from the Atom XML.

## What "meaningful advance" looks like in this domain (as of mid-2026)

Signals worth reporting when asked whether the field moved:

- **Architecture type shifts on the leaderboard.** The `late-interaction` (ColBERT-style multi-vector / MaxSim) share of new entries is a real trend signal vs. plain `dense`. Note it explicitly — it changes index size, retrieval quality-per-byte, and whether chunking is needed for visual docs.
- **New backbone conversions.** Embedding models are now routinely converted from strong decoder LLMs (Ministral, Qwen, etc.) with bidirectional-attention + mean pooling, or kept decoder-style with last-token pooling. Naming the base model is more informative than the parameter count.
- **Matryoshka / truncation support** (slice dims + re-normalize) and **multi-vector index footprint** (e.g. 320-dim multi-vectors beating 4096-dim single vectors at 8–12× smaller index) are the practical "quality per stored byte" levers.
- **Benchmark churn:** MTEB Multilingual v2 and RTEB (with private held-out tasks) have displaced the original MTEB as the boards vendors compete on. Date-stamp any "SOTA" claim against a specific board.
- **Inference-side advances are a separate axis** and often the bigger practical story: static embedding models (Model2Vec "potion" line — CPU throughput in the tens of thousands of sentences/sec), first-class pooling/embedding serving in vLLM/TEI/BEI (TensorRT-LLM + FP8 + embedding-tuned batching), and vector-level compression (binary/int8 quantization, truncation). Don't conflate "new model architecture" with "new inference economics" — report both.

## Pitfalls

- HF model-card benchmark tables are marketing. The card's "as of <date>" leaderboard snapshot is usually self-serving; verify rank against the live MTEB board before repeating it.
- `web_extract` on HF model *pages* fails with the SearXNG-only backend — always use `raw/main/README.md` (SKILL.md pitfall 6).
- The HF API `siblings[].size` field is unreliable for weight sizes — use the LFS pointer (SKILL.md pitfall 5) when RAM/disk feasibility matters.
