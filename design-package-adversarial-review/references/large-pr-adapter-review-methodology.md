# Large-PR Adapter Review Methodology (read-only, server-side integration)

Companion to `large-pr-ux-audit-worked-example.md` (UI/UX audit of the same PR). This covers
the *server-side integration* review of a large PR: new provider adapters, wire
clients, persistence layers, and migrations — evidence-backed findings with
file:line + severity, no edits.

## Diff capture when the exact PR head SHA is unavailable

- The stated PR head may not be fetchable (`upload-pack: not our ref`) after a
  force-push or on a mirror. Verify the base exists and is an ancestor of the
  local review branch, then review the local branch against the base:
  ```
  git cat-file -t <base>
  git merge-base --is-ancestor <base> HEAD
  git diff --stat <base>..HEAD        # scope first
  ```
- `git status --porcelain` may show untracked review artifacts from prior passes
  (`.pr-review/`, smoke files) — legitimate context, not part of the diff.

## Reading order for a 10k+ LOC integration PR

- `git diff --stat` + `wc -l` on new files to rank them (the 3-4k-line adapters
  hide the bugs, but read small high-signal files first).
- Migrations and contract/schema files first: smallest files, reveal invariants
  (unique indexes, CHECK constraints, partial unique indexes like
  "one unsettled prompt per binding").
- Outline huge adapter files before reading: grep for the effect/fiber entry
  points (e.g. `Effect.fn` / `Effect.fnUntraced`, `export function`) to map the
  file, then read mapped sections in order.
- Explicitly list what was NOT reviewed (e.g. core orchestrator delta) and
  recommend follow-up tests — a partial read must not look complete.

## Pitfall: tool-output elision masquerading as source corruption

- `read_file` / terminal output can elide long identifiers or redact content near
  sensitive tokens. Real case: a committed line rendered as
  `Authorization: mcpSes...der` (looked like a syntax-broken source line) while
  `od -c` showed the real bytes were `mcpSession.authorizationHeader`.
- ALWAYS verify suspicious bytes with `od -c`/hexdump before reporting a
  corruption/syntax bug, and confirm committed content with `git show HEAD:<path>`
  (working tree can differ from the review target).

## Pitfall: don't claim event races before checking dispatch serialization

- Streaming clients often serialize listener dispatch through a promise chain
  (`eventDispatch = eventDispatch.catch(...).then(...)` awaiting each listener).
  That makes per-event state mutations atomic and preserves arrival order —
  concurrent-fiber interleaving claims are void. Check this before writing a race
  finding.
- What stays race-worthy even with serialized dispatch:
  - events silently dropped where `if (state === undefined) return;` — e.g. the
    window between a `session.resume` RPC and state registration;
  - finalize paths that set `finalized = true` before all artifact emissions
    finish, so a throw mid-finalize leaves no terminal event.

## Claims to verify mechanically

- Distinguish heuristic dedup (positional text budgets, count-based boundaries)
  from cursor-based reconciliation; flag "boundary recorded as a count but applied
  to the current history" as a compaction/migration risk.
- Check `criticalCapabilities` vs the gateway's legacy-capability list: a legacy
  (non-negotiating) gateway with an empty default capability set hard-fails every
  session open — decide whether that is intended and say so.
- Confirm a hard-asserted provider capability (e.g. `supportsMcpTools: true`
  because the vendor omits `mcpCapabilities` in initialize) against the vendor
  version claim; note the runtime-negotiation gap.

## Deliverable shape

- Findings grouped by severity with exact file:line, each verified against the
  committed blob. State categories with no findings explicitly.
- Note positives (idempotent mutation intents, lease/fencing) — credibility for
  the negatives, and helps the parent judge severity.
- Static-analysis findings should be labeled as such; name the focused test suites
  to confirm/refute them (adapter tests, migration tests, client tests).
