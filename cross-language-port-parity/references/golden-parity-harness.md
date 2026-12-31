# Golden Parity Harness for Language Ports

The technique that makes cross-language ports of pure functions verifiable
byte-for-byte, without needing the source runtime in the target's CI.

## When it applies

- Porting a pure function or small structured transform (string->string, rule
  engines, parsers, sanitizers) — no I/O, deterministic output.
- The reference implementation is still available (source repo present).
- Behavior is the contract (a Discord sanitizer, a hash, a filter).

## Workflow

1. **Fix bugs in the SOURCE first.** Goldens encode whatever you generate,
   including bugs. In the worked port, a false-positive domain fix landed
   in TS commit `ba038f4`; its commit message explicitly flags it as the
   Python-port reference behavior. Generate goldens only after that.
2. **Dumper script in the SOURCE repo.** Runs the reference implementation
   over a corpus, emits `goldens.json` (`input -> expected output`) into the
   target repo. It needs the source toolchain, so it lives with the source.
3. **Commit goldens in the TARGET repo.** The target's CI then needs no
   source-language runtime — parity is a plain fixture comparison.
4. **Parity test in the target.** Assert target output == golden for every
   entry. In pytest: `@pytest.mark.parametrize` over the loaded JSON, or a
   single test that reports all mismatches at once.

## Corpus design

- Ported unit-test fixtures from the source suite.
- Edge cases targeting the semantic mismatch you fear most (for URLs: trailing
  slash, host case, default port, IDN/punycode, percent-encoding, empty query,
  `<url>` wrappers, trailing punctuation).
- Bug-class regressions: inputs that previously produced wrong behavior, now
  expecting the FIXED behavior (negative cases: normalization-only inputs must
  report "no change / no action").
- Realistic input shapes from actual usage.

## Regeneration policy

When an upstream data source changes behavior (e.g. Mozilla strip lists
auto-updated daily by a systemd timer), regenerate goldens + rerun the parity
suite as part of the update flow, deliberately, with a diff review. Never
regenerate silently to make tests pass.

## Pitfalls

- Goldens from buggy source freeze the bug into the port. Fix source first.
- Semantic mismatches (WHATWG URL vs Python urllib) need a normalization layer
  in the target (e.g. `yarl`); document residual divergences as explicit
  exceptions in the port's PORT.md, don't special-case tests quietly.
- The corpus MUST include negatives, not just positive transform cases.
- Keep the dumper runnable and documented in the source repo; goldens are what
  travel.
