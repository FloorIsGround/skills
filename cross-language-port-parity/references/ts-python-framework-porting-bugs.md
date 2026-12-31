# TS → Python framework & live-boot porting bugs (worked: Discord query agent port)

Session provenance: live smoke-test round on the ported Discord query agent
(discord.js → discord.py, openai TS → openai Python). Three real bugs, all
found ONLY by booting the bot and sending a real message — the unit suite
(385 tests) was fully green. Lesson: framework-shell bugs hide behind green
tests; a live smoke test is the gate, not a luxury.

## 1. discord.py: `Thread` has no `.is_thread()`

TS: `channel.isThread()` exists on discord.js channel objects.

The Python port called `channel.is_thread()` → `AttributeError: 'Thread'
object has no attribute 'is_thread'`. In discord.py, `Thread` does NOT have
`is_thread()`; `TextChannel.is_thread()` exists but returns False for text
channels. The correct check is `isinstance(channel, discord.Thread)`.

Symptom: mention handling crashed inside `on_message`; the bot logged
`Query-agent: unhandled mention error: ...` and never replied. The message
WAS received — always read the running process's log output before assuming
the message never arrived.

Verify quickly: `hasattr(discord.Thread, 'is_thread')` → False; check
`discord.Thread.__mro__` to confirm.

Note: adding `import discord` to a module that was previously pure (for the
isinstance check) is fine — keep it at module top, it does not break the
pure-logic tests.

## 2. openai Python SDK: sync `OpenAI` vs `AsyncOpenAI`

TS openai is async by default (`await client.chat.completions.create(...)`).

Python openai v1.x has BOTH: `openai.OpenAI` (sync) and `openai.AsyncOpenAI`
(async). If you port the `await ...create()` from TS but construct
`openai.OpenAI(...)`, you get:

```
ERROR: object ChatCompletion can't be used in 'await' expression
```

The HTTP call actually succeeds (httpx log shows `200 OK`) — awaiting the
returned ChatCompletion raises TypeError. Fix: construct
`openai.AsyncOpenAI(...)` everywhere the code awaits `.create()`, and update
every type annotation (`openai.OpenAI | None` → `openai.AsyncOpenAI | None`,
function return types, parameter types). mypy --strict catches the annotation
mismatches once the client flips to AsyncOpenAI.

Rule: in a port, if the SOURCE awaits the SDK call, the target MUST use the
async client variant. Sync client + await is a silent runtime landmine that
mocked-client unit tests never catch.

## 3. Dropped init wiring: port init call-sites, not just bodies

TS `initQueryAgent(client)` calls `initLogger(client)` inside it. The Python
port's `init_query_agent` omitted that call entirely. Result: `_enabled`
stayed False → `_get_channel()` returned None → `create_log_thread()` silently
returned None → no log threads ever appeared in Discord. The bot worked
perfectly otherwise (responded, followed threads, routed models).

Symptom tells:
- Startup log LACKS the banner the source prints (e.g. `debug logging enabled
  to channel ...`).
- Per-request logs say "creating log thread..." but nothing appears.

Lesson: when porting an init/registration function, diff its CALL-SITES
against the source (grep the source for `initX(` calls inside the same
function), not just the function bodies. A missing init call compiles, runs,
and passes unit tests — it just silently disables a feature at runtime. Use
the source's startup `console.log` banners as a canary checklist: every banner
the source prints should have a Python equivalent; a missing banner = missing
wiring.

## 4. Typing indicator (discord.py idiom)

`async with msg.channel.typing():` around the request-processing coroutine
keeps "bot is typing..." alive for the whole LLM call (including tool calls).
Wrap the processing body, not the enqueue.

## 5. Feature flow not wired: per-request lifecycle calls missing from the handler

Bug 3 covers a missing INIT call. This is the next layer: the feature's
PER-REQUEST lifecycle calls were never ported into the processing flow.

TS `_processMention` calls, in order:
`createLogThread(...)` → `agentLog("Agent: Request Started", [User, Channel,
In Thread, Request ID, Prompt])` → ... run LLM ... → `closeLogThread(state,
response.text)` (posts ✅ Response embed + archives). Error path: `agentLog(
"Agent: Error", ...)` + `closeLogThread(state, "⚠️ Error: ...")`.

The Python port defined ALL of these in `debug_log.py` but never called them
in `handler.py`'s `_process_mention`. Result, reported by the user:
- Logs landed in the **channel directly**, not in a thread — because
  `agent_log`'s fallback target is the channel when `state.thread is None`.
- Only the **response** was logged, never the request — because
  `create_log_thread` + the "Request Started" `agent_log` call were absent.

Symptom tells:
- Startup banner present (init wired, bug 3 not the issue), but requests post
  to the raw channel instead of a per-request thread.
- Partial logging: response appears, request/start details don't.

Lesson: after init wiring, diff the source's FEATURE FLOW call-sites — grep
the source handler for every call to the feature's exported functions
(`createLogThread|agentLog|closeLogThread`), and mirror each call with its
arguments (including the embed field list) into the port's flow. A function
being defined in the port means nothing; it must be CALLED at the same point
in the flow. The user's report "it logged to the channel, not a thread" is
the fingerprint of exactly this — the thread-creation call is missing and
the fallback target silently takes over.

## 6. "Thread not appearing" = check archive state + starter message (Discord visibility traps)

Two separate Discord visibility traps, both reported by the user as "the
thread isn't appearing in the channel":

**6a. Auto-archive hides threads.** The port copied the TS `closeLogThread`
which calls `setArchived(true)` after posting the response. Threads were
created WITH all their content (verified via REST: `msg_count: 4`, all
embeds present) but archived instantly — so they only showed under "Show
Archived Threads". The user's "not appearing" was actually "archived".
Inspect before assuming a creation failure:
`GET /channels/{id}/threads/archived/public?limit=10` with the bot token
shows thread states + message counts directly.

Note: the TS source ALSO archives — this is a case where the user's
preference (keep threads open) deliberately overrides source parity. When
the user describes the desired behavior, ask whether the source behavior is
actually what they want; don't assume parity is the goal.

**6b. Thread without a starter message is created silently.** discord.py's
`TextChannel.create_thread(name=...)` with no `message=` hits
`POST /channels/{id}/threads` — the thread exists but NO "created thread:
<title>" system message appears in the channel. To get that visible system
message (the behavior the TS version had), send a starter message first and
pass it: `starter = await parent.send(text)` then
`create_thread(name=..., message=starter, ...)` (hits
`POST /channels/{id}/messages/{mid}/threads`). Check the signature:
`inspect.signature(discord.TextChannel.create_thread)` exposes the
`message: Optional[Snowflake]` parameter.

## 7. Debugging techniques that found these (live-boot round)

- **Verify the running process actually has the new code.** After a restart,
  behavior that still matches the OLD code means the old process is alive:
  `ps aux | grep <name>` + `readlink /proc/<pid>/cwd` + check the process
  start time vs your edit time. A `background=true` process kill that
  returns old log tail in its output is expected — the NEW process is a
  separate session.
- **Inspect Discord state via REST, not just logs.** Bot token +
  `curl -H "Authorization: Bot $TOKEN"` against `/channels/{id}` (type=0 =
  text channel, threadable), `/channels/{id}/threads/archived/public`,
  `/channels/{id}/messages/{mid}` (shows embed titles/fields) — this is how
  "threads exist with content but are archived" was proven.
- **Add an env-gated debug logger** (`QUERY_AGENT_DEBUG=1` → `logging.DEBUG`)
  and sprinkle `log.debug` at each bail point of the suspected function
  (`enabled=... channel=... parent=...`) to see exactly where it returns
  None. The 470ms gap between "creating log thread..." and "model routing"
  in INFO logs proved the function RAN and did real work (thread create +
  embed send) rather than bailing early.
- **The channel cache is fine** — `client.get_channel(id)` returns the
  `TextChannel` (verified with a standalone login script); the bug was never
  cache/intents, so don't burn time there.

## 8. Auth-gate silent drop: unauthorized users vanish with zero trace

The query agent gates on `is_authorized(user_id)` BEFORE any logging:

```python
if not is_authorized(str(msg.author.id)):
    return   # no log, no reply, nothing
```

A user (e.g. the owner's alt account) pings the bot → nothing happens, no
log line, no thread, no response. The bot process log shows ONLY the owner's
earlier requests — the alt's message was never even seen by the handler.

Symptom tells:
- User reports "my alt tried to query it but it didn't seem to work".
- Process log has NO entry for the alt's user id at all (not even an error).
- Config file (`query-agent-config.json`) lists only the owner in
  `authorizedUsers` / `adminUsers`.

Fix: log the drop instead of silently returning:
`log.info("Query-agent: ignoring unauthorized user %s (%s) in #%s", ...)`.
Also verify authorization state directly: `cat query-agent-config.json` to
see who's actually authorized before assuming a routing/LLM bug. The slash
command to grant access is `/agent-allow user:<id>` (admin-gated).

Lesson: when "nothing happened" with no error, check GATES before plumbing.
An early `return` on an auth/feature check is the classic zero-trace
silencer — it compiles, runs, and passes unit tests, and drops the message
before any logging. Always log the deny path (at least at INFO).

## 9. Closeout: turn every live-boot bug into a regression test

After the live smoke round fixed bugs 1–8, the user asked: "write up tests
for a lot of these cases we ran into so we can test for them in the future."
The resulting `tests/test_regressions.py` (16 tests, 401 total) maps each
bug to a test so it can never silently return:

| Bug | Test |
|---|---|
| `Thread` has no `is_thread()` | conversation-key accepts a fake Thread (patch `conversation.discord.Thread` to the fake so `isinstance` fires) |
| sync `OpenAI` awaited | `init_llm().get_client()` is `AsyncOpenAI`; provider factory returns `AsyncOpenAI` |
| `init_logger` never wired | `inspect.getsource(handler.init_query_agent)` contains `init_logger(client)` |
| thread created without starter msg | fake parent records `create_thread` kwargs; assert `message is not None` + a send happened |
| thread auto-archived | fake thread records `edit()` calls; assert no `archived=True` |
| response embed wrong | fake thread captures `send()`; assert embed title/description |
| unauthorized silent drop | `caplog` captures the "unauthorized" INFO line |
| secrets leaking into logs | `redact_sensitive` unit tests (API key, secret assignment, Bearer, Discord token) |

Techniques that made the tests work:
- **Fake objects + monkeypatch the module's isinstance targets.** Real
  discord objects are hard to construct; make a `_FakeThread`/`_FakeParent`
  and `monkeypatch.setattr(conversation.discord, "Thread", _FakeThread)` /
  `monkeypatch.setattr(debug_log, "_get_channel", lambda: parent)` so the
  module's `isinstance` checks fire on the fake.
- **`@pytest.mark.asyncio`** for the async functions (`create_log_thread`,
  `close_log_thread`); pytest-asyncio is already in the scaffold.
- **`caplog`** (`logging` capture) to assert the deny-path log line exists.
- **`inspect.getsource`** for wiring assertions when full init is
  impractical (needs real LLM keys).
- **Redaction-layer gotcha (Hermes-specific):** the tool's output redaction
  mangles literal secret-looking strings in source files — `"Bearer <tok>"`
  and `[REDACTED]` in expected values get altered on write. Build such
  strings at runtime (`"Bea" + "rer "`, a `redacted_marker` variable) and
  verify expected values byte-wise (`ascii()`, `.encode()`) when a test
  "looks identical but fails".