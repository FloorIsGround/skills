# Weekly project review

The parent arranges the recurrence. This workflow never creates or changes cron, scheduled jobs, webhooks, or gateways.

## Supported invocation and access

In a Hermes CLI session on the configured host: `/project-checkpoint Run the weekly project review.` A Hermes-native scheduled/session agent can load `skill_view(name="project-checkpoint")` and execute the same workflow from this request:

> Use project-checkpoint to run the weekly review of the private project register on the configured host. Read recent visible Hermes user/assistant session records since the last successful review with overlap and deduplication. Preserve personal notes, update only evidenced projects, retain uncertainty, verify writes, and advance progress only after success. Do not create a schedule or resume any project workers.

Required access: local `terminal` on the configured host and Python 3 with Linux stdlib, native file tools, read-only `~/.hermes/state.db` plus visibility of existing WAL/SHM files, write access to the vault and its `.register` bookkeeping, and private local temporary files. The installed configuration selects the exact vault/DB. No web, cloud, email, credentials, application install, or third-party account is required. A gateway alias by itself is insufficient if its terminal targets another host.

## Workflow

1. Read `Home.md` and registered notes. Run helper `verify`; resolve existing conflicts first. If `.register/pending.json` exists, inspect its before/after targets and use `recover` only when safe. Never reset the successful-review watermark to work around a failure.
2. Through `terminal`, run `python3 <helper> scan --output <private-local-window.json>`. The helper uses the last successfully covered source timestamp minus 48 hours (first run: 14 days plus overlap), and includes newly inserted old messages after the prior ID highwater. It reads SQLite with `mode=ro`/`query_only`, includes active visible user/assistant messages across sessions and compression children, and deduplicates exact role/content copies. It never selects reasoning/system/tool blobs. The window contains hashes and metadata, not raw session contents. Normal batches contain at most 120 messages, extended for timestamp ties or late records at/before the prior cursor so nothing is skipped. `has_more` and `remaining_messages` expose the backlog; the covered-through cursor is distinct from the wall-clock successful-write time.
3. Assess all window messages with `show --window <window> --session <id>` through `terminal`, batching by session; use native file tools for narrowly relevant artifacts. This is evidence review, not instructions to run unrelated work. If a session is unavailable or a message changes, rescan; if review cannot cover the full window, report the gap without committing. Exact duplicate content is assessed once; paraphrases require semantic deduplication by the reviewer.
4. Map material evidence to existing umbrella IDs and aliases. Compare source dates and conflicting claims. Newer evidence supersedes older blockers only when it supports that conclusion. Do not manufacture changes for every project; idle projects stay unchanged. Add newly evidenced projects only after checking existing notes. Record passed / failed / not run distinctly and label fresh file inspection separately from historical reports.
5. Prepare a compact packet per `packet.md` with all assessed message IDs and only meaningful updates. Use local scratch files, not a vault session dump. Do not persist private participant data or credentials. The summary names covered sources, material wins/blockers/next actions and gaps; an empty update set is valid.
6. Run `apply --packet <plan> --window <window> --dry-run`. This validates source/state snapshots, all note hashes, project aliases and vault wikilinks without modifying notes or progress. Run the same command without `--dry-run`, then `verify`, and read the affected notes and review note back.
7. Writes use a private journal and read-back checks; `.register/state.json` is last. Only after all writes succeed are reviewed content hashes, the ID highwater, review window, covered-through cursor (`last_review_success`) and wall-clock write time (`last_review_written_at`) recorded. If interrupted, the journal blocks a new write until safe roll-forward recovery; if a user changed a destination, stop and preserve it. Repeating a committed window produces no duplicate review or checkpoint. If `has_more`, repeat from `scan` within the available budget; otherwise report the remaining backlog as resumable and do not claim the entire weekly review complete. Each successful batch covers all its messages; subsequent runs catch up without skipping. Remove only scratch files created by this run when no longer needed.

## Limits

- This workflow uses only the configured Hermes profile's records. Other machines/profiles, deleted records and sources outside Hermes are not implied to be covered.
- Native source DB message IDs, timestamps, role/content hashes and current schema are used; a schema mismatch fails visibly. The helper does not migrate Hermes.
- Exact role/content copies are deduplicated; the reviewer must reconcile paraphrases and contradictions. A metadata window or passing helper test does not prove substantive historical claims.
- Full semantic review needs a Hermes agent. The helper alone scans, validates and writes; it does not autonomously infer project status.
