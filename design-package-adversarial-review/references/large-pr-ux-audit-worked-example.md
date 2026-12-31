# Worked example: Orchestrator PR provider-integration review

Adversarial read-only review of a large PR's new provider integration
(docs + settings UI + health probes vs implementation + tests). Goal: find
test-coverage and first-user usability gaps, with file:line evidence and
severity. This is the concrete workflow that produced the findings.

## Setup
- Repo checkout on the PR branch; base SHA known; PR head SHA NOT a local ref →
  `git merge-base --is-ancestor <base> HEAD` confirmed the base was an ancestor,
  so `git diff <base>..HEAD` is a valid stand-in for the PR diff.
- The parent agent's smoke test had left untracked artifacts in the workdir
  (`.pr-review/userdata/state.sqlite`, provider logs, a marker file).
  Used as read-only evidence — never trusted blindly.

## Trace that found the headline bug (misleading status string)
1. User-visible string: "Installed and ready, but authentication could not be
   verified." → `grep -r "Installed and ready"` across the repo → found it as a
   **fallback default** in `apps/web/src/components/settings/providerStatus.ts`
   (`detail: provider.message ?? "Installed and ready, but authentication could
   not be verified."`).
2. Asked what server state hits that fallback: provider enabled + installed +
   `status:"ready"` + `auth.status` neither authenticated nor unauthenticated +
   no `message`. The Hermes ACP probe returns exactly that on success:
   `status:"ready"`, `auth:{status:"unknown"}`, no message.
3. Root cause = semantic gap: `"unknown"` (never checked — ACP is a local CLI,
   and the docs say credentials remain Hermes-owned) rendered as "could not be
   verified" (checked and failed). The probe had literally just verified the CLI
   works (`hermes acp --version` + `hermes acp --check` both exit 0).
4. Test coverage on both sides: `providerStatus.ts` had NO test file; the probe
   test asserted `status`/`version`/`models` but not the `message`/`auth` fields
   that drive the UI. The misleading string shipped because neither side of the
   contract pinned it.
5. Generalize: grepped sibling providers — a sibling CLI provider had the identical
   `ready` + `auth: unknown` + no-message shape. One fix covers two providers.

## Other catches
- **Stale security-posture doc**: doc claimed "T3 keeps supportsMcpTools false…
  remains blocked… does not mint a T3 MCP bearer credential". Grep showed the
  implementation already negotiates a `session_mcp` capability, mints a scoped
  per-session bearer, verifies lease scoping, and revokes on resume. The doc
  described a pinned protocol; the code had moved on. Absence claims must be
  verified mechanically, never taken from the citing doc.
- **Staleness UX**: probe refresh interval is 5 minutes with no manual re-check
  button in the UI → a user who installs the CLI after adding the provider waits
  up to 5 min for status to flip. The initial "checking" snapshot was
  `status:"warning"` and rendered as "Needs attention" — the checking state is
  presented as a problem.
- **Evidence from live artifacts**: `python3` `sqlite3` module (CLI missing on
  host) read the smoke-test DB read-only → provider session rows `ready`, two
  completed turns, model `default` → proved the integration genuinely works; the
  defect was purely presentation. Verdict must separate "works in practice" from
  "misleading presentation".

## Reusable techniques
- Read-only sqlite without the CLI:
  `sqlite3.connect('file:<path>?mode=ro', uri=True)` in python3.
- When the PR head SHA isn't a local ref, verify the base is an ancestor of
  HEAD (`git merge-base --is-ancestor`) then diff `base..HEAD`.
- Grep the exact reported string first — it pins down which layer owns the copy
  (formatter fallback vs server message) before tracing data flow.
- Status enums: `unknown` ≠ `failed`. Flag any rendering that equates them.
