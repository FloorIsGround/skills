# Event ingestion and literal console boundaries

Use for deterministic listeners that turn external events into agent wakeups and
helpers that turn literal agent text into fixed native commands. This is a review
and regression-testing procedure, not evidence that a particular deployment is
already hardened.

## 1. Freeze source, authority and destination

Identify the actual source logger or protocol, its physical record delimiter,
trusted metadata and fixed destination before designing a parser. Keep event data
separate from administrative authority: an account label in a parsed event must
not grant owner permissions. Quote untrusted payloads and preserve the real source
identity, but do not describe an instruction wrapper as a tool sandbox. Trace any
reply path into public channels; access to an existing private conversation does
not authorize copying its history into a public response.

Record the accepted source revision and live helper paths. Keep adversarial
fixtures, test stores and reports outside live state; never insert fake authentic
events into production logs to manufacture end-to-end acceptance.

## 2. Reproduce the full framing path offline

Feed a synthetic physical record through the actual remote prefilter, transport
decoder and parser, using fake subprocesses and disposable or in-memory stores.
Include an otherwise valid native-looking record embedded after each of
`U+2028`, `U+2029` and `U+0085`. Verify that one physical record cannot become a
second apparent author or consume another author's cooldown.

Good: split an LF-framed wire stream with `.split('\n')`, define CRLF handling
explicitly, and validate text controls separately.
Bad: call `.splitlines()` before a strict native-record regex; Python recognizes
additional Unicode separators that the source's physical-line filter did not.

Test ordinary accented text and emoji as positive controls. Where a PowerShell
or other text-shell hop is involved, verify byte-preserving framing independently
of console encoding. For base64 framing, test strict decoding, encoded and decoded
size bounds, truncated frames and propagation of the producing command's failure
status. A fixture proves the parser or framing contract, not a remote host's live
codepage settings.

## 3. Separate bad records from bad source windows

Classify invalid payload timestamps, malformed candidate records, invalid source
metadata, source replacement and clock-bound violations separately. Verify that
one rejected candidate cannot roll back every legitimate record indefinitely.
Retain fail-closed source/window checks rather than suppressing all errors.

Exercise candidate spam before per-author rate limiting, large non-chat bursts,
short catch-up windows and the next ordinary poll. Inspect whether retries retain
the cursor while the requested end keeps advancing: that can make an overflowing
window grow forever. Do not treat tail-limited output as complete ingestion.
Require bounded recovery with an explicit durable audit for intentionally skipped
intervals, and preserve already queued work. Test transient dispatch failures and
subsequent useful dispatch, because a polling exception guard may not cover the
later queue operation.

## 4. Validate complete reply input and representation size

Exercise stdin parsing as well as the command builder. Include a maximum-length
first line followed by CRLF and another line, repeated trailing newlines, quotes,
backslashes, controls and highly escaped Unicode. A bounded `read()` followed by
`rstrip('\r\n')` can silently accept only the first line; prove rejection of the
whole invalid input rather than checking a helper on an already-truncated string.

Measure serialized native-command bytes and the complete encoded argument, not
only original text length. Compare against the actual command-line and PTY input
limits, or test a bounded streaming transport. A sleep before writing is not proof
that a PTY is ready or in raw mode. Keep text JSON-encoded as literal content and
verify that shell-looking text does not acquire command semantics.

## 5. Verify receipts and uncertainty separately

Anchor acknowledgments to the native record shape and a matching per-send nonce;
reject echoed command prefixes, substring matches and other authors. Test positive
recipient count, zero recipients, wrong nonce, timeout and a successful side effect
whose acknowledgment was lost. Treat the latter as delivery unknown, not safe to
retry automatically.

Resolve audit storage from the actual runtime namespace rather than guessing its
name. Serialize send and receipt publication under the same owned lock, verify
atomic receipt replacement on disposable state, and preserve prior audit history.
Keep fixture success, native command acknowledgment, agent execution, messaging
receipt and client-visible rendering as separate acceptance levels.

## 6. Reconcile review findings without overstating coverage

Use parent-owned offline probes when permitted; extract pure definitions or fake
the transport instead of importing a module that may initialize a live plugin.
Preserve exploit-success demonstrations as pre-fix evidence, then write regression
assertions for the denied exploit and a useful valid event. Record static control-
flow findings separately from executed probes and live observations. A missing
exception handler or serialized-size overflow can be confirmed locally without
claiming the complete remote exploit was exercised.
