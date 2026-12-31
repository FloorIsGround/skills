---
name: session-librarian
description: "Use when reviewing or organizing session history."
version: 1.0.0
author: FloorIsGround (adapted from Hermes Agent + Teknium)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Sessions, Organization, Cleanup, Library, Productivity]
    category: productivity

---

# Session Librarian

Manage the user's session library conversationally: find past sessions about a
topic, summarize what they decided, rename them meaningfully, split work into
parallel sessions, and propose stale ones for archive or deletion — all from a
plain-language request like *"find my sessions about Q3 pricing, keep the
useful ones, and clean up the duplicates."*

Inspired by Perplexity Computer's prompt-driven session management (Aug 2026):
the agent starts, organizes, and cleans up the user's own session library, and
always shows the plan before touching anything.

## When to Use

- "What sessions do I have about X?" / "What did we decide about X?"
- Audit historical delivery, follow-through, abandoned scope, or work patterns across agents and machines.
- "Rename these sessions to something meaningful."
- "Clean up my session library" / "archive the stale ones."
- "Fork that session into a follow-up focused on Y."
- "Split this into one session per ticket" (see Parallel workstreams below).

## The Two Surfaces

| Task | Surface |
|---|---|
| Find sessions by topic, read content, summarize decisions | `session_search` tool (FTS5 over the message store) |
| List/filter by metadata (age, source, cost, tokens, workspace) | `hermes sessions list` / `stats` via terminal |
| Rename | `hermes sessions rename <session_id> <title...>` |
| Bulk soft-hide (reversible) | `hermes sessions archive <filters>` |
| Delete (destructive) | `hermes sessions delete` / `hermes sessions prune <filters>` |
| Export before deleting anything valuable | `hermes sessions export --session-id <id> --format md` |
| Continue work in a new place | `/branch` (fork current session) or start a fresh session and cite the summary |

## Procedure

① **Discover.** Use `session_search(query=..., limit=5-10)` with topic
keywords; vary phrasing (feature name, symptom, project name). For metadata
sweeps ("sessions older than 60 days from telegram"), use
`hermes sessions list --source telegram --limit 50` instead.

② **Summarize per session.** The discovery result's `bookend_start` (goal),
match window, and `bookend_end` (resolution) usually suffice — only dump a
full session (`session_search(session_id=...)`) when the user asks for
decisions in depth. Report each as: link (`@session:` form) — one-line goal —
one-line outcome.

③ **Plan before acting (MANDATORY for anything that mutates).** Present a
plan table first: which sessions get renamed to what, which get archived,
which are proposed for deletion and why (duplicate of which keeper, stale,
empty). Wait for the user's go-ahead. Exception: a single rename the user
explicitly dictated can be done directly.

④ **Act with the safest primitive.**
- Prefer `archive` (reversible soft-hide) over `delete`/`prune`.
- Always run destructive commands with `--dry-run` first and show the output,
  then re-run with `--yes` after confirmation.
- Before deleting anything with meaningful content, offer
  `hermes sessions export --format md` as a backup.

⑤ **Report.** Renames applied, sessions archived (count + how to undo:
archived sessions remain in the DB and are listed with `--include-archived`),
anything exported, anything skipped and why.

## Read-Only History and Outcome Audits

Use this branch instead of the mutation procedure when the user wants an overview or candid assessment. Load `references/history-audits.md` for store queries and transcript parsing.

1. **Establish per-host coverage first.** Confirm target host identity and authorized scope for remote work. Discover accessible Hermes profiles, native Codex stores, and any requested recovered/exported filesystem. Report date ranges and missing scopes separately. Do not start WSL, mount disks, launch agents, export sessions, install dependencies, or change permissions merely to obtain history under a read-only mandate.
2. **Sample chronologically, not recent-first.** Inventory the full available period before selecting examples. Deliberately inspect older deliverables and sustained project clusters as well as recent starts to challenge recency bias. Include requested older Windows/WSL evidence when accessible, but do not expand to unrelated machines without authorization.
3. **Count records separately from projects.** Compute counts and cross-store ID overlap programmatically, identify automation/review records, and exclude the current audit where practical. Do not treat continuations, worktrees, reviewers, category folders, or every parent-linked session as independent projects. Do not infer a project completion rate from raw session totals.
4. **Trace goals through actual evidence.** Read initial goals, meaningful intermediate outcomes, final substantive answers, and selected recorded tool results. Look beyond a last message that only logs AI usage or acknowledges background completion. Distinguish assistant claims, recorded test/runtime evidence, independent acceptance, and currently reverified operation; historical tests do not establish current deployment health.
5. **Seek closure and counterevidence.** Search subsequent sessions for publication, acceptance, repairs, reuse, or explicit retirement before calling a project abandoned. Treat a completed negative experiment as a delivered experiment. Distinguish deliberate parking, external blockers, interrupted work, and unknown outcomes. A lead ending with parent acceptance pending does not prove it never occurred elsewhere.
6. **Assess the joint workflow, not personality.** Separate user scope choices from agent tool limits, overconfident diagnoses, unfinished delegations, and enhancement suggestions. Support and challenge the proposed characterization with concrete examples; do not turn gaps in access into evidence of poor follow-through.
7. **Report constructively and privately.** Give per-host/history limitations, concise verified counts, periods, representative titles or session handles, strengths, weaknesses, and an actionable recommendation. State what was sampled versus inventoried. Omit secrets, customer details, sensitive case contents, and private reasoning. Do not claim every transcript was read or every deliverable verified unless it was.

## Sanitized teaching traces and source bundles

When exporting a real interaction for another person, prepare a separate allowlisted workspace before giving any delegate access. Query only public message columns (role, content, tool calls/results); never select reasoning, private memory, credentials, or an entire session database. Preserve call/result pairing, operation order and material failed attempts. Pseudonymize hosts, paths, stable IDs, course names and dates consistently; record every class of transformation and mark narrowed outputs or omitted instruction bodies explicitly. Retain original tool names as historical transport labels when useful, but provide harness-neutral HTTP/JSON instructions separately.

Keep sanitized historical evidence distinct from fictional fixture inputs and newly executed demo output. Never manufacture missing readbacks or present a later source snapshot as the original historical revision. Hash prepared evidence before delegated edits and independently compare afterward. Copy only explicitly selected source files, not live stores, environment files, token files, caches, Git internals or machine configuration. Reference scripts with external delivery stay archival and must not run during validation. Build and inspect any distributable archive from an explicit allowlist, then exercise its extracted contents with disposable data. State that pattern scans are heuristic rather than a privacy certification, and leave publication and licensing choices with the owner.

Good: a real completion turn retaining failed verification calls, accompanied by a clearly labeled fictional loopback demo with independent exact-ID GETs. Bad: invent successful historical tool output, leak full skill bodies/topology, or zip the working directory including its credentials/caches.

## Parallel Workstreams

For "one session per ticket, investigate each, report back": do NOT try to
drive other live sessions. Use `delegate_task` with one task per workstream —
each subagent runs in its own session automatically — then synthesize their
summaries. Mention that each delegation's transcript is itself searchable
later via `session_search`.

## Pitfalls

- **Never delete without a dry-run + explicit confirmation in this
  conversation.** A standing "clean things up" is authority to *propose*, not
  to prune.
- **`session_search` finds content, not metadata.** Age/cost/source filters
  live in the CLI; combine both when the request mixes them ("old sessions
  about pricing").
- **Titles are identity for `/resume <title>`.** When renaming, keep titles
  short, unique, and prefix-friendly; warn the user if a rename collides with
  an existing title.
- **Archived ≠ deleted.** Archive hides sessions from default listings only.
  Say which one you did.
- **Cross-profile session links** (`@session:<profile>/<id>`) are read-only
  from another profile; management commands act on the current profile's DB.

## Verification

After a cleanup pass, re-run the discovery query and `hermes sessions list`
to confirm the library reflects the plan (keepers present with new titles,
archived ones gone from the default listing).
