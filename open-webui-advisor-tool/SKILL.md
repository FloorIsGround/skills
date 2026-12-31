---
name: open-webui-advisor-tool
title: open-webui-advisor-tool
author: FloorIsGround
description: "Build an Open WebUI \"Ask Advisor\" tool for small-to-large model delegation."
---

# Open WebUI Advisor Tool

Use this skill when the user wants to create an Open WebUI tool that lets a smaller model call out to a larger/advisor model via an OpenAI-compatible API endpoint (OpenRouter, Together, vLLM, direct OpenAI, etc.).

## Format

Open WebUI tools use a `Tools` class with inner `Valves(BaseModel)` for configurable settings. The docstring at the top serves as metadata:

```python
"""
title: My Tool Name
author: FloorIsGround
version: 0.1.0
description: Brief description of what the tool does.
requirements: requests, pydantic
"""

from pydantic import BaseModel, Field
import json
import requests


class Tools:
    class Valves(BaseModel):
        # Configurable parameters — show up as GUI controls in Open WebUI
        SOME_SETTING: str = Field(default="value", description="...")

    def __init__(self):
        self.valves = self.Valves()

    def my_tool_method(self, param: str) -> str:
        """Tool docstring becomes the description the model sees."""
        ...
```

## Key patterns

### Valves (config)
- Type-annotated fields on `Valves(BaseModel)` auto-generate UI controls.
- Types: `str`, `int`, `float`, `bool`.
- `default` and `description` are rendered in the settings panel.

### Tool methods
- Any public method on `Tools` becomes a callable tool.
- The method's docstring is what the model sees as the tool description + parameter docs.
- Parameters must have type annotations.
- Return `str` — it goes back into the conversation.

### Error handling pattern
Graceful errors that the small model can act on:

```python
try:
    resp = requests.post(url, headers=headers, json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()
except requests.exceptions.Timeout:
    return "[Advisor: Request timed out. ...]"
except requests.exceptions.HTTPError:
    return f"[Advisor: HTTP {resp.status_code}. {resp.text[:500]}]"
except Exception as e:
    return f"[Advisor: {type(e).__name__}: {e}]"
```

### Docstring strategy (critical for model behaviour)

The docstring on both the file header AND the method is what the model reads to decide how to use the tool. Be explicit about:

- **GOOD USES vs BAD USES** — the model responds well to concrete examples of each
- **"Pick one per call"** — prevents the model from dumping the whole conversation into one massive query
- **"Surgical, not offloaded"** — the model should DO most of the work, just get second opinions on specific pieces
- **"Incorporate, don't forward"** — the model should integrate the advice, not wrap it in "the advisor said..."

If you see the model offloading entire tasks to the advisor, the docstrings need to be more prescriptive. Example:

```python
GOOD USES (call one at a time):
- "Review this code I drafted: <paste code>" — sanity check a specific block. MUST include the actual code, not a description.
- "Write a short snippet for: <task>" — get a focused code sample to embed
- "Best approach for <subtask>?" — research a design choice, then build it
- "Check this: <claim/code>" — fact-check or debug something specific

BAD USES:
- Asking the advisor to generate the entire answer
- Vague broad questions instead of specific ones
- Multiple calls to avoid doing the work yourself
- Describing code conceptually instead of pasting it (the advisor can't see conversation history)
```

### Advisor tool structure
- `ADVISOR_BASE_URL` + `ADVISOR_API_KEY` + `ADVISOR_MODEL` for connection.
- `ADVISOR_SYSTEM_PROMPT`, `ADVISOR_MAX_TOKENS`, `ADVISOR_TEMPERATURE` for behaviour.
- `ADVISOR_MAX_SNIPPET_CHARS` to cap context length.
- `ADVISOR_EXTRA_HEADERS` for provider-specific headers (OpenRouter attribution, etc.).
- Override params on the method: `model_override`, `max_tokens_override`, `temperature_override`.

## Delivering to the user
- The file lives on the local machine; give the absolute path.
- Paste to paste.rs for clean delivery: `curl -s --data-binary @/path/to/file https://paste.rs/`

## paste.rs safety info
- **Author:** Sergio Benitez (Rocket web framework creator, serde maintainer, well-known Rust community figure)
- **Source:** Fully open-source under AGPL-3.0 at https://github.com/SergioBenitez/rktpb
- **Storage:** Files go on the filesystem, auto-deleted after 30 days (reap interval 5 min)
- **No accounts, no tracking, no JS** — just raw text served from a minimalist Rocket app
- **Limits:** 384 KiB max per paste
- **Verdict:** Trustworthy for non-sensitive code snippets. The author is a major open-source figure, the code is auditable, and the service has been running for years. Still — don't post secrets, passwords, or API keys anywhere on the public internet.
