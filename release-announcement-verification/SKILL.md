---
name: release-announcement-verification
description: Verify deleted posts and premature-release rumors.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [research, wayback, hackernews, verification, announcements, breaking-news]
    related_skills: [research-and-monitoring-workflows]
---

# Release Announcement Verification

## When to Use

- Someone claims an org (OpenAI, Anthropic, etc.) posted an announcement and
  pulled or deleted it within minutes.
- A headline says a model/product "released" but the official page is a 404
  or the user can't access it - is the release premature or staged?
- Any "did X actually happen / when exactly" question about a time-sensitive
  web event younger than ~48h.

## First move: SKIP web_search

Breaking-news rumors are too new and niche for web_search (SearXNG-only
backend returns `{"web": []}` for most variants). Do NOT burn turns on query
variants. Go straight to the two archives that retain deleted content.

## 1. Hacker News Algolia API (deleted items stay indexed)

HN users submit the official URL within minutes of publication. Algolia
keeps deleted/flagged stories AND comment threads searchable - a forensic
record with exact timestamps.

```python
import json, urllib.request, urllib.parse, time
def hn(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

# stories for the slug, last 48h
q = urllib.parse.urlencode({
    "query": "SLUG_KEYWORD", "tags": "story",
    "numericFilters": f"created_at_i>{int(time.time())-48*3600}"})
hits = hn("https://hn.algolia.com/api/v1/search_by_date?" + q)["hits"]

# then per story: full comment tree with text
item = hn(f"https://hn.algolia.com/api/v1/items/{STORY_ID}")
```

What the comment tree yields:
- **Witness statements**: "showed up for me once, is subsequently 404ing
  again", "That was a quick pull out" - direct human evidence of the live window.
- **Recovered content**: pricing/benchmark numbers people copied before the pull.
- **Story still present with points** even when flagged/deleted.

## 2. Wayback Machine CDX index (exact timeline via status codes)

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url={FULL_URL}&output=json&from=YYYYMMDD&to=YYYYMMDD"
```

Rows: `timestamp, original, mimetype, statuscode, digest`. The statuscode IS
the timeline:
- `200` = page live at that time.
- `204` = crawler reached URL but got no body - page already down/just yanked.
  A `204` capture will NOT replay (`web/TS/url` returns 404). Expected, not a bug.
- `404` = page confirmed gone at that time.

Example read: `[18:28 204] [18:36 204] [18:38 204] [18:59 404]` = live early,
pulled between 18:38-18:59 UTC. That interval answers "taken down in under N
minutes".

The `archive.org/wayback/available?url=...&timestamp=...` API checks existence
but returns ONE snapshot; use CDX for timelines. CDX may 503 under load -
retry once, then fall back to the `available` API.

## 3. Corroborate and capture

- Search the exact URL slug verbatim for Reddit/forum posts (they often beat
  Western press - e.g. a Chinese dev forum title "发完貌似秒删" = "seems
  deleted right after posting").
- Try BOTH URL variants orgs publish: `/slug/` AND `/index/slug/`.
- If no archive has the body: HN comments + embargoed press articles quote
  the key numbers. Reconstruct from quotations, labeled as reconstructions.

## Deliverable shape

Answer with a timestamped UTC table (evidence, not vibes):
1. embargo/press-lift time -> first archive captures (live) -> first 404 ->
   second URL variant -> current live check.
Each row cites its source (HN item ID, CDX row, archive timestamp). Then give
"why pulled" as RANKED HYPOTHESES - embargo broke early / staged rollout /
outage / content fix - explicitly labeled interpretation, not fact.

## Pitfalls

- Don't conclude "premature/not real" because the official post 404s: press
  embargoes often lift before the org flips the switch. Check press coverage
  timestamps before declaring anything premature.
- Don't claim a launch is fake because search returns nothing - the absence
  of an official post is exactly what the user is asking about.
- Never present a Wayback snapshot as the live page; always date-stamp it.
- Wayback captures with 204 status will 404 on replay - use CDX metadata,
  not replay, as evidence.

## Worked example

2026-09-03 OpenAI GPT-6 Astra: see `references/astra-gpt6-takedown-trace.md`
for the full retrieval trace and the exact API calls that pinned the
live->404 window.