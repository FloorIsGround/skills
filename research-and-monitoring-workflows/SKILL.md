---
name: research-and-monitoring-workflows
description: Use when researching or monitoring information sources.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [research, arxiv, monitoring, papers, youtube, polymarket]
---

# Research and Monitoring Workflows

## When to Use

Use for source discovery, ongoing information monitoring, or multi-source research synthesis. Use source-specific tools to fetch grounded material, preserve citations/URLs, and separate raw findings from analysis.

## Route by Source

- **Academic papers**: arXiv search and paper-writing workflows.
  - **Paper deep-investigation**: For thorough, evidence-based investigation of a specific paper — resolving identifiers, fetching full text via PDF→pdftotext or arXiv HTML extraction, extracting equations/tables/claims, verifying each claim against concrete numbers, and building a reproduction matrix. See `references/paper-investigation-protocol.md` for the complete step-by-step protocol, including how to handle OpenReview Cloudflare challenges, extract structured info from tables, and judge SUPPORTED/PARTIALLY SUPPORTED/NOT SUPPORTED for each claim. For tables that `pdftotext -layout` garbles (multi-column layouts), see `references/arxiv-html-table-extraction.md` for a programmatic HTML-based extraction technique. For turning verified claims into a costed reproduction experiment plan (paper-auditable vs. experiment-required classification, statistical testing design, scaled training design, GPU cost estimation), see `references/reproduction-experiment-audit.md`.
  - **Curated literature index fallback (when arXiv/OpenReview blocked or missing)**: The `naganandy/graph-based-deep-learning-literature` repo on GitHub indexes papers by conference with BibTeX, OpenReview links, and in many cases linked code repos. Curl the raw README and grep for keywords to find papers that are otherwise invisible to SearXNG search. See `references/paper-investigation-protocol.md` Step 1 for exact commands.
  - **Conference virtual site (ICML/NeurIPS/ICLR)**: When no arxiv ID exists and OpenReview is blocked, the conference virtual site confirms acceptance and lists authors. ICML: `https://icml.cc/virtual/YEAR/papers.html`. Use the browser to search by title keyword.
- **Long-term monitoring**: blogs and RSS/Atom feeds.
- **Continuous intelligence services and commercial research agents**: assess exact model capabilities, shared evidence/event stores, acquisition and editorial economics, provider storage/resale rights, API metering and measured event recall. See `references/continuous-intelligence-feasibility.md`.
- **Markets and forecasts**: Polymarket markets, prices, and orderbooks.
- **Knowledge bases**: LLM Wiki style interlinked markdown KBs.
- **Video content**: YouTube transcripts to summaries, threads, or blog drafts.
- **Benchmark tables & model announcement pages**: When `web_extract` can't reach JS-heavy pages (SearXNG-only backend, Cloudflare, etc.), use `browser_navigate` + `browser_console(expression=...)` with JavaScript to pull structured tables and text from the live DOM. See `references/browser-benchmark-extraction.md` for reusable JS snippets and patterns.
- **New-model, domain-specific benchmark claims**: Confirm the exact model identity, classify every score as verified/reported/provisional, and inspect the requested domain's benchmark-owner leaderboards directly. Never treat adjacent coding, SWE, terminal, browsing, or general-agent scores as evidence for a specialist domain such as cybersecurity. Timestamp negative findings and name the dedicated sources checked. See `references/emerging-model-benchmark-verification.md` for the evidence ladder, cyber benchmark surfaces, search variants, and reporting template.
- **Post-training recipes versus behavioral localization**: Start with the developer's current release write-up and model card, follow their linked training notebooks or source, then inspect the pinned checkpoint config for layer numbering and block types. Use the developer's sitemap or docs index when search misses the pages; parse raw notebook JSON and read relevant cells without executing them. Separate training stages and specialist teacher models from final-model topology, configured adapter targets from measured causal mechanisms, and response sensitivity from task-specific localization. A recipe targeting many projection types does not establish where a behavior lives. Name the sources checked when no layer-level attribution is found rather than claiming none exists anywhere; do not transfer layer numbers from an older family or different checkpoint.
- **Model research & pricing analysis**: When comparing LLMs/VLMs by capability, benchmark performance, and cost, use the OpenRouter API (`/api/v1/models`) to programmatically filter models by input modalities (e.g. `image` for vision), pricing tiers, and context windows. A reusable script `scripts/openrouter-vision-pricing.py` packages this workflow with CLI flags (`--top`, `--min-context`). Cross-reference candidate models against dedicated VLM benchmark leaderboards (OpenVLM Leaderboard on HuggingFace, Artificial Analysis) to build a cost-vs-quality matrix. See `references/model-pricing-api.md` for the full workflow, filtering recipes, and benchmark sources.

- **HuggingFace model card research (CPU/local hardware feasibility)**: When evaluating models for CPU-only, memory-constrained, or GPU-less hardware, run a systematic investigation pipeline:
  1. **Fetch README** — `curl -sL "https://huggingface.co/USER/MODEL/raw/main/README.md" | head -200` for license, params, architecture, limitations.
  2. **Fetch config.json** — `curl -sL "https://huggingface.co/USER/MODEL/raw/main/config.json"` to extract `hidden_size`, `num_hidden_layers`, `vocab_size`, `max_position_embeddings`, `torch_dtype`, `model_type`, and onnx support (check sibling files for `onnx/` directory).
  3. **Get true model file size via LFS pointer** — The HF API's sibling metadata often lacks file sizes. Fetch the Git LFS pointer file directly: `curl -s "https://huggingface.co/USER/MODEL/raw/main/pytorch_model.bin"` (or `model.safetensors`). Output contains `size` and `oid sha256` fields. Convert: `RAM(fp32) = size_bytes / 1024^3`, `RAM(fp16) = RAM(fp32) / 2`.
  4. **List all repo files** — `curl -s "https://huggingface.co/api/models/USER/MODEL" | python3 -c "import json,sys; d=json.load(sys.stdin); [print(s['rfilename']) for s in d['siblings']]"` to detect ONNX exports, LoRA adapters (`adapter_config.json`), sharded weights, or custom Python code.
  5. **Tokenizer-only study** — With `transformers` installed: `AutoTokenizer.from_pretrained("USER/MODEL", trust_remote_code=True)`. Verify vocab size, tokenizer class, model_max_length. Encode sample text and code snippets to compare token efficiency across candidates. No model weights are downloaded.
  6. **Compute hardware feasibility** — Using real disk size, fp32/fp16 RAM estimates, context length vs task needs, and CPU generation (AVX2/AVX-512 status determines inference speed). All compared against `free -h`, `nproc`, `cat /proc/cpuinfo`. See `references/hf-model-card-research.md` for a full session trace with concrete commands for 9 model families.

## Shared Workflow

1. Define query, timeframe, and inclusion criteria.
2. Fetch source material with URLs/IDs.
3. Deduplicate and rank relevance.
4. Summarize with citations.
5. Distinguish direct evidence from interpretation.

## Paper Writing

For ML conference papers, structure work around contribution, experiments, related work, citations, ablations, human evaluation, and submission checklist. Keep citation workflows explicit.

## Common Pitfalls

1. Summarizing without source IDs or URLs.
2. Mixing current market data with stale cached notes.
3. Treating transcripts as perfect quotes.
4. Writing paper claims before checking evidence.
5. **Trusting `siblings[].size` from the HuggingFace API** — it's often null or unreliable. Always read the Git LFS pointer file (`pytorch_model.bin` or `model.safetensors` at `raw/main/`) for the real weight size. The first `Content-Length` header from `curl -I` on `resolve/main/` also returns only the LFS pointer (~1KB), not the real file. Use `curl -s "https://huggingface.co/USER/MODEL/raw/main/pytorch_model.bin"` to get the pointer text containing `size` and `oid sha256`.
6. **Treating a page-extraction failure as absence of source material** — use successful `web_extract` output when available; if a Hugging Face page fails or omits needed content, fetch `/raw/main/README.md` or `/raw/main/config.json` directly. Read linked notebook JSON from its raw repository URL and select relevant cells without executing it; presentation pages and search indexes can omit the implementation evidence.
7. **Not checking transformers version requirements** — ModernBERT needs ≥ 4.48.0, Qwen3 needs ≥ 4.51.0. The config.json `transformers_version` field tells you the minimum.
9. **Assuming web_search finds papers** — SearXNG-based web_search returns empty arrays for many multi-term academic queries, especially on new/unreleased papers. Use direct URLs (arXiv, OpenReview, conference virtual sites, curated literature indexes on GitHub) rather than search for paper-specific lookups.
9b. **Empty `web_search` / `web_extract` failures mid-task** — When the SearXNG-only backend returns `{"web": []}` for several queries in a row, or `web_extract` errors with "SearXNG is a search-only backend", do NOT keep retrying search variants. Pivot to direct primary-source pulls in the same turn: HF Hub API (`https://huggingface.co/api/models?search=NAME`), leaderboard/forum DOM extraction via `browser_navigate` + `browser_console(expression=...)`, raw model cards via `curl -sL https://huggingface.co/ORG/MODEL/raw/main/README.md`, and the arXiv export API over **HTTPS** with a `--max-time` cap. Search is a discovery convenience, not a requirement — most research questions in this class are answerable faster from the leaderboard + HF API than from search snippets. For embedding/retrieval-model landscape questions specifically, see `references/embedding-model-landscape-recon.md`.
10. **Assuming a paper has an arxiv preprint** — ICML/NeurIPS accepted papers often have no arxiv ID even after acceptance, especially if submitted directly via OpenReview. Don't assume absence on arxiv means the paper is not real. Check the conference virtual site to confirm acceptance.
11. **Not checking author GitHub profiles directly** — The literature index README or OpenReview page may not link the code repo. The repo may exist under an author's personal GitHub but not be linked. Navigate to each author's profile and browse repositories.
12. **Assuming browser search on ICML virtual site works smoothly** — The search box on `icml.cc/virtual/2026/papers.html` may be finicky about search kind (title vs author), and the page is paginated with 400 papers shown at a time out of thousands. For narrow searches, prefer the direct URL filter: `https://icml.cc/virtual/YEAR/papers.html?filter=title&search=KEYWORD`. This bypasses the interactive search entirely.
13. **GitHub badges as resource discovery** — The GitHub repo README often has shields/badges at the top pointing to HuggingFace model checkpoints, project pages, and ICML poster pages. Extract them with `curl -sL "https://raw.githubusercontent.com/ORG/REPO/main/README.md" | grep -oP 'https?://[^") ]+' | grep -v 'img.shields.io'`. These may link resources (HF model weights, demo sites) not mentioned in the paper itself.
14. **arXiv HTML version truncation** — arXiv's HTML experimental version truncates very long papers (~>10K lines). For papers 22+ pages, the appendices may be missing entirely in the HTML. Use the PDF or the e-print tarball (`arxiv.org/e-print/IDv5`) for full appendices, figure images, and LaTeX source. Check: if `grep 'ltx_tag_table\\|ltx_tag_figure'` shows fewer tables than the PDF table of contents mentions, you're hitting truncation. **Fix: switch to `browser_navigate` + `browser_console` with JS queries against the live DOM** — the browser renders the full page, not the truncated HTML served to curl.
15. **Color-coded budget/regime rows in tables** — Papers that test multiple severity levels (budget, noise, compression) often color rows consistently. Capture the color→meaning mapping from the HTML (e.g., `#FDF2F1` = extreme condition) to reconstruct what each row tests without the visible column header. This is a general arXiv HTML rendering pattern, not paper-specific.
16. **browser_console variable redeclaration** — The JS execution context persists across `browser_console` calls. Using `let t = ...` or `const x = ...` with the same variable name in a second call produces `SyntaxError: Identifier 'X' has already been declared`. **Fix: use unique variable names per call (`let table5 = ...` instead of `let t = ...`), or use `var` (which tolerates redeclaration), or wrap in `(function(){...})()`.**

18. **OpenReview forum ID ≠ conference acceptance** — A valid OpenReview forum ID (e.g., `KHhO311xZ2` from `forum?id=KHhO311xZ2`) only proves a submission was created in OpenReview's system. It does NOT mean the paper was accepted. That ID could belong to a desk-rejected, withdrawn, or rejected-after-review paper, or one under review at a future venue. **Always confirm acceptance independently** on the conference virtual site (icml.cc/virtual/YEAR/papers.html) before treating it as a published paper.

19. **"Paper #N" identifier ambiguity** — "ICML 2026 #11440" is ambiguous between at least two numbering systems with zero overlap: the **OpenReview submission number** (an internal sequential ID assigned when submitted to OpenReview) and the **ICML virtual site poster number** (the `poster/XXX` path at icml.cc). These refer to completely different papers — `icml.cc/virtual/2026/poster/11440` was a PaddlePaddle workshop talk, not the sought paper. Never construct ICML poster URLs from OpenReview submission numbers. To resolve ambiguous paper numbers: search the conference virtual site by title keywords.

20. **Exhaustive search yielding zero results** — When every channel (OpenReview blocked, no arXiv, no conference program listing, no external indexes, no GitHub repos, no Paper Digest/Paper Copilot listing) returns nothing, don't report a nothing. The most likely explanations are (in rough order of likelihood):
    - The paper was **rejected or withdrawn** from the conference
    - The paper is **under review at a future venue** (preprint not yet public)
    - The identifier is **incorrect** (wrong OpenReview ID, wrong paper number, wrong venue year)
    - The paper was accepted but never posted to arXiv and proceedings aren't published yet
    - **Action**: document every identifier tried, what each channel returned, and the plausible explanations ranked by likelihood. Give the user a concrete next step (e.g., "verify the OpenReview ID", "check back after camera-ready deadline").

## Verification Checklist

- [ ] Source-specific fetch completed.
- [ ] URLs/IDs retained.
- [ ] Claims cite evidence.
- [ ] Current data refreshed when needed.
