# Browser-Based Benchmark & Data Extraction

## When to Use This

When `web_extract` fails or your backend is SearXNG-only (no Firecrawl/Tavily/Exa), use `browser_navigate` + `browser_console` with JavaScript to pull structured data from JS-heavy pages — model announcements, benchmark tables, pricing cards, comparison widgets.

## Core Technique

```python
# In browser_console(expression="..."):

# 1. Extract all tables as HTML
"Array.from(document.querySelectorAll('table')).map(t => t.outerHTML).join('\\n\\n==========\\n\\n')"

# 2. Extract specific sections by keyword
"""
const els = document.querySelectorAll('h2, h3, h4, p, li');
let result = [];
let capture = false;
for (const el of els) {
  const t = el.textContent.trim();
  if (t.includes('Benchmarks show')) capture = true;
  if (t.includes('CONCLUSION')) capture = false;
  if (capture && t.length > 30) result.push(t);
}
result.join('\\n---\\n');
"""

# 3. Extract a middle portion of page body (skip nav/header/footer)
"document.body.innerText.substring(4000, 9000)"
```

## Why This Works

- `browser_navigate` loads the full DOM with JS executed (unlike `web_extract` which gets server-rendered text only)
- `browser_console(expression=...)` runs arbitrary JS in the page context — DOM queries, scroll, filter
- Tables rendered by JS frameworks (React, Vue, Svelte) are fully available in the DOM

## Common Patterns

| Goal | Expression |
|------|-----------|
| Dump all tables | `Array.from(document.querySelectorAll('table')).map(t => t.outerHTML)` |
| Read page text section | `document.body.innerText.substring(2000, 8000)` |
| Scroll to position | `window.scrollTo(0, 5000)` |
| Get page height | `document.body.scrollHeight` |
| Filter paragraphs by keyword | `Array.from(document.querySelectorAll('p')).filter(p => p.textContent.includes('benchmark')).map(p => p.textContent.trim())` |

## Pitfalls

- Sites with aggressive bot detection (Cloudflare, DataDome) block the browser too — check the page title for "Just a moment..."
- Reddit often serves a JS challenge page that `browser_console` can't bypass
- Large tables may truncate in the snapshot; use `browser_console` with JS to get raw HTML
- Video players on the page consume attention from the snapshot output — JS extraction lets you skip past them
