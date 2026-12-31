---
name: validate-live-site-parser-shape
description: Validate scrapers/parsers against live DOM/link shapes to catch silent drift.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [scraping, parser-validation, live-site, debugging, html, integration]

---

# Validate Live Site Parser Shape

Use this when a repository contains a scraper/parser for a website and the question is not just whether unit tests pass, but whether the implementation actually matches the live site.

This is especially useful for:
- HTML parsers built from synthetic fixtures
- crawlers that assume a certain DOM tree shape
- link extractors that depend on href/text patterns
- situations where silent parsing errors are more dangerous than hard failures

## Goal

Answer all of these separately:
1. Does the live site shape match the parser's assumptions?
2. Has the repo actually tested against the live site, or only synthetic HTML?
3. Are there silent correctness mismatches on real pages?
4. Are there structural exceptions the parser skips entirely?

## Workflow

### 1. Inspect the implementation and tests first

Read:
- the worker/parser implementation
- parser unit tests
- specs/notes mentioning the site

Look for:
- regexes used for href matching
- DOM selectors (`#tree`, `ul > li`, etc.)
- whether tests use handwritten HTML strings vs. recorded fixtures
- whether the code expects number text inside or outside links

Questions to answer from code before touching the site:
- What exact href patterns are expected?
- What exact text shape is expected?
- Does the parser derive IDs from full row text or anchor text?
- What page structures are required for records to be produced?

### 2. Inspect the live site with browser tools

Use `browser_navigate` and `browser_console` to confirm real DOM shape.

Check the index page for:
- chapter/listing links
- actual `href` values
- actual anchor text
- total matching link count

Typical JS snippets:

```js
Array.from(document.querySelectorAll('a[href]'))
  .map(a => ({text: a.textContent.trim(), href: a.getAttribute('href')}))
  .filter(x => /your-pattern/.test(x.href))
  .slice(0, 20)
```

Also count matches:

```js
Array.from(document.querySelectorAll('a[href]'))
  .filter(a => /your-pattern/.test(a.getAttribute('href')))
  .length
```

Then inspect representative detail/chapter pages and verify:
- required container exists (`#tree`, etc.)
- top-level child structure matches assumptions
- nested rows exist where expected
- whether the statute/item number is plain text, anchor text, or mixed content
- whether catchline/title lives inside the anchor

Useful DOM inspection snippets:

```js
document.querySelector('#tree') ? true : false
```

```js
Array.from(document.querySelectorAll('#tree > li')).slice(0,5).map(li => ({
  text: li.firstElementChild?.textContent?.trim(),
  childTag: li.firstElementChild?.tagName,
  nestedUl: !!li.querySelector(':scope > ul'),
  nestedCount: li.querySelectorAll(':scope > ul > li').length,
}))
```

```js
Array.from(document.querySelectorAll('#tree a[href]')).slice(0,20).map(a => ({
  text: a.textContent.trim(),
  href: a.getAttribute('href'),
  role: a.getAttribute('role'),
  class: a.className,
}))
```

For exact row shape, inspect both flattened text and innerHTML:

```js
Array.from(document.querySelectorAll('#tree > li > ul > li')).slice(0,8).map(li => ({
  text: li.textContent.replace(/\s+/g,' ').trim(),
  html: li.innerHTML,
}))
```

And to see text nodes vs anchors:

```js
Array.from(document.querySelectorAll('#tree > li > ul > li')).slice(0,8).map(li => ({
  nodes: Array.from(li.childNodes).map(n => ({
    type: n.nodeType,
    text: (n.textContent || '').trim(),
  })).filter(x => x.text),
}))
```

### 3. Exercise the real parser code against the live site

Do not stop at DOM inspection. Run the actual parser implementation against live HTML inside the project environment.

Prefer the repo's managed environment (`uv run`, venv python, etc.) so imports and deps match the project.

Typical pattern:

```bash
uv run python - <<'PY'
import httpx
from your_module import parse_index, parse_detail

html = httpx.get('https://site/index').text
items = parse_index(html, base_url='https://site/index')
print(len(items), items[:5])
PY
```

Then test representative pages and print:
- record counts
- first few parsed records
- suspicious rows

### 4. Sweep broadly across the live corpus

Do not rely on one or two sample pages.

Run the parser across all discovered pages and measure:
- pages with zero records
- pages that throw exceptions
- records missing supposedly-required fields
- suspicious key patterns
- outlier record counts

Important checks:
- zero-record pages
- missing container pages (`#tree` absent)
- rows whose text begins with ranges like `X through Y`
- rows with reserved/repealed/invalid/expired statuses
- alphanumeric chapter/section keys

Summarize with metrics such as:
- total discovered pages
- total parse errors
- zero-record pages
- min/max record counts
- sample outliers

### 5. Inspect structural exceptions manually

For any zero-record or outlier pages, inspect the live HTML shape directly.

Example questions:
- Is this actually a non-active chapter page?
- Is it a transfer table or note page?
- Does it omit the standard container?
- Does it contain text-only rows instead of links?

This distinguishes:
- acceptable structural exceptions
- genuine parser misses

### 6. Look for silent mismatches, not just failures

The most important class of bug is often silent misparse.

Example pattern to watch for:
- live row says `45-205 through 45-214 Repealed.`
- parser silently emits `45-205`

That is not a crash, but it is still wrong.

Search for these by scanning row text patterns on the live site and comparing them to parsed output.

For leading range-like rows, use a stricter pattern so ordinary prose doesn't overcount.

## Useful verification questions

When reporting back, answer these explicitly:
- Are tests synthetic or live-site based?
- Does the index-page href pattern match reality?
- Does the chapter/detail DOM shape match reality?
- Is the identifier text inside the anchor, outside it, or split across nodes?
- Are there structural exception pages the parser skips?
- Are there silent row-shape mismatches like ranges collapsing to a single key?
- Is the implementation directionally correct but insufficiently validated, or fundamentally mismatched?

## Extra checks

### robots.txt
If the worker is intended to crawl production pages, check robots.txt and note any relevant restrictions.

### Environment fidelity
If parser code depends on project packages, use the repo environment (`uv run`, project venv, etc.) rather than system Python.

## Output format

A good final summary should separate:
- What has been tested in-repo
- What was validated live
- What matches
- What does not match
- Whether the code is safe to trust as-is

## Findings from Kansas Revisor validation

Real-site findings worth remembering:
- The Kansas Statutes index page uses chapter links like `/statutes/ksa_ch45.html` and `/statutes/ksa_ch16a.html`.
- On chapter pages, the statute number is plain text in the `li`; the catchline/title is inside the anchor.
- The common article tree is under `#tree` with `#tree > li > ul > li` rows.
- Some chapter pages are structurally different and may have no `#tree` at all.
- For Kansas Revisor specifically, chapters 62, 63, and 67 currently behave like intentional stub/transfer-note pages and can reasonably yield zero parsed records.
- The live site contains many leading range rows like `45-205 through 45-214 Repealed.`; a parser that grabs only the first statute-looking token will silently misrepresent those rows.
- When the desired semantics are to represent each statute individually, range rows should be expanded into one record per statute and each record should inherit the shared anchor text/catchline and shared URL.
- This expansion should cover both plain numeric ranges like `45-205 through 45-214` and letter-suffix ranges like `2-124a through 2-124d`.
- Kansas keys on the live site are broader than simple `chapter-number` forms. Real examples include comma-numbered sections like `79-32,120`, suffix variants like `79-32,121a`, and alphanumeric section bodies like `13-13c06`.
- Comma-separated multi-key rows can appear, e.g. `13-13c06, 13-13c07 Repealed.`. Those should parse as multiple statute keys sharing one catchline and one URL.
- Be careful not to confuse internal numeric commas inside a single key (`79-32,120`) with comma-plus-space separators between multiple full keys (`13-13c06, 13-13c07`).
- Before changing parser behavior, add a regression test with live-site-shaped HTML, verify it fails, then patch the parser and rerun both the targeted test file and a live-site spot check.
- A very effective reusable strategy is to add a non-DB live audit command that scans all raw `#tree > li > ul > li` rows, classifies each row (`single`, `comma_list`, `range`, `unsupported`, `no_anchor`), and prints unsupported examples. This is much better for surfacing missed formats than comparing total emitted records to total raw rows.
- For the Kansas Revisor worker, a practical CLI pattern is an `audit ks-reference-shapes` command that does not write to the database and can be rerun after every parser change.
- The audit should compare parser-emitted keys against raw row shapes and aim for `unsupported rows: 0` on the live site, while still allowing intentional structural exceptions such as chapters with no `#tree`.
- Additional real Kansas Revisor patterns that needed support:
  - embedded-alpha ranges like `12-6a21 through 12-6a25`
  - subheading-prefixed rows where a `<p class="p_art_part_subheading">...` precedes the statute key
  - space-separated multi-key rows like `82a-806 82a-807 Transferred.`
  - malformed trailing-descriptor rows like `23-4,102 through 23-4,124. Reserved` with the visible anchor text still carrying the operative state
  - inline markup inside a key, e.g. `32-104<i>l</i>, 32-104m`
  - occasional cross-chapter live anomalies like `72-5375 through 75-5377 Transferred.` where a narrow fallback-to-current-chapter heuristic may be justified if the page/chapter context strongly indicates a site typo.

## Pitfalls

- Passing unit tests on synthetic HTML does not prove live-site correctness.
- Accessibility snapshots may hide nested content; inspect the DOM directly with JS.
- A broad text search for `through` or `to` will overcount because those words also appear in prose titles. Restrict checks to leading citation-range patterns.
- Zero-record pages are not automatically bugs; confirm whether they are structurally special/non-active pages.
- Silent misparses are more dangerous than exceptions because they can look superficially correct.
