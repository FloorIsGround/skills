# Read-only session-history audit recipes

## 1. Discover stores without starting their applications

Identify the actual host before resolving paths. For trusted SSH reads, use `BatchMode=yes`, `StrictHostKeyChecking=yes`, `UpdateHostKeys=no`, and `ClearAllForwardings=yes`; this avoids trust-file updates and configured local forwards. Never approve an unknown host key just to widen audit coverage.

Inspect only history locations, not auth/configuration files:

- Hermes: `~/.hermes/state.db` and existing `~/.hermes/profiles/*/state.db`.
- Codex: `~/.codex/state_*.sqlite`, `sessions/`, and existing `archived_sessions/`.
- Native Windows: the same Codex layout beneath the authorized Windows user's home. Check native history separately from WSL.
- Recovered WSL files: discover the extraction destination from migration-session messages or migration source constants, then search that tree for actual history stores. Recovered project directories are not equivalent to a complete Linux-home export. Do not count upstream clones as user-created deliverables without provenance.

Under a strict read-only request, use an existing interpreter with bytecode disabled (`-B`), SQLite `mode=ro`, and in-memory processing. Do not create an export, scratch script, audit database, or report file unless separately authorized. Explicitly requested skill-library updates are a separate scope from the audit itself.

## 2. Inspect schema, then query bounded metadata

Open existing stores with `sqlite3.connect('file:' + path + '?mode=ro', uri=True)`. Inspect `sqlite_master` and `PRAGMA table_info(sessions)`, `messages`, or `threads` before choosing columns, because versions differ. Do not import an application's storage module merely to query history; initialization can migrate or write the database.

Useful Hermes queries, when the discovered columns exist:

    SELECT count(*), datetime(min(started_at),'unixepoch'),
           datetime(max(started_at),'unixepoch') FROM sessions;
    SELECT source,count(*) FROM sessions GROUP BY source;
    SELECT strftime('%Y-%m',started_at,'unixepoch'),count(*)
      FROM sessions GROUP BY 1;
    SELECT id,date(started_at,'unixepoch'),source,substr(title,1,130),message_count
      FROM sessions ORDER BY started_at;

Use corresponding Codex `threads` fields `id`, `created_at`, `source`, `cwd`, `title`, and `rollout_path`. Bound titles in the query: Codex titles can contain entire execution briefs, making an unbounded title listing both enormous and unnecessarily revealing.

Collect IDs per host/store and calculate set intersections before giving unique combined totals. Distinguish physical record counts, distinct session IDs, and manually grouped project families. A Hermes `parent_session_id` can represent continuation/compression lineage, not just delegation; use source and transcript evidence rather than classifying all linked sessions as subagents. Codex's source can be JSON describing guardians or other subagents, and reviewer tasks can also have an ordinary source value.

Label timestamp conversions: SQLite `unixepoch` dates are UTC unless explicitly converted. Preserve the inventory snapshot and avoid denominators that change as the active audit accumulates messages.

## 3. Read substantive bookends and execution evidence

For Hermes, select only relevant `messages.role` values and `content`, ordered by message ID. Exclude empty/tool-call-only assistant entries when finding substantive answers. A final interruption or bookkeeping message is not the project's whole outcome; inspect preceding substantive turns and subsequent sessions.

For Codex rollout JSONL, parse each line independently:

- `type == 'response_item'`, payload `type == 'message'`, `role == 'assistant'`: extract text content; distinguish `phase == 'commentary'` from final answers where available.
- Read `function_call_output` AND `custom_tool_call_output` for recorded execution evidence, and both call types for tool-use counts. Counting only function calls misses much of newer T3/Codex work.
- Use initial user messages and completed-turn events as supplementary anchors, not a substitute for evidence.
- Do not extract or publish reasoning items or hidden chain of thought.

Search bounded output lines for test summaries, build success/failure, health results, or publication handles. Retain failures alongside eventual successes. Identify the evidence level in the report: a final assistant assertion, a stored tool result, a separate review, or a fresh readback. Do not rerun tests under a no-write mandate: test runners can create caches, databases, artifacts, or listeners.

## T3, Claude Code and OpenCode history

- Discover both `~/.t3/userdata/state.sqlite` and `statev2.sqlite`; do not assume the v2 store lives in a v2 subdirectory. Inspect schemas read-only before querying. Legacy `projection_thread_messages` has `text`; v2 `orchestration_v2_projection_messages` stores message text in `payload_json`. Join thread metadata for project context and select only user/assistant messages, never private reasoning items.
- Read representative initial goals, substantive intermediate turns and final outcomes. T3 reviewer threads and native Claude/Codex transcripts can describe the same work: report store coverage separately rather than adding counts into a project or unique-session total.
- For recorded T3 execution evidence, inspect `orchestration_v2_projection_turn_items` with `type = 'command_execution'`. In the observed schema, its JSON payload carries `output`, `exitCode`, `input`, and item identity. Match actual test/runtime summaries, not only a final assistant's claimed totals. Preserve a preceding failure alongside a later successful rerun when relevant.
- Bound each matching line as well as the number of matches. HTML and serialized JSON can place an entire report on one line; a six-line filter can still emit a huge artifact. Prefer short test-summary lines, skip embedded HTML/data payloads, and cap characters per item before printing.
- Parse native Claude JSONL by message role and text content blocks; omit thinking blocks and tool-result blocks when extracting user requests. A root-home transcript may still be a T3-owned review, so inspect its actual opening request rather than assuming a standalone conversation.
- Discover OpenCode tables instead of assuming one version. Deduplicate session IDs across legacy/v2 tables and distinguish connection smokes from substantive agent evaluations run in custom scaffolds. Do not generalize custom-scaffold results to native OpenCode behavior.

## 4. Interpret and report the evidence

Build a chronological sample spanning early, middle, and recent periods. Follow sustained clusters through refinements and cleanup, not only their first title. Search later user/final messages for the project name, publication target, or milestone to test apparent incompletion.

Useful outcome categories are implemented milestone, recorded end-to-end success, published/deployed outcome, completed negative experiment, explicitly parked/retired, blocked/interrupted, and outcome unknown. Avoid forcing these into a success/failure percentage when projects have different acceptance contracts or missing histories.

Good: 'Recorded tool output shows the suite passing; the handoff explicitly leaves hardware acceptance unrun.'
Bad: 'Many tests passed, therefore the product shipped.'

Good: 'The last inspected session lacked publication evidence, and no closure was found in the searched follow-ups.'
Bad: 'The project was abandoned.'

Good: 'Several sessions advance the same bounded plan; count this as sustained follow-through.'
Bad: 'Each new thread or worktree is another project start.'

Finish with explicit access/sampling limitations and a small number of concrete improvements. Keep private financial, customer, legal, and credential-bearing content out of excerpts even when legitimately readable.
