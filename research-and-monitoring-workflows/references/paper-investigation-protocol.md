# Paper Deep-Investigation Protocol

## When to Use
When you need a thorough, evidence-based investigation of a specific paper — not just a skim of the abstract. Use this when verifying claims, extracting method equations, building reproduction matrices, or doing competitive analysis of a paper's results.

## Step-by-Step Protocol

### 1. Establish Identity
Resolve the paper across all known identifiers. A paper may be referenced by any combination of:
- **arXiv ID** (e.g., `2508.05070`)
- **OpenReview forum ID** (e.g., `fOpKd5S9Bw` from `forum?id=fOpKd5S9Bw`)
- **Conference + paper number** (e.g., `ICML 2026 #6181`)
- **Full title** or partial title match
- **Conference virtual site URL** (e.g., `https://icml.cc/virtual/2026/papers.html`, `https://neurips.cc/virtual/...`)

**Commands (try in order):**

1. **arXiv** — `curl -sL "https://arxiv.org/search/?query=\"FULL TITLE\"&searchtype=all" | grep -oP 'arxiv\.org/abs/\K\S+' | head -5`

2. **OpenReview direct** — `https://openreview.net/forum?id=FORUM_ID`
   - **Pitfall**: OpenReview uses Cloudflare Turnstile. The browser will show a challenge box. Clicking the checkbox may fail silently ("Verification hiccup, retrying..."). The API at `https://api2.openreview.net/notes?forum=FORUM_ID` also returns 403 `ChallengeRequiredError`. Solution: use the browser tool, check the box manually if possible. Expect it to fail — have fallbacks ready.
   - The OpenReview forum URL may redirect to `/challenge?redirect=...` when challenged. The actual forum ID in the URL is the authoritative cross-reference key.

3. **Curated literature indexes** — When web_search returns empty for multi-term queries (SearXNG limitation), use known curated lists:
   - `naganandy/graph-based-deep-learning-literature` → check `conference-publications/folders/years/YYYY/publications_CONF/papername/README.md` for bib+links
   - `curl -sL "https://raw.githubusercontent.com/naganandy/graph-based-deep-learning-literature/master/conference-publications/README.md" | grep -i -B1 -A2 "PAPER KEYWORD"`
   - These lists often include the exact OpenReview forum ID, BibTeX, and any linked code repos.

4. **Conference virtual site** — ICML/NeurIPS/ICLR virtual sites host paper titles, authors, and poster session info even for papers without arxiv IDs:
   - `https://icml.cc/virtual/2026/papers.html` (searchable via browser or by scrolling)
   - Use browser with `browser_type` into the search box, set search kind to "title" if a dropdown exists.
   - Search by short title keywords, not full title — the search may match fragments.
   - The virtual site confirms acceptance and gives authorship but may not show the full abstract.
   - **Resolving a "Conference #N" identifier** (e.g., "ICML 2026 #2148"): This is the paper's position in the conference's submission/review system, not its OpenReview forum ID. To resolve it: search the conference virtual site (e.g., `icml.cc/virtual/2026/papers.html`) by title keywords until you find the matching paper. Its OpenReview forum ID is typically rendered as a link on the paper's detail page or listed in a curated literature index. The paper number alone is **not** sufficient to construct the OpenReview URL — you need the forum ID (e.g., `vv4TMkyfWA`), which must be looked up via search or curated indexes.

5. **LoG (Learning on Graphs) schedule page** — `https://logconference.github.io/schedule-orals/` (or the current year's variant) lists papers with OpenReview links, abstracts, and oral/poster timing.

6. **Author GitHub profile scan** — Navigate to each author's GitHub profile and list repositories directly. Even if a paper's code repo isn't listed in the README or abstract, it may exist under the author's account under a different name. Search terms to try on GitHub:
   - Paper name keywords (e.g., "tango", "tangential")
   - Author's profile → repositories tab (browser_navigate to `https://github.com/AUTHOR?tab=repositories`)
   - Generic search on GitHub: `curl -s "https://api.github.com/search/repositories?q=tango+gnn+energy"`

### 2. Fetch Full Text

**Preferred method — arXiv PDF → pdftotext:**
```bash
curl -sL -o /tmp/paper.pdf "https://arxiv.org/pdf/ARXIV_ID.pdf"
pdftotext -layout /tmp/paper.pdf /tmp/paper.txt
```
- `-layout` flag preserves column alignment, essential for reading multi-column results tables.
- Read the output with `read_file(path="/tmp/paper.txt")`, paginating if large.

**Fallback — arXiv HTML experimental version:**
```
https://arxiv.org/html/ARXIV_IDv1
```
- Easier to parse programmatically (valid HTML), may have rendering differences from PDF.
- May be truncated for long papers.

**BibTeX retrieval (no scraping needed):**
```bash
curl https://arxiv.org/bibtex/ARXIV_ID
```
Returns a clean BibTeX citation. This is the fastest way to get exact author list, title, year, and eprint ID.

### 3. Extract Structured Information

From the full text, extract these categories systematically:

| Category | What to look for |
|----------|-----------------|
| **Bibliographic metadata** | Authors, affiliations, date, license, subject class |
| **Core equations** | The method's key mathematical formulation (typically 2-5 numbered equations) |
| **Architecture diagram** | How components connect (description from text + Figure references) |
| **Datasets** | Name, size, train/val/test splits, source paper citation |
| **Backbones tested** | The base architectures the method is plugged into |
| **Metrics** | For each dataset: the metric name, direction (↑ better / ↓ better) |
| **Results tables** | Full table content: every row (methods) and every column (datasets/metrics) |
| **Ablation tables** | Controlled experiments isolating each component |
| **Hyperparameters** | Grid ranges, not just final chosen values |
| **Runtime/complexity** | If reported, note hardware, batch size, timing, and O() complexity |

### 4. Claims Verification

For each claim the paper makes (especially in the abstract, introduction, and conclusions):

1. **Quote the exact claim** from the paper text.
2. **Find the supporting evidence**: table number, figure, or section.
3. **Extract the relevant numbers** from that source.
4. **Judge the claim**: SUPPORTED / PARTIALLY SUPPORTED / NOT SUPPORTED.
   - *PARTIALLY SUPPORTED* means the claim is directionally correct but nuanced (e.g., "outperforms" means only on some metrics, or within error bars).
   - Note statistical significance: are the reported stds overlapping?

5. **Audit the claim's scope grammar, not only its numbers.** A statement such as “across datasets, lengths, and budgets” may cite a value that actually belongs to one context-length/budget cell averaged across datasets. Record the exact aggregation axes and classify correct numbers with overstated scope as PARTIALLY SUPPORTED.
6. **Recompute derived values from primitive cells.** Recalculate means, deltas, relative drops, and significance thresholds. Keep both the primitive-cell reconstruction and the printed-average reconstruction when one-decimal rounding prevents exact recovery; do not call a ≤0.1-point discrepancy a contradiction without unrounded data.
7. **Check version drift.** If a challenge, review, or blog names table/section numbers, fetch both the contemporaneous manuscript revision and latest public revision. Build a small mapping such as “v1 Table 2 → v5 Table 4” and verify whether values changed or only numbering changed.
8. **Triangulate implementation claims across paper, README, and launch scripts.** For hardware/compute, compare prose against executable settings (`nodes × GPUs/node × hours`) and recompute GPU-hours. For supported budgets, compare evaluation loops against assertions/minimums in the called code. Treat contradictions as reproducibility findings even when the headline result table is arithmetically sound.
9. **Separate evidence levels.** Label table arithmetic, released-code smoke tests, scaled checkpoint experiments, and full retraining as distinct evidence. A real-data four-example GPU probe can verify mechanism feasibility but cannot re-estimate a 128-example × three-seed accuracy claim.

### 3b. Extract Structured Tables from arXiv HTML (Fallback / Complement to PDF)

When the PDF's multi-column tables are garbled by `pdftotext`, use the arXiv HTML experimental version or the **browser tool** instead. See `references/arxiv-html-table-extraction.md` for the full protocol covering both curl/sed and browser_console methods. Key techniques:

- **Locate tables**: `curl -sL "$HTML_URL" | grep -n 'ltx_tag_table\\|ltx_tag_figure'` to get line numbers for every table/figure.
- **Extract by line range**: `curl -sL "$HTML_URL" | sed -n 'START,ENDp'` to carve out the table HTML.
- **Browser console method (for long/truncated HTML)**: `browser_navigate(url)` then `[...document.querySelectorAll('table')].map((t,i) => ({idx:i, caption: t.previousElementSibling?.textContent?.slice(0,100)||'no caption', rows:t.rows.length}))` to discover tables. Then extract: `let t = document.querySelectorAll('table')[N]; [...t.rows].map(r => [...r.cells].map(c => c.textContent.trim()))`.
- **⚠️ Variable redeclaration in browser_console**: The JS environment persists across calls. Using `let t = ...` with the same name twice errors with `SyntaxError: Identifier 't' has already been declared`. Use `var` scoping or unique variable names per call.
- **Read color-coded budgets**: MemOCR-style papers color rows by budget (e.g., `#FDF2F1` = 16-token extreme budget, `#EEF8F3` = 1024-token full budget). The color is in `--ltx-bg-color:#HEX;` on `<tr>` or `<th>` elements.
- **Distinguish best vs second-best**: `<span class="ltx_text ltx_font_bold">` = **bold** = best; `<span class="ltx_text ltx_framed ltx_framed_underline">` = underline = second best.
- **Extract relative drops**: Small grey parentheticals `<span style="font-size:70%;...;color:#808080;">(–16.6%)</span>` are the performance drop from the reference budget.
- **Get figure captions**: Same as tables — extract the `<figcaption>` content via line range.
- **Get the e-print tarball** for LaTeX source and full-resolution figures: `curl -sL "https://arxiv.org/e-print/ARXIV_IDv5" -o /tmp/paper.tar.gz`
- **ICML virtual site search**: `https://icml.cc/virtual/2026/papers.html?filter=title&search=KEYWORD` is faster than the interactive browser search.

### 5. Build the Reproduction Matrix

A reproduction matrix captures what a practitioner would need to actually reproduce the results. Key fields:

| Field | What to capture |
|-------|----------------|
| **arXiv ID** | The paper identifier |
| **Code repo** | URL or "Not released" (with paper's stated intent) |
| **Framework** | PyTorch / JAX / etc. |
| **Hardware** | GPU model, RAM |
| **Optimizer** | Name, learning rate, scheduler |
| **Hyperparameters** | Key config values or grid ranges |
| **Seeds** | Number of random seeds averaged |
| **Data splits** | Official splits or custom |
| **Parameter budget** | If any (e.g., 500K for LRGB) |
| **Runtime** | ms/epoch if reported |

### 7. Worst-Case Fallback: No Code + No arXiv + No OpenReview Access

When the paper has no code repo, no arxiv preprint, and OpenReview is blocked by Cloudflare:

1. **Confirm acceptance via conference virtual site** — ICML/NeurIPS/ICLR/LoG virtual sites list the paper by title. This confirms the paper exists, is accepted, and is not withdrawn. Breeds, exact authorship, and poster session timing are usually visible.

2. **Confirm no code via exhaustive search**:
   - Check EVERY author's GitHub profile (navigate to `https://github.com/AUTHOR?tab=repositories`)
   - Search GitHub API: `curl -s "https://api.github.com/search/repositories?q=KEYWORD1+KEYWORD2+gnn"` (try various keyword combos)
   - Search PaperWithCode, PapersWithCode, and the conference's own code submission links
   - If nothing found: state **"No public code repository exists"** definitively.

3. **Extract what IS available** from public metadata:
   - Full title and exact author list (from virtual site or curated index README)
   - BibTeX citation (from curated index README)
   - Conference venue, oral/poster designation
   - LoG schedule pages often include the full abstract in the page HTML even when OpenReview is blocked — check `browser_snapshot(full=true)` after scrolling to the paper's heading on the schedule page.

4. **Infer reproduction details from author's prior work** — same authors on earlier papers use consistent:
   - Framework (PyTorch + PyG for Eliasof/Haber/Schönlieb papers)
   - Dataset choices (OGB, ZINC, TU datasets, synthetic graphs)
   - Evaluation protocol (seeds, metrics, splits)
   - Document the inference chain explicitly: "Based on authors' prior work (TDE-GNN, GRANOLA), expected framework is PyTorch + PyTorch Geometric."

5. **Build the reproduction matrix with confidence labels**:
   - Definitively known fields: authors, venue, title, conference timing
   - Inferred fields (label as "inferred from prior work"): framework, expected datasets, expected backbones
   - Unknown fields (label as "unknown — code not released"): exact hyperparameters, model sizes, runtime, hardware

## Pitfalls

1. **OpenReview Cloudflare**: The browser will show a Turnstile challenge. Clicking the checkbox may fail silently ("Verification hiccup, retrying..."). Direct API calls also return 403. Solve once or fall back to arXiv as the primary source.
2. **PDF-to-text artifacts**: Equations rendered as special characters, table grids/separators lost, superscript/subscript flattened. Always cross-reference equation numbers and variable names with the PDF visual.
3. **Missing code**: "Will be released upon acceptance" means the code is not yet available and cannot be inspected. Note this explicitly.
4. **Table reading from pdftotext**: Layout mode preserves columns but tables spanning pages may split mid-row. Read the text around the table for column headers that repeat on subsequent pages.
5. **Empty search results**: SearXNG-based web_search returns empty arrays for many academic queries. Use direct arXiv and OpenReview URLs, not web_search, for paper-specific lookups.
6. **OpenReview forum ID ≠ acceptance**: A valid OpenReview forum ID (like `KHhO311xZ2`) only proves a submission was created — not that it was accepted, published, or even reviewed. It could be desk-rejected, withdrawn, or rejected. Always confirm acceptance independently on the conference virtual site.
7. **"Paper #N" numbering ambiguity**: Conference numbers like "ICML 2026 #11440" are ambiguous between the OpenReview submission number and the conference virtual site's poster number. These are disconnected numbering systems — do not construct URLs like `icml.cc/virtual/2026/poster/11440` from OpenReview paper numbers (that may point to a completely different paper). Resolve ambiguous numbers by searching the conference virtual site by title keywords only.
8. **When every channel returns nothing**: If OpenReview is blocked, no arXiv ID exists, the conference virtual site search returns nothing, no indexes list the paper, and no GitHub repos match — the most likely explanation is the paper was NOT accepted or the identifier is incorrect. Document the dead-end clearly: list every identifier tried and what each channel returned, give ranked plausible explanations, and suggest a concrete next step (verify the OpenReview ID, check back after camera-ready deadline, etc.).
