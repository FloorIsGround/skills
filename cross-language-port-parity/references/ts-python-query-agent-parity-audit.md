# TS→Python Port Parity Audit: query-agent (2026-08 session)

Worked example of a parity audit on an ALREADY-PORTED subsystem (the
query-agent of a Discord bot, TS → Python). The port was
"done" and test-green, but a feature request ("give the LLM usernames in
context") exposed that the Python port had silently regressed from the TS
reference. The user then explicitly asked to close parity gaps, which turned
into a full diff-audit of every query-agent module against
`<source-repo>/src/query-agent/*.ts`.

## The audit method that worked

1. **Find the reference repo.** The port's sibling dir (`<source-repo>`)
   held the TS source + `dist/` build + tests. `src/` is the oracle; `dist/`
   is the compiled truth when `src` is missing.
2. **Diff module-by-module, both directions.** For each Python module, read
   the TS original and check: (a) missing exported functions, (b) missing
   call-sites of functions that DO exist, (c) behavior drift in shared
   functions. The biggest gaps were (b) and (c), NOT missing modules.
3. **Grep the reference for every call-site of a feature's exported
   functions.** The TS handler calls `selectDiscordImages`, `getExplicitMentionPolicy`,
   `sendLongSafe`, `startTyping`; the Python handler called none of them even
   though `vision.py` and `discord_output.py` were fully ported modules.
   "Module exists, no call-site" = silently disabled feature.
4. **Check slash-command surface.** TS had one `/agent` command with 9
   subcommands (allow/remove/promote/demote/list/reset/usage/usage-user/
   usage-all). Python had separate `agent-*` commands and was MISSING
   promote/demote/list/reset entirely. Auth functions (`promote_user`,
   `demote_user`, `list_users`, `list_admins`) were ported but never wired.
5. **Verify prompt parity as a string.** `build_system_prompt` is a pure
   function: compare its output line-by-line against the TS `buildSystemPrompt`
   array. The Python port had dropped the persona block (creator, meme style,
   no-emoji/no-markdown rules). Fix = reproduce the exact strings; satisfy
   ruff E501 by joining adjacent string literals in parens (byte-identical
   output, lint-clean).
6. **Re-run the WHOLE gate after each fix** (`uv run pytest`, `uv run mypy
   src/`, `uv run ruff check src/ tests/`). The project standard is mypy on
   `src/` only (tests/ trips a pre-existing dual-module-name error).

## Gaps found and fixed

| Module | Gap | Fix |
|---|---|---|
| `context.py` | Format regressed to `[author_id] content`; TS emits `[<t:ts:T>] Name: content`; truncation kept HEAD, TS keeps TAIL | Restored `[<t:{int(ts_ms/1000)}:T>] {display_name}: {content}` + tail-truncation with `[Earlier Discord context truncated]` prefix |
| `prompt.py` | Persona block dropped | Byte-identical TS persona strings |
| `discord_output.py` | `get_explicit_mention_policy`, `safe_reply`, `safe_channel_send`, `send_long_safe` missing | Ported all four (mention allowlist from resolved mentions only; chunked sends with `(continued X/N)` headers) |
| `handler.py` | No mention policy, no vision images, `msg.reply(text[:2000])` truncation, no 429/500 error messages, missing slash commands | Wired all; added `agent-promote/demote/list/reset`; TS-style error handling with request refs |
| `vision.py` | Protocol used discord.js names `contentType`/`name`; discord.py uses `content_type`/`filename` | Fixed Protocol + usage + test fakes |

## Key traps (generalize beyond this repo)

### Structural Protocol hides target-lib attribute drift
`class Attachment(Protocol): contentType: str` type-checks fine (my tests
used fake attachments with the same name), but real discord.py attachments
have `content_type`. The bug only fires when the handler finally passes real
objects. This is why "module ported but never called" is a red flag.
Introspection: `dir(discord.Attachment)` → `['content_type', 'filename',
'size', 'url', ...]` — no `name`, no `contentType`.

### LLM context attribution
The reference formats context lines so the model can quote who said what:
`[<t:1700000000:T>] Alice: hello there`. A port that drops names makes the
model unable to reference speakers. Timestamp tags (`<t:{s}:T>`) render as
local time in Discord clients — they're the idiomatic way to carry time.

### System prompt is parity surface
`build_system_prompt` output must match the TS array exactly — the persona
lines carry the bot's actual behavior (meme style, no emojis, no markdown).
When a port "simplifies" the persona, the bot behaves differently in
production while all tests stay green (tests rarely assert full prompt text).
Add a test asserting the persona strings are present.

### Mention policy port (security surface)
TS `getExplicitMentionPolicy` intersects raw `<@id>` regex matches with
Discord's RESOLVED mentions so text that merely LOOKS like a mention can't
expand the ping allowlist. Port must keep that intersection, exclude the
bot's own id, and pass the resulting `AllowedMentions(users=[...])` into the
reply. This is a security-relevant surface — review it like the SSRF guard.

### Per-request scoped tools (extension beyond parity)
Adding a `discord_lookup` tool (Python-only extension, no TS equivalent)
needs per-request scope: a module-level dict set by the handler before the
LLM loop (`set_lookup_scope(channel, privacy_mode, initiating_user_id,
bot_user_id)`), cleared after, and the handler must apply `filter_context_by_author`
in strict privacy mode so bystander names never reach untrusted providers.

## Verification numbers
- 410 tests before → 418 after (8 new: context format, discord_lookup,
  prompt persona, mention policy, chunked sends)
- mypy strict: clean on 32 source files
- ruff: clean
- Full gate: `uv run pytest && uv run mypy src/ && uv run ruff check src/ tests/`