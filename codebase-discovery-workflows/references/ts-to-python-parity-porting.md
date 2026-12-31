# TS → Python Byte-Parity Porting (golden differential method)

Proven on a TS→Python Discord bot port (Aug 2026): porting pure-logic
modules from a TypeScript implementation to Python with byte-identical output
against Node's WHATWG URL behavior.

## When to use
Porting any module whose behavior is a pure function (string→string,
input→output) from TS/Node to Python, where implementation-defined
normalization (URL semantics, serialization) must be preserved exactly.
This is the executable half of a cross-codebase portability audit: the
audit decides WHAT transfers; this method VERIFIES the transfer byte-for-byte.

## The method: golden differential parity
1. Build a corpus of inputs: existing TS test fixtures + edge cases + the
   bug-fix regression class (cases that motivated recent fixes).
2. A dumper script lives in the SOURCE repo, runs the reference
   implementation over the corpus, and writes `tests/goldens.json` into the
   PORT repo. Record the source commit hash inside the goldens file.
3. `test_parity.py` in the port asserts byte-identical output for every
   entry. Goldens are committed, so CI never needs a Node runtime.
4. Loop: port → run parity → fix → repeat until **0 divergences**. The
   reference implementation is the oracle; hand-written ported tests are
   secondary, not the primary verification.
5. Regenerate goldens deliberately when reference behavior changes (e.g.
   upstream data updates), then re-run the port's parity suite.

## The trap: yarl is NOT byte-raw
yarl normalizes aggressively, even through its "raw" accessors:
- `%7e` → `~` (RFC 3986 unreserved decode), space in query → `+`,
  dot segments resolved, host lowercased + IDNA'd, default ports dropped.
Node's URL preserves existing `%XX` case verbatim and keeps the raw query
text unless `searchParams` is mutated.

For byte parity: do NOT use yarl's `str()` or raw accessors for output.
Write a WHATWG-lite parse/serialize layer over the ORIGINAL input string
(split scheme://authority/path?query#fragment yourself), and use yarl only
for validity/acceptance checks (or not at all). The parity corpus decides
any residual questions empirically.

## Empirically pinned WHATWG (Node URL) behaviors
| Case | Node output |
|---|---|
| No deletion → query preserved raw; parse-time encoding only | `?q=café` → `?q=caf%C3%A9`; `?x=a b` → `?x=a%20b` (space→%20, NOT `+`) |
| Deletion → whole query rebuilt via URLSearchParams form-urlencode | space→`+`, `;`→`%3B`, `=`→`%3D`, `%`→`%25`, non-ASCII→uppercase %XX per byte |
| Existing `%XX` case preserved verbatim | `%7e` stays lowercase; `%C3%BC` stays uppercase |
| Non-ASCII in path/query/fragment → uppercase %XX at parse | `café` → `caf%C3%A9` |
| Host: lowercase + IDNA (punycode) | `MÜNCHEN.de` → `xn--mnchen-3ya.de` |
| Default port dropped (http 80, https 443); non-default kept | `:8443` survives |
| Dot segments resolved, incl. `%2e`/`%2E` dot-equivalents | `/a/../b` → `/b` |
| Empty path → `/`; empty query dropped; empty fragment `#` PRESERVED | `https://x` → `https://x/`; `?utm=1#` keeps the `#` |
| Bare query key parses as value `""` | `?utm_source` strips cleanly |
| Existing %XX in path untouched | `%7euser` stays `%7euser` |
| `#frag?x` → `?` inside fragment stays literal | fragment encoding only touches non-ASCII |

## Python gotchas that bit (all real, all fixed via parity failures)
- `"é".isalnum()` is True (Unicode-aware). WHATWG form-urlencode keeps
  ASCII alnum only: `(ch.isascii() and ch.isalnum()) or ch in "*-._"`.
- Iterating `bytes` yields ints: `f"%{b:02X}"` — never `b.hex()` on a byte.
- Percent-encode per UTF-8 byte, not the whole sequence: `%C3%A9`, not
  `%C3A9`.
- mypy: `dict` is invariant — type merge/union params as `Mapping[...]`
  when a function accepts both raw and already-normalized shapes.
- Mirror TS structural typing explicitly: `normalize_raw_rule` must accept
  raw JSON dicts AND normalized dataclasses (isinstance branch); TS gets
  this for free, Python does not.
- Host validation: reject spaces/control chars, but NOT non-ASCII — that
  goes to IDNA encoding, not rejection.

## Bot-shell porting notes (discord.py)
- discord.py 2.7.1 REMOVED `Message.suppress_embeds` → use
  `await msg.edit(suppress=True)` (same PATCH; still requires the Manage
  Messages permission, exactly like TS `suppressEmbeds`).
- Extract the on_message decision into a pure function
  (`content -> reply | None`) so the whole routing is unit-testable without
  a connection. Gate replies on the ported "was anything stripped" flag —
  NEVER on string inequality of normalized-vs-raw URL (that is the bug class
  that echoes visually-identical links back at users).
- Intents: `Intents.default()` + `message_content = True` mirrors
  Guilds + GuildMessages + MessageContent.
- Env config: hard-fail on missing BOT_TOKEN like the TS `throw`, but inside
  a `load_settings(env_mapping)` function so tests inject dicts.

## Verification discipline
- Parent verifies subagent ports by re-reading every file + running scoped
  checks (never trust the summary).
- An adversarial reviewer subagent (read-only, /tmp scripts only) doing LIVE
  differential testing — run the same adversarial inputs through both
  implementations and diff outputs — is high-value before building on the
  ported layer. Severity rubric: BLOCKER = bot-reachable input diverges,
  HIGH = extractor-reachable, MEDIUM = exotic, LOW = theoretical.
