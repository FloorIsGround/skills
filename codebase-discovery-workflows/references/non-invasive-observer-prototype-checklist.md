# Non-Invasive Observer Prototype Checklist

Use this when a subsystem must be observed without changing its decisions or core implementation.

## Discovery

1. Trace the decision path from public entry point through guards, teacher/policy calls, human escalation, execution, and persistence.
2. Map each tool and runtime separately. Do not generalize terminal behavior to file, MCP, plugin, delegated, cron, CLI, gateway, or desktop paths.
3. Verify hook timing and payloads from invocation sites, not hook names or documentation. A `pre_tool_call` hook may still run before an inner approval gate; turn-level LLM hooks may not wrap auxiliary model calls.
4. Identify bypass paths: clean calls, hard blocks, allowlists, headless policy, retries, and provider fallbacks often skip observer events.
5. Record exact commit/version beside every file:line map.

## Architecture

When no one extension surface contains the complete lifecycle, combine narrow observers:

- in-process plugin hooks for tool IDs, human responses, and execution results;
- a task-scoped transparent model proxy for teacher requests and responses;
- one local collector for redaction, spooling, compaction, and correlation.

Observer callbacks must return no directives, never mutate arguments, use bounded non-blocking queues, and swallow telemetry failures. Redact before IPC and again before durable writes. If a stable correlation key is absent, use process-ephemeral random pseudonyms rather than a hardcoded key; mark cross-process correlation unavailable.

## Correlation

- Prefer exact runtime IDs.
- Preserve retries as separate attempts.
- Use keyed command fingerprints only as a fallback.
- Add a bounded time window and ambiguity count.
- Never join concurrent identical candidates by guess; emit an unjoined/ambiguous record.
- Keep detector, teacher, human, final runtime, execution, and expert labels separate.

## Transparent proxy checks

Exercise the real HTTP path with a synthetic upstream and verify:

- exact request body forwarded;
- upstream status/body and required headers preserved;
- Authorization replaced, never logged;
- compressed streaming responses are decoded consistently with stripped `Content-Encoding`;
- streaming telemetry capture is bounded while forwarding remains complete;
- upstream transport failures close clients and preserve the host application's retry/fallback authority;
- task fallbacks that bypass the proxy are documented as blind spots.

## Storage checks

- Single-writer append-only spool, 0600 files and 0700 directories.
- Exclusive segment creation; reopen after rotation.
- Rotate by size and date; fsync before atomic rename.
- Recover valid complete lines, quarantine truncated tails, and clean orphaned compression temporaries.
- Redact before write; a second sanitization pass must preserve the prior `contained_secret` flag.
- Parquet writes new immutable parts—never append in place.
- Compaction must fail visibly or quarantine malformed records; it must not silently skip them.
- Validate Parquet with an actual DuckDB query and build one joined synthetic record.

## Redaction adversarial cases

Tests must use actual secrets and assert those exact values disappear. Include:

- quoted Authorization values while preserving balanced quotes;
- quoted and unquoted API-key assignments;
- GitHub PAT and Slack/OpenAI-style prefixes;
- URL userinfo, emails, usernames, home paths, IPv4/IPv6, DSNs, JWT/PEM data;
- bytes/non-JSON values;
- shell operators, `/` vs `./` vs `../`, substitutions, globs, redirects, pipes, and separators remaining intact.

## Verification gate

Before claiming completion:

1. Run unit tests plus compile/package checks.
2. Run a synthetic end-to-end plugin-like event → proxy → collector → spool → Parquet → DuckDB flow.
3. For cross-process correlation tests, provide the same explicit test HMAC key to every process. Separately test the no-key path: it should use secure process-ephemeral pseudonyms and clearly mark cross-process joins unavailable.
4. Confirm the joined teacher/final decisions and execution status.
5. Run an adversarial review after the E2E test; fix blocker/high findings and rerun.
6. Do not close while background reviewers are still running. Reviewers may produce files despite a read-only brief, so inspect the workspace and verify every claimed artifact yourself.
7. Preserve audit reports as point-in-time evidence, but add a remediation/disposition report and a prominent pointer after fixes so stale blocker text is not mistaken for current state.
8. Verify no core tracked diff, no plugin installation/config change, no listener/process left running, and collection remains disabled unless explicitly authorized.
9. Keep unresolved production gaps explicit; a POC is not a security boundary.
