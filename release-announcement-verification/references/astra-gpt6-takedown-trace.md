# Trace: OpenAI GPT-6 Astra takedown (2026-09-03)

Full retrieval trace for the debut session. All timestamps UTC.

## Context

- User saw Twitter/HN chatter: "OpenAI posted a new blog post today but took
  it down within 30 minutes." Conflicting framing in press ("launched") vs
  the missing official post.
- Goal: did the official post exist, how long was it live, what did it say,
  and was the "released" framing premature?

## What worked, in order

### 1. HN Algolia - find the official-URL submissions

`search_by_date?query=Astra&tags=story&numericFilters=created_at_i>...` then
`items/{STORY_ID}` for comment trees.

Key story: 49554643 "GPT-6 Astra" -> `openai.com/index/gpt-6-astra/`,
created 18:41:05Z, 64 points, NOT deleted. Comments:
- "Dead link for me" / "That was a quick pull out." / "I saw it"
- "someone screenshot?"
- Pricing leak: "**$10 per million input tokens and $50 per million output
  tokens. sol is $4 / $20**"
- Trilistan summary: "The launch was scheduled for 11am Pacific time. The
  press embargo broke at 11am, and we saw a flurry of press articles... The
  model has appeared on the ChatGPT API. But the official blog post is not
  out yet after nearly an hour. Apparently the article was posted then
  quickly taken down, hence there are snippets of info."
- ealready_value: "I did catch it live when this post came up, but is now
  once again a 404 and this post is flagged."

Second submission 49555021 -> `openai.com/gpt-6-astra/` (no `/index/`),
created 19:03:30Z, also 404s ("404?" comment) - shows BOTH URL variants
were dead.

Comment 49554842 (independent witness): "the main blog post
[openai.com/index/gpt-6-astra/] showed up for me once, is subsequently
404ing again."

### 2. Wayback CDX - pin the live->404 window

`cdx/search/cdx?url=openai.com/index/gpt-6-astra&output=json&from=20260901&to=20260903`:

```
20260903182810  204
20260903183604  204
20260903183841  204
20260903185926  404
```

`openai.com/gpt-6-astra` (no /index/): only `20260903191318 204`.

Read: page reachable (though with 204 no-body captures) at 18:28-18:38 UTC,
confirmed 404 by 18:59 UTC. Pulled within ~30-60 min of the 18:01 press
embargo lift.

### 3. Wayback replay expectations

Attempts to replay the 204 captures (`web/20260903183841/...`) return 404 -
the capture stored no body. Not a tool failure; evidence lives in CDX
metadata alone. `available` API found `status: 204, available: true` but
replay still 404s.

### 4. Corroborating coverage

- Axios "Welcome to the AGI era" 18:01:56Z (embargo break), Verge, WIRED,
  Reuters, TheNewStack all ~18:12-18:28Z -> the release was real, press
  embargo lifted at 11:00 PT as scheduled.
- r/singularity: "GPT-6-ASTRA has been staged on the OpenAI API" (model ID
  visible in API listing).
- Chinese dev forum (linux.do + locdd.com mirror): "OpenAI官方 GPT Astra
  帖子发完貌似秒删" = "appears deleted seconds after posting" - independent
  corroboration from a non-Western source.
- Ask HN "Why were OpenAI, Claude, and Grok simultaneously down?" - top
  answer: "Astra is being released today. Probably not a coincidence."

## Outcome

- Post existed, live < 60 min, pulled between 18:38 and 18:59 UTC.
- "Released" headlines were NOT premature: OpenAI confirmed staged rollout
  (Daybreak partners day 1; ChatGPT Plus/Pro/Business/Enterprise + API + AWS
  "in coming days"; advanced cyber via Daybreak Blue only).
- Why pulled: ranked hypotheses - embargo broke early at 11:00 PT while the
  org's switch wasn't flipped, platform outage at the same time, and/or
  post-content fixes. Staged rollout is the stated plan.

## Reusable API snippets

```python
import json, urllib.request, urllib.parse, time
def hn(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

q = urllib.parse.urlencode({
    "query": "gpt-6-astra", "tags": "story",
    "numericFilters": f"created_at_i>{int(time.time())-48*3600}"})
stories = hn("https://hn.algolia.com/api/v1/search?" + q)["hits"]
tree = hn(f"https://hn.algolia.com/api/v1/items/{stories[0]['objectID']}")
```

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url=openai.com/index/gpt-6-astra&output=json&from=20260901&to=20260903"
```