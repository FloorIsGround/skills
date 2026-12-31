---
name: cross-language-port-parity
description: Use when porting across languages for byte-identical output.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [porting, parity, golden-tests, whatwg, url, cross-language, migration]
    related_skills: [codebase-discovery-workflows]
---

# Cross-Language Port with Golden-Oracle Parity

Use when porting a module/service from a reference implementation (TS, JS,
another codebase) and the port must behave IDENTICALLY — especially
byte-identical string output (URLs, serialization, hashing). Proven on a
TS→Python Discord-bot port whose sanitizer must match Node's WHATWG `URL`
byte-for-byte (135 → 207 tests, 0 divergences after two parity rounds).

## Method

1. **Pin the reference.** Record the exact commit of the source-of-truth
   implementation. Goldens are generated from that commit; the parity suite
   asserts provenance (a `source_commit` field) so a stale corpus is caught.
   Source the commit from the reference *file* (`git log -1 --format=%h --
   path/to/file`) rather than `HEAD`, so dumper-only commits don't rewrite
   provenance.
2. **Golden dumper (lives in the REFERENCE repo).** A script that loads the
   reference's own data/config, runs the reference implementation over a
   curated corpus, and writes `goldens.json` (input → output pairs) into the
   port repo. Capture result *shape*, not just strings — e.g.
   `{url, stripped}` for a sanitizer that must distinguish "string changed by
   normalization" from "actually removed something". Write goldens with
   `JSON.stringify` (see the Node redaction trap below).
3. **Parity tests (in the PORT repo).** Parametrized pytest over `goldens.json`
   asserting byte-identical output (and identical booleans). Committed goldens
   mean CI never needs the reference runtime.
4. **Iteration loop.** Port a module → run parity → fix divergences → repeat
   until 0. The corpus is the oracle; do not hand-wave divergences as "close
   enough" — fix the port, or consciously document the divergence as
   unreachable-by-design (e.g. non-http(s) schemes a bot's extractor regex can
   never produce). TRANSCRIBE QUIRKS VERBATIM: dead branches, identical
   if/else branches, and throw-vs-null inconsistencies in the reference are
   spec (e.g. an IPv6 parser computing `isMapped` then running IDENTICAL
   code in both branches). Preserve them with a comment — "simplifying" during
   a port can change behavior the tests don't cover.
5. **Corpus expansion.** Every confirmed-parity adversarial input gets folded
   into the dumper corpus (dedupe with `new Set(...)`) so fixes are locked in
   permanently. Regenerate goldens + rerun parity after any reference behavior
   change (e.g. auto-updated data lists).
6. **Oracle handoff (self-oracle).** Once parity is proven and the reference
   gets archived, goldens must be regenerated from the PORT implementation.
   Do it safely: FIRST migrate the corpus (the input list) into the port repo
   (e.g. `tests/golden-corpus.json`, ported 1:1 from the reference dumper) so
   regeneration is self-contained once the reference repo is dead. Then
   dry-run regeneration to a temp path, byte-compare the output arrays against
   the committed goldens (must be IDENTICAL), and only then switch provenance
   (`source_commit` becomes the port's HEAD). LOOSEN the provenance assertion
   in the parity test at the same time: an exact `source_commit == "<commit>"`
   pin becomes a change-detector that fails on every legitimate regeneration —
   switch to a format check (7–40 hex chars) and let the committed file + git
   history carry provenance. The frozen reference-derived goldens remain in
   git history as the independent audit trail; a bad regeneration is a
   reviewable diff and revertible via `git checkout -- tests/goldens.json`.
7. **Layer order.** Pure logic first (with parity), then the framework shell
   built around a *pure decision function* (framework-free, unit-testable —
   e.g. `plan_reply(content) -> str | None` instead of testing the Discord
   event handler), then IO/agentic layers at marked hook points. Port tests
   1:1 alongside each module — the reference test files are the executable
   spec, and porting the assertions is cheaper than re-deriving them.
   For the LLM layer, probe the OpenAI-compatible endpoint BEFORE writing
   the client (SDK version gaps + custom provider fields) — see
   `references/openai-compatible-provider-probing.md`.

### Auto-updating data makes goldens stale by design
When port behavior depends on externally-updated data (strip lists,
blocklists, allowlists), the goldens encode that data's behavior — a data
update legitimately changes outputs, so the parity suite becomes the drift
TRIPWIRE, not a bug. Ship an updater that: fetches upstream → sha256-diffs
against the vendored copy → atomically replaces on change (temp file +
`os.replace`) → REGENERATES goldens → runs the quality gate → only then
restarts the service. Fail-safe: if the gate fails after a data change, roll
the data files back from git and do NOT restart — bad data can never go
live. Never touch user-local custom data files (e.g. a `*Custom*` variant).
The updater's FIRST live run is a free end-to-end test of the whole
pipeline — it will very likely find real upstream drift (it did: Mozilla
had added a param to the LGPL list).

## Pitfalls (hard-won)

### Library "raw" accessors are not byte-raw
yarl (and other URL libs) NORMALIZE during parse even in `raw_path` /
`raw_query_string`: `%7e` → `~`, space → `+`, unreserved percent-decoding.
For byte-exact parity against Node's WHATWG URL, parse the raw input string
yourself (own parser) and use the library only as a validity gate (if at all).

### WHATWG URL behaviors to emulate (Node `URL` reference)
- Trailing `/` added for empty path on http(s): `https://x` → `https://x/`
- Host: lowercase + IDNA punycode (`münchen.de` → `xn--mnchen-3ya.de`);
  percent-decode %XX then validate domain (`%61.com` → `a.com`;
  `a.com%2Fx` → invalid). Non-ASCII hosts are valid, NOT rejected.
- Default ports dropped (443/80); empty port (trailing `:`) is VALID and
  means no port; double port (`a.com:443:`) invalid; port digits ASCII-only.
- Dot-segment resolution incl. `%2e`/`%2E` dot-equivalents — AND preserve the
  leading slash when popping the empty first segment (`/%2e%2e/b` → `/b`,
  not `b`; this bug produced `a.comb`).
- Backslash = path separator for special schemes: `https://a.com\b` → `a.com/b`
  (bot-reachable — extractor regexes usually allow `\`).
- Query: RAW preserved when untouched (space → `%20`); on any deletion,
  re-serialize ALL remaining pairs form-urlencoded (space → `+`, `;` → `%3B`,
  `=` → `%3D`, alnum + `*-._` kept).
- Existing `%XX` case preserved verbatim; new encodings uppercase hex, one
  `%XX` per UTF-8 byte.
- Component percent-encode sets differ (path/query/fragment/userinfo);
  userinfo set includes `@ / : ? # [ ] \ ^ |`.
- Empty-but-present fragment keeps `#`; empty query drops `?`.
- Leading/trailing C0-control-or-space (U+0000–U+0020, U+007F) trimmed before
  parse.
- IPv6: no zone ids (`%` rejected — WHATWG has none); canonical compression
  (`[0:0:0:0:0:0:0:1]` → `[::1]`, IPv4-mapped → hex form). Python:
  `ipaddress.IPv6Address(...).compressed`.

### Python traps
- `str.isalnum()` / `str.isdigit()` are Unicode-aware (`"é".isalnum()` is
  True!) — ASCII contexts need `ch.isascii() and ch.isalnum()` and
  `raw.isascii() and raw.isdigit()`.
- Iterating `bytes` yields ints — `"%s" % b.hex()` fails; use
  `f"%{b:02X}"` per byte.
- JS `parseInt` PARTIAL-PARSES and never throws: `parseInt("93.184.216.3", 16)`
  is `0x93` (leading hex digits), `parseInt("zz", 16)` is NaN. Python `int()`
  is strict and raises. Port parseInt-semantics with a leading-char regex
  (`re.match(r"[0-9a-fA-F]+", s)`) returning None for NaN, and preserve the
  reference's throw-vs-return-null inconsistency per branch (a "throw" branch
  is only reachable when NO leading digits parse). This bit the SSRF-guard
  port: `validateUrl` runs `isPrivateIPv6()` over plain IPv4s, which hit the
  IPv4-embedded parse path and raised where TS returned a bogus value.
- mypy strict + dual-shape inputs (raw JSON dict vs normalized dataclass,
  which TS structural types accept interchangeably): use `Mapping` in
  signatures (covariant), not `dict` (invariant), and make normalizers accept
  both shapes.
- Structural typing with Protocols: `list[Fake]` is NOT assignable to
  `list[Protocol]` — `list` is invariant. Accept `Iterable[Protocol]`
  (covariant) or make the function generic over the Protocol; the same
  invariance bites `dict` → use `Mapping`.
- Framework API drift: verify the target-framework API by introspection before
  porting (e.g. discord.py 2.7 removed `Message.suppress_embeds()`; the
  equivalent is `Message.edit(suppress=True)` — same PATCH, same Manage
  Messages permission). Also: TS `parse: []` allowed-mentions maps to
  discord.py `AllowedMentions(everyone=False, users=[], replied_user=True)`
  (no `parse=` kwarg exists); `Thread` is already a `Messageable`, so
  isinstance guards on it are dead code (mypy `unreachable`).
- mypy loop-variable reuse across scopes: reusing one name as `str` then `int`
  in sibling loops infers the wrong type — rename. typeshed types
  `getaddrinfo` sockaddrs loosely; `str(info[4][0])` with a comment. And
  `asyncio.getaddrinfo` is not a known attribute to pyright — use
  `asyncio.get_running_loop().getaddrinfo(...)`.
- Protocol members: declaring plain attrs (`ok: bool`) in a Protocol rejects
  read-only `@property` implementations (invariance) — declare them as
  `@property` in the Protocol too. `pytest.raises(Exception)` trips ruff B017 —
  assert the specific exception (e.g. the ported timeout sentinel), don't
  port `rejects.toThrow()` blindly as a bare Exception.
- **Target-library attribute names differ from the source library — and a
  structural Protocol hides it until the call-site is wired.** discord.js
  `Attachment.contentType` / `.name` are `content_type` / `filename` in
  discord.py; a Protocol declared with the SOURCE names passes mypy fine, then
  real objects raise AttributeError at runtime the first time the handler
  actually passes them through. The mismatch stays invisible while the module
  is ported but never called (the exact situation before a handler-wiring
  round). When porting code that touches library objects (attachments,
  messages, members): introspect the target class (`dir(Class)` / `hasattr`)
  and declare the Protocol with the TARGET's names, update test fakes to the
  same names, and treat "module exists but has no call-site" as a red flag for
  exactly this bug class.
- **LLM-facing context strings are parity surface too.** Reference context
  formatters emit `[<t:{unix_secs}:T>] DisplayName: content` per message (a
  Discord timestamp tag + author display name) so the model can attribute
  quotes; a port that emits bare author IDs loses attribution. Also copy the
  reference's truncation DIRECTION: TS `formatMessages` keeps the TAIL (most
  recent) with an `[Earlier Discord context truncated]` prefix when over
  budget — ports commonly keep the head instead.
- **Port the catch-all.** TS service handlers wrap EVERY error
  (`catch (err) { return "Fetch error: ${msg}" }`). Narrowing to your own
  exception types lets raw errors (network, `RuntimeError`) escape the handler
  where TS would have stringified them. Mirror the broad `except Exception`
  with `# noqa: BLE001` and the exact message prefix — and keep an INNER
  narrow catch where the TS has one (e.g. body-read errors → `Error: …`
  while transport errors → `Fetch error: …`).

### Library acceptance differs from Node (`new URL`)
yarl accepts scheme-less / relative URLs (`URL("not a url")` → scheme `""`)
that Node's `new URL()` (no base) THROWS on. Sibling case: `URL("http://")`
also CONSTRUCTS with `host=None` where Node throws. For parity, treat an empty
scheme as `Invalid URL` BEFORE the protocol check — otherwise a "not a url"
input comes back as `Blocked protocol: :` instead of the reference's
`Invalid URL: ...` — AND guard `if not parsed.host` in any handler that
parses user-supplied URLs (an empty host slips past the scheme check and
fails later with a confusing transport error instead of the reference's
clean `Error: invalid URL: ...`).

### Node console redaction trap (CVE-2025-22150)
Node 22 replaces credential-looking `user:pass@` in URLs with `***` in
console/inspect OUTPUT (`https://***@b.com/x`). Printed output only — the
actual `url.href`/`toString()` is unredacted. It is NOT a parity bug: don't
chase it, write goldens via `JSON.stringify` (no redaction), and verify the
real string with a direct probe. This trap can consume an entire review
subagent's budget.

### Subagent timeout recovery
A review/port subagent can time out after producing valuable partial
artifacts. Before re-running: check the live transcript
(`~/.hermes/cache/delegation/live/<id>/task-*.log`) and /tmp for output files
the subagent wrote (differential result JSONs, probes). The final summary may
be missing but the DATA may be complete — analyze it directly instead of
redoing the work. Also: a batch task can report "status=completed" while
having written NOTHING (a mid-task API failure like Cloudflare 524 on the
model call leaves a plausible summary and zero files). Verify promised file
paths exist with byte sizes before integrating ANY completed claim, then
re-dispatch or port the module yourself. Prefer keeping security-critical
modules (SSRF guards, auth) parent-owned rather than delegating them — the
subtle parity traps live exactly there.

**Escalation rule:** when the same API failure (e.g. Cloudflare 524s on the
model endpoint) has killed 2+ subagent attempts — including "completed"
claims with zero files — STOP re-dispatching and port the module yourself.
The transcripts of flaky runs show subagents burning their entire budget
reading context files and never writing a line; each re-dispatch is a ~7
minute coin flip. Hand-porting the module (or a mid-size one like an SSRF
fetch service + its tests) is faster and the security-critical traps get
direct attention. After ~5 dead runs in one night, the pattern is the
environment, not the brief.

When porting IO services whose TS tests mock globals (`vi.spyOn(globalThis,
"fetch")`), give the port an INJECTABLE module-level transport
(`_transport: TransportFn = _httpx_transport`) plus the validate/guard
function imported into the port's namespace so tests monkeypatch the local
binding — the exact Python analog of stubbing the global. Details of the
httpx SSRF-safe fetch pattern live in
`references/ssrf-safe-fetch-service.md`.

**Auditing an ALREADY-PORTED subsystem for parity gaps** (feature request →
"is the port actually at parity?"): diff module-by-module against the
reference `src/`, grep the reference for every call-site of each feature's
exported functions (module exists but no call-site = silently disabled
feature), compare slash-command surfaces, and treat the system prompt + LLM
context formatter as parity surface (byte-compare pure string builders).
Full worked audit of a Discord query-agent port (context/prompt/
handler/discord-output/vision gaps, discord.py attribute-name Protocol trap,
per-request scoped tool extension): `references/ts-python-query-agent-parity-audit.md`.

## Session-sticky model routing: lock to the conversation, not the user

A model router that keys sticky assignments on `(user, channel)` thrashes
providers when MULTIPLE users share one conversation (a Discord thread): each
participant's message ships the SAME shared history to a DIFFERENT provider,
and privacy mode flips with whoever asked. Fix: pass the serialized
conversation key as a `session_key` so the initiating user locks the model for
the whole session; explicit per-user mappings still win; provider cooldown
still re-picks. Full worked example + tests + generalization:
`references/model-routing-session-lock.md`.

## Verification checklist

- [ ] Goldens pinned to the reference file's commit (provenance asserted in tests)
- [ ] Parity suite green: 0 divergences on the corpus
- [ ] Divergences either fixed or documented as unreachable-by-design
- [ ] Confirmed-parity adversarial inputs folded back into the corpus
- [ ] Ported tests run 1:1 alongside each module
- [ ] Framework shell built around a pure, unit-testable decision function

## References

- `references/golden-parity-harness.md` — golden differential parity harness workflow (corpus design, source dumper, committed goldens, regeneration policy).
- `references/js-value-semantics-parity.md` — JS-to-Python value-semantics traps (`typeof` names, integral number formatting, container truthiness, nullish coalescing, `default: null`).
- `references/model-routing-session-lock.md` — conversation-key sticky model routing to avoid provider thrashing and privacy leaks in shared threads.
- `references/openai-compatible-provider-probing.md` — probing OpenAI-compatible gateways (`extra_body`, reasoning fields, token deltas) before porting the LLM client.
- `references/python-test-layout-pitfalls.md` — hyphenated script filenames and src-layout `conftest.py` import fixes.
- `references/ssrf-safe-fetch-service.md` — injectable transport seam, manual redirect SSRF re-validation, streaming byte caps, and Docker sandbox runner patterns.
- `references/ts-python-framework-porting-bugs.md` — live-boot framework porting bugs (`discord.Thread`, sync `OpenAI` vs `AsyncOpenAI`, dropped init wiring, auth-gate silent drops, regression tests).
- `references/ts-python-query-agent-parity-audit.md` — worked parity audit of an already-ported query-agent subsystem (call-sites, context/prompt parity, mention policy, Protocol attribute drift).
- `references/uv-python-scaffold.md` — standard `uv` + `ruff` + `mypy --strict` + `pytest` project bootstrap and `scripts/check.sh` gate.
