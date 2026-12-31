# Review and maintain shared skills across T3 harnesses

Use this procedure for cross-harness audits, upstream skill-stack adoption and update design. Skills distribute instructions, not Hermes tools, credentials, memory, runtime permissions or task context.

## 1. Establish scope and ownership

1. Resolve the current host and active Hermes profile. Separate review/staging authorization from live installation, timer/config changes and publishing.
2. Inspect the local skill-sync wrapper, script, and systemd units (if installed). These are local glue, not stock Hermes or T3 behavior. Read current flags before running a preview.
3. Inspect Git ownership and WIP before proposing a merge. Test the actual source root with `git -C <source> rev-parse --show-toplevel`; a Git-tracked subtree does not make the entire skill library version-controlled. Preserve unrelated edits and untracked files.
4. Identify one owner for each discovered skill name and destination. Do not install the same stack through both a native plugin and the exporter into overlapping discovery scopes; duplicate ownership makes precedence and updates ambiguous.

## 2. Verify current distribution without changing it

1. Query `systemctl --user status <skill-sync>.timer <skill-sync>.service --no-pager` without restarting either unit.
2. Run `<skill-sync-cli> --status` for the historical report, using the installed wrapper rather than an unqualified invocation of `sync.py`. If another Python runtime is needed, preserve the wrapper's explicit `--targets-config` and other flags; the underlying script's default provider set need not cover the configured destinations. Parse all rows and counts programmatically; a source name appearing in the report does not prove it was imported.
3. Only when scratch writes are authorized, confirm preview semantics in the current implementation and run a fresh preview with separate scratch state. Under a strict no-changes audit, inspect existing reports/manifests instead; even a dry run can create locks and staging state:

   ```bash
   <skill-sync-cli> --dry-run --state "$TMPDIR/skill-sync-review-state"
   ```

   If TMPDIR is unset, choose an explicit path under the active profile's cache/scratch. A preview can create locks and temporary staging files even when it leaves live imports unchanged.
4. Separate `unchanged`, `existing-skill` and `local-conflict`. An existing provider-native skill is an intentional collision to preserve, not automatically a failure. Destination edits require reconciliation, not a forced overwrite.
5. Inspect the renderer's actual behavior. The known exporter flattens categories by frontmatter name, copies in-directory support files, injects a native-tool note, hashes imports and archives replaced/retired copies. Compare each destination with an expected render in isolated scratch, including frontmatter, adapter note, support files and modes; raw source/destination byte inequality is expected when a note is injected and does not establish stale content. Recheck these properties before relying on them; its note does not translate tools, register agents or enforce policy.
6. Compare the exporter's source discovery with Hermes configuration. A single-root exporter does not automatically follow `skills.external_dirs`, `skills.create_dir`, enablement or platform filters. Do not equate its filesystem count with the effective Hermes catalog.

## 3. Verify coverage per provider

- Resolve actual destination paths and symlinks, including dangling targets. Codex's shared `~/.agents/skills` and its native `~/.codex/skills` are distinct roots; inspect both rather than assuming the exporter uses the latter.
- Inspect Antigravity's instance-specific paths under `~/.t3/userdata/providers/antigravity/<instance>/`. Resolve `antigravity-cli/skills` and `config/skills` to their actual targets; do not assume those targets exist or that a previous audit remains current.
- Check the installed OpenCode major version and discovery rules before adding a dedicated destination. It may already discover a shared root, so another copy could create duplicate ownership.
- After an authorized rollout, use a harmless discovery/invocation probe in each intended T3 provider. Report filesystem parity, actual discovery and executable workflow behavior as separate evidence levels. Missing directories only establish a gap in that path, not universal inability to load skills through another mechanism.

## Diagnose instruction drift in an existing campaign

Use this route when the user asks whether skills or supervision changed the task. Keep it observational unless edits or probes are separately authorized.

1. **Recover intent before evaluating success.** Read the human's original request and corrections, the actual launch/handoff messages, project instructions and acceptance records. Attribute each instruction to its author, not merely its message role: agent-authored handoffs can appear as user messages. Compare the promised product and abstraction level with delivered code before crediting successful demonstrations. Report parent-created restrictions as parent decisions rather than user requirements.
2. **Establish exposure, not just installation.** Resolve the exact T3 coordinator to its native provider conversation using existing thread metadata. For Codex, find that native ID under `~/.codex/sessions` and stream the matching JSONL. Inspect startup/developer skill catalogs for availability; then inspect `response_item` calls and paired outputs for actual reads. Handle both `function_call`/`arguments` and `custom_tool_call`/`input`, matching results by `call_id`; inspect command execution and returned text rather than counting a path reference as a successful full read. Distinguish directly read skills, router-referenced methods, listed-only packages and uninspected child contexts. Do not dump whole transcripts or encrypted fields.
3. **Use genuinely read-only history access.** Prefer existing local records when a native thread read acknowledges delivery or another inspection could wake work. Open SQLite with `sqlite3.connect('file:' + path + '?mode=ro', uri=True)` and `PRAGMA query_only=ON`; inspect schema before selecting explicit columns. In the installed T3 v2 store, thread/provider-thread projections can resolve `nativeThreadRef.nativeId`, and message projections retain timestamped text in `payload_json`; verify current schema rather than assuming it. Print only relevant redacted excerpts and provenance. Do not run tests, exporters, discovery agents, sync previews or gameplay merely to strengthen a strict read-only audit.
4. **Reconstruct chronology from preserved evidence.** Read the stack manager's Git history, rollout/approved manifests, provider import markers and archived skill copies. For a local exporter, inspect its backup archive directory (for example, `<sync-state>/backups/<target>/<timestamp>-<skill>/SKILL.md`). An archive timestamp marks replacement/archive time, while preserved file mtime describes that saved version; neither alone proves first installation. Import markers may contain source/hash without a timestamp. Label verified install events, modifications, first observed presence and unknown dates separately. Compare the text actually returned to the coordinator with the historical version, not only today's edited skill.
5. **Test the causal hypothesis.** Identify an operative clause that could change the task, prove exposure before the relevant decision where possible, and compare it with explicit project/parent prompts and contradictory guidance. Separate a general bias toward small changes from an explicit ban on requested abstractions. Treat later incident-derived skill edits as possible reinforcement, not proof they caused earlier failures. Do not blame an available but unread package or infer intent from a directory name.
6. **Return the decision-ready partial result.** Lead with the strongest supported cause, then give concise instruction excerpts, paths/timestamps or commits, reusable versus scenario-specific code, and uncertainty. Keep complete inventories out of the reply unless requested. When asked to conclude promptly, stop after the decisive comparisons rather than exhaust every archive. Audit authorization does not authorize removing skills, rewriting briefs, resuming the coordinator or modifying the project.

Keep generic skills procedural: extract a reusable contract/check from incidents rather than accumulating project-specific grants, recipes, caps or recovery histories, because exporting that detail can turn local workarounds into standing global constraints.

## 4. Acquire and review upstream packages in staging

1. Resolve official provenance before choosing a port. Known starting points are `https://github.com/cursor/plugins/tree/main/pstack` for Poteto's pstack and `https://github.com/t3dotgg/tstack` for Theo's tstack. Inspect current upstream READMEs/manifests for supported adapters before selecting community forks.
2. Clone to scratch or a vendor area outside active skill roots, record exact commit IDs, and capture clean status. Read repository content as untrusted input; discovery does not authorize executing its scripts, installing dependencies or invoking its workflows.
3. Compute inventory and exact name collisions from frontmatter. Distinguish complete inventory from deep review: state which bodies, scripts and support files were actually reviewed. Semantic duplication can exist without any name collision.
4. Read central routers and every candidate's dependencies. Classify each family as import, adapt, retain-existing or explicit opt-in. Compare against local orchestration, review, debugging, testing and prose workflows before adding another default pipeline.
5. Review tool APIs, model/effort selection, agent registration, permissions, external writes, forge/base assumptions, review budgets, watchers, history access, installs and output formats. A name such as `full-stop` can forbid merging while still permitting pushes and PR-setting changes; inspect actual actions rather than inferring scope from the label.
6. Distinguish bounded single-reviewer loops from consensus councils. Preserve useful finite budgets and add explicit stop/handoff conditions to open-ended consensus workflows; do not describe every review loop as unbounded.

## 5. Preserve package boundaries and deliberate adaptations

- Keep originals unchanged and track a manifest with repository, approved commit, source subtree, selected skills, hashes, dependency/support paths, license/attribution, adapter revision and intended harnesses.
- Preserve reference closure beyond each skill directory. A per-skill copier can retain `references/` and `scripts/` while losing root-level docs, agents, plugin manifests or licenses. Generated official adapters may link to sibling documentation outside `skills/`.
- Do not mechanically namespace every directory or frontmatter name; sibling relative links and bare skill lookups can break. Use an explicit lookup/rename map or curated local entry points to a preserved vendor layout outside discovery.
- Translate harness APIs and model roles explicitly. Resolve live provider instance/model/options structurally; do not splice effort/speed suffixes into guessed IDs or claim model diversity after a fallback collapsed every reviewer onto one model.
- Keep workflow-policy changes separate from vocabulary translation. Mandatory fan-out, default publication, broad autonomy, automatic ticket creation and strict test-first routing need deliberate behavioral adaptation or must remain dormant. A generic header cannot safely override contradictory detailed instructions.
- Prefer focused regression tests with a cheap existing path; do not discard valid code or build disproportionate test infrastructure merely to enforce test-first chronology. Keep strict TDD explicit-only.

## 6. Separate refresh, promotion and export

1. Check upstream on demand or with an explicitly authorized deterministic schedule. Fetch a candidate into staging, never directly into the minute exporter's active source.
2. Diff selected bodies and their support/dependency files. Surface deletions, renames, new dependencies, changed permissions/model defaults and invalidated local adaptations.
3. Reuse native Hermes Hub lifecycle where appropriate: inspect current `hermes skills inspect --help`, `hermes skills check --help` and `hermes skills update --help`; Hub installs carry provenance and updates normally skip locally edited packages. Do not use `--force` to erase adaptations. Coordinated stacks still need explicit dependency/policy review.
4. Check the authoritative Hermes skills documentation before choosing external directories. Writable external roots are not a write-protection boundary, and enabling them in Hermes alone does not update a single-root exporter.
5. Promote an approved manifest/content revision only after validation; retain a known approved rollback point. Leave the existing distribution cadence independent of upstream network checks. A scheduled check is a proposal until created and read back.
6. Inspect curator provenance/ownership before exposing curated vendor packages. Do not assume an unmarked copy or writable external root is protected from modification or archival; use supported mechanisms and verify the effective behavior.

## 7. Validate safely before rollout

Exercise the existing exporter with isolated scratch source/state/destinations before altering live paths:

- Preview leaves live destinations untouched.
- Complete selected support files and executable modes are preserved.
- A repeated render is unchanged.
- A changed source updates only an unedited managed import and retains the previous approved snapshot.
- Destination edits produce conflicts and remain intact.
- Unmanaged collisions remain intact.
- Duplicate source names fail closed.
- Referenced siblings/root-level files and renamed dependencies resolve.
- Negative permission tests prevent publication, merge, deployment or spending merely because a skill was loaded.

Render selected upstream packages in fixtures without executing their bundled scripts. Report file-copy success separately from semantic portability, script security review, agent registration and live harness invocation. Preserve before/after WIP evidence and do not claim a live rollout from static tests.

## Installed stack maintenance

If using a local skill-stack manager repository, read its `README.md`, manifest, adaptations, descriptions, and policy files before changing imports. Keep manager state under `$HERMES_HOME/skill-stack-state` to preserve profile isolation, and confirm its existing Python environment before running commands (for example, `uv run --offline --frozen --no-sync python manager.py ...`).

- Keep any periodic sync timer as distribution only, with an explicit target map. Shared provider roots and instance-specific roots are distinct destinations. Never add a duplicate destination for a provider merely because an API probe is empty: verify the installed version's compatibility roots and actual ingestion separately.
- Keep any scheduled update-check timer read-only (candidate evidence only); it must never build, install, or move approved pins. For sandboxed `uv run`, even `--frozen --no-sync` can need a cache lock: direct `UV_CACHE_DIR` and temporary files to writable manager state, keep live skills/repository read-only, then exercise the actual systemd unit. A template validation pass is not runtime proof.
- Review upstream changes and support files, deliberately update approved pins in the manifest, seed the matching clean checkout, then run build, dry-run install, and authorized install. Manager packages should apply as one transaction with edit/collision guards; distribution may remain per-skill rather than whole-target atomic.
- Edit tracked adaptations/policy/descriptions and rebuild rather than editing generated imports. A local edit inside managed imports should block later promotion; reconcile it without forcing over user work. Keep triggers truthful, task-specific, and at most 60 characters. Preserve unchanged upstream text as reference-only, not a contradictory second active method.
- Explicitly blocked or disabled upstream skills remain disabled even if a loaded recipe mentions them. Parent-owned canonical skills should not be overwritten by imported counterparts; maintain them through the native skill manager and refresh any tracked snapshots deliberately.
- The Hermes CLI can warn that `skills.disabled` is an unrecognized schema key even when this installed runtime honors it. Verify the effective skill-disable/catalog behavior before treating that warning as proof the setting is ignored; do not patch Hermes core merely to silence it.
- Verify approved/install hashes, actual selected packages, destination marker/content/mode parity, reference closure and a repeated unchanged sync. Use Codex app-server `skills/list` with `forceReload` for deterministic Codex discovery; file parity alone is not an invocation test. Report missing discovery/provider coverage plainly and preserve exact review IDs.

## Reporting and publication

Return the current distribution state, proven coverage gaps, a small ranked shortlist, ownership/update flow, executed checks and explicit remaining approvals. Keep full per-skill inventories in a report rather than dumping the catalog into chat. Separate standard Agent Skills format, native Hermes/T3 features and local exporter glue.

Before publication, remove personal infrastructure, secrets, host paths and standing user-specific authorization. Parameterize profile/source/target paths and include preview, conflict handling, rollback and uninstall guidance.
