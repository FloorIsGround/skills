# arXiv HTML Paper — Table & Figure Extraction

## When to Use This

When the arXiv PDF is available but you need to extract structured data from tables and figures programmatically — especially for papers with many tables, multi-column layouts, or dense numeric data that `pdftotext -layout` garbles. The arXiv HTML experimental version is well-structured HTML that's much easier to parse than PDF text.

## Extraction Method Selection

There are **two complementary methods** for extracting data from arXiv HTML papers:

| Factor | curl/sed (method A) | browser_console (method B) |
|--------|-------------------|--------------------------|
| **Best for** | Short papers, quick capture of one table | Long papers (>10K lines), deep text search, dynamic content |
| **Deals with truncation** | ❌ — arXiv HTML may be truncated for long papers | ✅ — browser renders the full page |
| **DOM search** | grep on raw HTML (fragile) | JS `document.querySelector` (robust) |
| **Multiple calls** | Stateless (safe) | Stateful — variable redeclaration errors possible |
| **Table extraction** | sed/cut on HTML source | `Array.from + map + textContent` |
| **Speed** | Fast (no browser startup) | Slower (browser startup + JS eval) |

**Start with curl/sed for quick checks; switch to browser_console when the paper is long** (symptoms: HTML version truncation, missing appendices, or multi-MB HTML that overwhelms grep).

## Section: browser_console Method (Method B)

For long papers where the arXiv HTML is truncated, use the **browser tool** to render the full page, then extract data from the live DOM via JS.

### B.1. Navigate and Sniff the Page Size

```javascript
// How big is the article? Useful to know if HTML truncation is occurring
document.querySelector('article').innerHTML.length
```

If >500K chars, you're in a long-paper scenario where method A (curl/sed) may miss appendices.

### B.2. Discover All Tables and Figures

```javascript
[...document.querySelectorAll('table')].map((t,i) => ({
  idx: i,
  caption: t.previousElementSibling?.textContent?.slice(0,100) || 'no caption',
  rows: t.rows.length
}))
```

Returns an array of {idx, caption preview, row count} so you can target the exact table by index.

### B.3. Extract a Specific Table

Each table has a stable index from the discovery step:

```javascript
// Extract table at index N as a 2D array of cell text
let t = document.querySelectorAll('table')[N];
[...t.rows].map(r => [...r.cells].map(c => c.textContent.trim()))
```

### B.4. Search for Keywords in the Full Text

```javascript
// Find a keyword: returns snippet ±100 chars around the first occurrence
let txt = document.querySelector('article').innerText;
let i = txt.toLowerCase().indexOf('keyword');
console.log(txt.slice(Math.max(0,i-100), i+200));
```

### B.5. Search Multiple Keywords

```javascript
var body = document.querySelector('article').innerText.toLowerCase();
var terms = ['objective', 'reward', 'compression', 'ablat'];
for(var term of terms) {
  var pos = body.indexOf(term);
  if(pos >= 0) console.log(term, ':', body.slice(Math.max(0,pos-50), pos+100));
}
```

### B.6. Variable Redeclaration Pitfall

`browser_console` runs each expression in a persistent JavaScript context. Using `let`/`const` with the same name across multiple calls causes `SyntaxError: Identifier 'X' has already been declared`.

**✅ Safe patterns** (pick one):
```javascript
// Pattern 1: var (function-scoped, can redeclare)
var t = document.querySelectorAll('table')[N]; [...t.rows].map(r => [...r.cells].map(c => c.textContent.trim()))

// Pattern 2: Fresh variable name per call
let table2 = document.querySelectorAll('table')[2]; [...table2.rows].map(...)
let table5 = document.querySelectorAll('table')[5]; [...table5.rows].map(...)

// Pattern 3: Wrap in an IIFE
(function(t) { [...t.rows].map(r => [...r.cells].map(...)]})(document.querySelectorAll('table')[N])
```

**❌ Dangerous pattern** (will error on second call):
```javascript
let t = document.querySelectorAll('table')[N];  // first call — works
let t = document.querySelectorAll('table')[M];  // second call — SyntaxError!
```

## Workflow (Method A — curl/sed)

### 1. Fetch the HTML version

```bash
PAPER_ID="2601.21468"
HTML_URL="https://arxiv.org/html/${PAPER_ID}v5"   # specific version
# or without version:
HTML_URL="https://arxiv.org/html/${PAPER_ID}"
```

### 2. Locate All Tables and Figures

```bash
curl -sL "$HTML_URL" | grep -n 'ltx_tag_table\|ltx_tag_figure'
```

This outputs line numbers. Each table/figure has a stable HTML `id`:

| Pattern | Type |
|---------|------|
| `<figure id="S3.T1" class="ltx_table">` | Table |
| `<figure id="S4.F4" class="ltx_figure">` | Figure |
| `<figure id="S4.T2" class="ltx_table">` | Table |
| `<figcaption class="ltx_caption">` | Caption (table/figure number + title) |

**Example output from MemOCR:**
```
723:<figure id="S3.T1" class="ltx_table">
1132:</figure>
1236:<figure id="S4.T2" class="ltx_table">
1366:</figure>
1835:<figure id="S4.F4" class="ltx_figure">
1841:</figure>
```

### 3. Extract Caption + Context

```bash
curl -sL "$HTML_URL" | sed -n '723,725p'
# <figcaption class="ltx_caption ltx_centering">
#   <span class="ltx_tag ltx_tag_table">Table 1</span>:
#   Comparison of accuracy (%) across different context lengths ...
# </figcaption>
```

### 4. Extract Table Data

```bash
curl -sL "$HTML_URL" | sed -n '720,1140p'
```

**Reading the HTML table structure:**
Tables use `<table class="ltx_tabular">` with:
- `<th class="ltx_th ltx_th_row">` — row header (method name)
- `<td class="ltx_td ltx_align_center">` — data cell
- `<tr class="ltx_tr">` — row group (may carry `style="--ltx-bg-color:#..."`)

**Color-coded budget rows** (MemOCR convention):
| Budget | Background color |
|--------|-----------------|
| 1024 | `#EEF8F3` (light green) |
| 256 | `#F8FAF1` (light yellow) |
| 64 | `#FFFAEF` (light orange) |
| 16 | `#FDF2F1` (light pink/red) |

Color is stored in `style="--ltx-bg-color:#HEX;"` on `<th>`/`<td>`/`<tr>`. This maps rows to their budget when the visible column header is off-screen.

**Bold vs underlined styling:**
- `<span class="ltx_text ltx_font_bold">` = **bold** = best result
- `<span class="ltx_text ltx_framed ltx_framed_underline">` = underline = second best

**Relative drop in parentheticals:**
```html
<span style="font-size:70%;--ltx-fg-color:#808080;">(–16.6%)</span>
```
Small grey parentheticals = relative drop from reference budget.

**Section separator rows:**
```html
<tr style="--ltx-bg-color:#E6E6E6;">
  <th colspan="17"><span class="ltx_text ltx_font_italic">Visual Memory</span></th>
</tr>
```

### 5. Extract Figure Captions

```bash
curl -sL "$HTML_URL" | sed -n '1835,1841p'
```

Figures embed an `<img>` with `src` relative to the HTML page:
```html
<img src="2601.21468v5/x1.png" />
```
Full URL: `https://arxiv.org/html/2601.21468v5/x1.png`. Use `browser_vision` for visual analysis.

### 6. Search for Section Content

```bash
# Find paragraphs mentioning a specific keyword
curl -sL "$HTML_URL" | grep -A2 -B2 "MemOCR degrades"

# Find all references to a specific table
curl -sL "$HTML_URL" | grep -n "Table.*1" | head -20

# Extract a subsection
curl -sL "$HTML_URL" | sed -n '2760,2950p'
```

### 7. Get the arXiv E-print Tarball (Source + Figures)

```bash
curl -sL "https://arxiv.org/e-print/${PAPER_ID}v5" -o /tmp/paper.tar.gz
tar tzf /tmp/paper.tar.gz | head -30
```

Contains LaTeX source, all figure images, auxiliary material, and often a `references.bib`.

### 8. Discover Additional Resources via GitHub Badges

```bash
curl -sL "https://raw.githubusercontent.com/ORG/REPO/main/README.md" \
  | grep -oP 'https?://[^") ]+' | grep -v 'img.shields.io'
```

### 9. ICML Virtual Site Search with URL Parameters

```
https://icml.cc/virtual/2026/papers.html?filter=title&search=KEYWORD
```

Faster than the interactive search box.

## Pitfalls

1. **HTML version may be truncated** — arXiv truncates very long HTML papers. Use PDF for appendices, HTML for main-body extraction.
2. **Scaled tables** — arXiv uses `transform:scale(...)` on `<div class="ltx_transformed_inner">`. The `<td>` values inside are the real ones; the scaling is cosmetic.
3. **grep truncation** — multi-megabyte HTML may truncate in terminal. Pipe to `head -100` or save to temp file.
4. **Table spans many lines** — a single `<figure class="ltx_table">` may span hundreds of lines. Use the `id` to find exact start.
5. **Nested spans** — values are wrapped in multiple `<span>` elements. Innermost `<span>` has the real number.
6. **HTML may not exist for older papers** — arXiv HTML experimental is available from ~2024+. Fall back to PDF→pdftotext.
7. **Equation rendering** — `<math>` elements with MathML may contain variable names used in the method. Read them through the MathML annotation fields.
