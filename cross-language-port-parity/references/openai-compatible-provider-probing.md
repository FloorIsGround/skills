# Probing an OpenAI-Compatible Provider Before Porting the LLM Client

Why: TS SDK (openai v6) and Python SDK (openai 1.x) differ in shape, and
custom providers (third-party OpenAI-compatible gateways) expose provider-specific
fields (`reasoning_effort`, `capture_reasoning`) that the TS client passes as
plain request options while the Python SDK needs `extra_body=`. Probe first,
write `llm.py` second.

## Probe procedure

Run a MINIMAL non-streaming `chat.completions.create` twice — once with the
suspicious fields in `extra_body`, once as baseline — and compare. Never
print the API key.

```python
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv("/absolute/path/to/repo/.env")  # NOT Path(__file__) if script lives in /tmp
client = OpenAI(api_key=os.environ["PROVIDER_API_KEY"], base_url="https://api.example.com/v1")

def probe(label: str, extra: dict | None) -> None:
    kwargs = {"model": model, "messages": [{"role": "user", "content": "Reply with exactly: pong"}], "max_tokens": 8}
    if extra:
        kwargs["extra_body"] = extra
    resp = client.chat.completions.create(**kwargs)
    msg = resp.choices[0].message
    print(label, resp.usage, msg.content, hasattr(msg, "reasoning_content"))
```

Read the results:
- **Accepted without error** → the SDK + `extra_body` path works; no raw-httpx
  fallback needed.
- **Token delta** — compare `reasoning_tokens` / `completion_tokens` with vs
  without `extra_body`. A big drop (e.g. 190 → 10) proves the knob is
  genuinely honored, not silently ignored.
- **`message.reasoning_content`** (or `.reasoning`) populated → that's the
  "capture reasoning" output channel for the port.

## Provider pitfalls

- `load_dotenv` with `Path(__file__).parent` breaks when the probe script is
  in `/tmp` (resolves to `/`) — pass the repo `.env` path explicitly.
- Never echo the key; print only model/finish/usage/field-presence.
- Keep the probe script OUT of both repos (throwaway in /tmp).

## Example gateway specifics (verified openai 1.109.1)

- `base_url = "https://api.example.com/v1"`, key `PROVIDER_API_KEY`, model `PROVIDER_MODEL`
  (default `kimi-k2.7-code`) from `.env`.
- `extra_body={"reasoning_effort": "low", "capture_reasoning": False}` is
  ACCEPTED and effective: reasoning_tokens dropped 190 → 10 vs baseline.
- Reasoning output is exposed as `message.reasoning_content` — the
  `CAPTURE_REASONING=true` path reads it from there.
- Usage object includes cost fields (`cost`, `prompt_cost`, `completion_cost`)
  and `reasoning_tokens` — useful for budget telemetry.
