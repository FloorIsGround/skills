---
name: codebase-discovery-workflows
description: Map codebase architecture, entry points, guard layers, data flow, and call sites.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [codebase, discovery, mapping, architecture, analysis, read-only]

---

# Codebase Discovery Workflows

Systematically map a codebase subsystem end-to-end: entry points, guard layers,
data flow, observability surfaces, and call-site evidence. Produces authoritative
file:line references that survive as durable architectural documentation.

## When to Use This Skill

- "Find every place X happens in the codebase"
- "Map the approval/authorization lifecycle"
- "Trace data flow from entry point to persistence"
- "Inventory all observability hooks"
- "Prove Y invariant holds across all code paths"
- "Generate a read-only architectural reference"
- "Understand security boundaries and bypass mechanisms"
- "Recover the current state of an interrupted coding project"

## Workflow

### Recovering an Interrupted Project

When asked where an interrupted project stands, do a read-only handoff before resuming work:

1. Search the prior conversation for the project name, bias toward the newest session, and scroll to its final user/assistant/tool exchanges. Extract the requested scope, last verified result, pending reviews, and explicit no-deploy/no-commit decisions. Treat a dispatched review as pending unless its completed result is present; an interrupted agent's intent is not a finding.
2. If the project predates the current workstation's session history, inspect the owning host's history read-only rather than treating local search misses as absence. Use trusted read-only SSH and SQLite `file:~/.hermes/state.db?mode=ro`; discover tables first, then join `messages_fts.rowid` to `messages.id`, filter actual user/assistant content, and inspect original product exchanges rather than incidental cleanup mentions. Reduce results before printing, exclude secrets and long injected memory/compaction blocks, and do not expose another host's session as a local `@session` link.
3. Inspect the live repository independently: `git status --short --branch`, `git log -1 --oneline`, relevant design/operating-condition documents, and source/test inventory. Include untracked files when the branch has no commits. Do not mistake a failed `git log` on an unborn branch for a missing repository or claim that files were committed. When asked whether earlier work was merged or lost, also run `git worktree list` and inspect the named branch refs, acceptance handoffs and launcher-selected source root. Feature branches can share one base commit while their substantive changes exist only in dirty working trees or hash-verified source compositions. Compare the active build's manifest and actual feature files against the accepted inputs before proposing a merge or rebuild; a Git merge of unchanged refs would omit that work. Distinguish committed Git merges from source composition explicitly.
4. Run the project's documented safe checks in the local/fake mode when practical. Report current pass/skip counts separately from historical results; use test collection or machine parsing for counts instead of counting progress dots. Do not invoke real payment, deployment, or other external side effects merely to answer a status question.
5. Give a short handoff: what exists, what was verified now, what remains unverified, and the exact next decision or gate. Distinguish local test success from production readiness and link the prior session when useful.

## Selecting a Repository from Backups

Before selecting, inventory nested projects across the requested backup tree, pruning dependency/build directories. Compare several candidates using actual source structure, tests, Git history, and representative implementation reads, not README ambition alone. Prefer a substantive implementation over a superseded prototype; explicitly flag backup age and alternative revisions. Include untracked source and projects with unborn Git branches: `git ls-files` alone can incorrectly make them look empty. Recovered worktrees may contain broken absolute `.git` pointers; inspect their files without repairing the backup. Report a shortlist and identify the selected repository before beginning the deep audit when the user requests that checkpoint. Keep all survey artifacts outside the backup and do not execute project code during selection.

### Phase 1: Broad Surface Scan

Search for every variant of the target concept across the entire codebase.
Cast a wide net in parallel — do NOT drill into any file on the first round:

```python
# Parallel searches for the concept and its semantic variants
search_files(pattern="approv", file_glob="*.py", limit=80)
search_files(pattern="confirm", file_glob="*.py")
search_files(pattern="telemetry|audit|observab|tracer|log_store|session_store")
```

Key principle: **search for stems, not exact words**. `approv` catches
`approval`, `approve`, `approved`, `approving`. `confirm` catches `confirm`,
`confirmation`.

### Phase 2: Directory Topography

Inventory the relevant source directories with `search_files(target='files')`.
File names and locations reveal the subsystem's structure before deep reading:

```python
search_files(target="files", pattern="*.py", path="tools", limit=100)
search_files(target="files", pattern="*observab*", path="plugins", limit=100)
```

Look for names and clusters that imply ownership:
- `tools/approval.py` → primary approval module;
- `tools/write_approval.py` → secondary approval path;
- `tools/slash_confirm.py` → separate confirmation mechanism;
- `plugins/observability/` → shipped observer integrations.

### Phase 3: Function Signature Extraction

Before reading implementation logic, use `search_files(target='content')` to
extract top-level functions/classes:

```python
search_files(
    target="content",
    path="tools/approval.py",
    pattern=r"^(?:async\\s+def|def|class)\\s+",
    limit=200,
)
```

This reveals the module API: entry points, internal helpers, and data classes.
Then use `read_file` around the matching lines rather than reading a god-file
blindly.

### Phase 4: Call-Site Inventory

Find all call sites across the repository with `search_files`, using a Python
file glob and excluding generated/vendor directories through the search scope:

```python
search_files(
    target="content",
    path=".",
    file_glob="*.py",
    pattern=r"invoke_hook|pre_approval|_pending_approvals",
    limit=200,
)
```

Group results by file to distinguish definitions, dispatch sites, tests, and
platform adapters.

### Phase 5: Depth Read of Critical Sections

Read the critical functions from top to bottom with `read_file(offset=..., limit=...)`.
Follow the pattern: read the docstring + first 30 lines, then jump to the
call-sites you found. Never read an entire large file — use offset navigation:

```python
# Read the docstring + entry point signature
read_file(path="tools/approval.py", limit=200)
# Jump to the gateway approval queue handler
read_file(path="tools/approval.py", offset=2419, limit=100)
# Read the post-approval hook fire point
read_file(path="tools/approval.py", offset=2525, limit=15)
```

### Phase 6: Cross-Reference Hook Definitions

When mapping plugin hooks or observability surfaces, locate the canonical hook
registry and every registration/invocation using `search_files`:

```python
search_files(target="content", path="hermes_cli/plugins.py", pattern="VALID_HOOKS", context=4)
search_files(target="content", path="plugins", file_glob="*.py", pattern="register_hook", limit=200)
search_files(target="content", path=".", file_glob="*.py", pattern="invoke_hook", limit=200)
```

Do not infer semantics from the registry alone. Read every relevant invocation
site to establish timing, payload enrichment, return-value handling, exception
behavior, and which runtimes bypass it.

### Phase 7: Build the Map

Synthesize findings into a structured document with these sections:

1. **Architecture Overview** — ASCII flow diagram showing layers in order
2. **Guard Layers** — table of each layer with file:line, bypassability, effect
3. **Entry Points** — every way the subsystem is invoked, with file:line and call chain
4. **Pending/Lifecycle** — state management: creation, resolution, timeout, cleanup
5. **Observability Surfaces** — every plugin hook, event, or log point
6. **Known Blind Spots** — areas the subsystem does NOT cover

### Phase 8: Cross-Codebase Portability Audit

Use when the task is "audit system X and decide what to port into target Y",
"compare repo A against repo B", or "which mechanisms transfer, which don't".
Same read-only discipline as the phases above, applied to two trees:

1. **Inventory both trees in parallel** (`search_files(target="files")`), keeping
   vendored/`__pycache__`/venv noise out. Read both READMEs + design docs first
   to capture the *claimed* architecture before touching implementation.
2. **Verify every README/design claim against implementation.** Grep for
   disabled code paths (`if False:`, commented-out calls), features gated off in
   the main loop, dead modules present but never imported, and explicit
   "Future Explorations / not implemented" sections in the README. A feature
   listed in the README is a *claim*, not evidence.
3. **Trace the actual orchestration loop** (main entry, game/sim loop) to learn
   which modules are really wired in, in what order, and which are only present.
4. **Per-system verdict matrix** — one row per mechanism, each with file:line
   evidence, using four buckets:
   - **adopt** — deterministic, schema-agnostic, portable as-is (protocols,
     analysis pipelines, batch harnesses);
   - **adapt** — concept worth keeping but mechanism must change (swap an
     LLM-narrative updater for event-driven logic, move agent state out of the
     hot path);
   - **defer** — depends on target capabilities that don't exist yet;
   - **reject** — violates target invariants, circular, unverifiable, or dead code.
5. **Extract contracts/data the target needs** — separate *authoritative*
   (schema/hash/snapshot: numeric matrices, structural stores) from *cold*
   (out-of-band logs: messages, plans, diaries, decision records). Name the
   exact stores and where they slot into the target's phase/cadence model.
5a. **Audit action survivability and conservation before proposing commands.**
   For every proposed action, trace the target field's complete lifecycle:
   write site, same-tick transforms, later automatic policy updates,
   aggregation/derivation, snapshot/hash inclusion, and conservation law.
   Distinguish independent balances from derived aggregates. A command that is
   overwritten next tick, mutates a derived field, or creates resources is not
   a feasible vertical slice even if the JSON schema accepts it. See
   `references/portability-audit-methodology.md`.
6. **Highlight weak methods with named confounds** (see the LLM-agent confound
   checklist in `references/portability-audit-methodology.md`) rather than a
   generic "this is unreliable" note.
7. **Close with a minimal vertical slice** — the smallest end-to-end system
   that proves the adopted contracts + protocol deterministically, without the
   rejected machinery. "Prove the data contract first, add the clever layer
   later, out-of-band."

## Evidence-Backed Content System Reviews

1. **Trace one representative claim end to end:** raw research → citation assignment → compiled data → active route/component → exported or rendered page. Inspect generated content when it is the product, even if generated implementation files are otherwise excluded from code review.
2. **Separate citation integrity from factual support.** Inspect keyword matching, arbitrary fallback sources, and generic `claimsAnchored` fields; an existing source ID proves a relationship in the schema, not that the source supports the sentence. Demonstrate a concrete attribution mismatch without claiming the underlying assertion is false unless independently checked.
3. **Run the actual validator across the complete exported dataset.** Count records programmatically, report failures separately from build/type-check results, and trace whether production invokes validation, merely logs failures, or blocks publication. Development-only checks do not establish a production gate.
4. **Verify content defects in the shipped path.** Check whether truncation, repeated passages, or misplaced campaign messaging survives into rendered/exported output before calling it reader-facing. Trace generator call sites before attributing current data to a legacy script.
5. **Compare operational claims with executable entry points.** Check launchers and deployment workflows against the documented agent architecture; distinguish stale instructions from demonstrated runtime defects. Report measured dataset/page counts rather than copying documentation counts.
6. **Separate engineering findings from editorial judgments.** Explain concrete mechanisms and cite file lines; do not infer author intent or site-wide partisan bias from a single profile. Close with the smallest improvements to provenance and publication gates, not automatically more agents.

## Dry-Run / Compiler Optimization Reviews

Freeze the workload contract before crediting speedups: fake weights may remove checkpoint loading without permitting removal of model stages, and a no-execution backend may still exist to exercise compilation. Compare the exact pre-change revision against the branch in temporary snapshots, not by reverting the source checkout. Check metadata parity as well as numerical outputs: input/output buffers, symbolic variables, accessed bytes, operation estimates, and generated program presence. Do not reuse post-lowering metadata extraction on pre-lowering IR without proving those operations exist at that stage. Add small differential contract tests when existing tests pass; report measured regressions separately from unmeasured full-workload latency and inferred maintainer intent.

## Read-Only Performance Audit with Temp Benchmarks

When the task is "find the processing jank in path X" (performance audit, not architecture map), keep the same read-only discipline but ADD MEASUREMENT. Complexity arguments are weak evidence; a 10-line temp harness that imports the real modules beats a grep-based guess.

1. **Verify the tree before trusting any baseline.** `git status --short` + `git diff` first: uncommitted WIP can break compilation (`go vet` catches it) and on-disk code can change between reads in a multi-agent session. If a file you read earlier now differs, re-read it — don't trust a stale snapshot. Baseline claims ("tests pass") apply to some commit, not necessarily the current working tree.
2. **Benchmark the REAL modules through untracked harnesses** (all deleted when done, listed as untracked artifacts in the report):
   - TS/React: a temp vitest spec inside the web `src/` — vitest resolves `@/` path aliases via `vite.config.ts`, so you import the actual production modules. Replicate the component's pure-function call sequence to measure per-render/per-flush cost.
   - Go: temp `zz_*_test.go` bench files inside each package (`go test -bench X -benchmem -run=^$`). For packages that don't compile, a standalone `go run ./.audit-bench/main.go` inside the module still imports `internal/*`.
   - Generate REALISTIC inputs: e.g. Go emits RFC3339Nano with 9-digit fractional seconds — verify `Date.parse` accepts them (it does in V8; 0.4 µs/parse) rather than assuming a format bug.
3. **Measure the derivation pipeline before blaming the renderer/canvas.** In live-dashboard stacks the per-flush recompute (windowing, stats, spacing sorts, repeated timestamp parsing) is typically the bottleneck; the draw loop and array copies usually are not. Keep a cost table with mean ms/iter and note the capacity/config that makes numbers explode (e.g. default 7,320-sample buffers vs 520 for panel-bound series: 25 ms vs 1.7 ms per render).
4. **End-to-end sanity in a real browser** where practical: run the app's mock/backend on an alternate port (never kill an unknown port occupant — use PORT/env overrides), clear localStorage to trigger first-run state, drive app stores via dynamic `import()` of the store module, then sample rAF deltas / canvas counts via the browser console.
5. **Deliverable**: prioritized file:line findings, each with a measured number or complexity argument, plus smallest-safe fixes that preserve behavior.

See `references/read-only-performance-audit.md` for the full harness recipe, pitfalls, and a worked cost-model example (Go collector → WebSocket/REST → React/Dither dashboard).

## Read-Only Repo Hygiene / Simple-Mistake Audit

When the task is "pull a repo and find the simple mistakes before a cleanup commit" (typo'd filenames, broken imports, committed junk), the fastest correct answer is a **programmatic import-resolution audit**, not eyeballing. This is the read-only discipline applied to *integrity* rather than architecture:

1. **Clone to a temp dir** (`/tmp/<name>`), never the user's project tree. Audit on `main`/default branch unless told otherwise.
2. **Run a resolver that checks EVERY relative import in every tracked TS/TSX/JS file** against the real file set. Correct resolution rules that WILL bite you (this is the hard-won part):
   - `./app.js` in a NodeNext TS backend resolves to `app.ts`/`app.tsx` (swap the extension, don't just append).
   - Extensionless imports (`./Footer`) in a Vite/React app resolve by appending `.ts`/`.tsx`/`.js`/`.jsx`.
   - Compare **relative paths to relative paths** — comparing an absolute candidate path against the relative real-file set silently flags everything as broken (or nothing as fixed). Normalize both sides through the repo root.
   - Resolve `dir/index.*` too.
3. **Then check the leftovers that are NOT import failures:** odd/typo'd filenames (non-`[A-Za-z0-9._/-]` chars), case-insensitive duplicates, files never imported by anything (dead or typo'd), and IDE/vendor junk committed to git.
4. **Verify claims against build config semantics.** A file can "exist" and still be dead weight: e.g. a committed env file with a comma in its name (`.env,production`) matches no Vite auto-load pattern (Vite only loads `.env.production`), so it's silently ignored in prod AND it escapes the `.gitignore` `.env` rule, which is exactly why it got committed. Anything that doesn't match a documented loader/ignore rule is a bug.
5. **Word-typo sweeps false-positive hard** (`defin` matches `define`/`definition`; `exist` matches `exists`; `teh` matches `the`). Use word-boundary regex and eyeball every hit. Filename typo hits were zero in the real session; the true finds were the naming/loader bugs, not spelling.
6. **Deliverable: a proposed cleanup commit, not changes.** List each item with its fix (rename X→Y and why it's currently broken, add ignore rule, remove committed junk), and explicitly separate "safe rename" from "deletion" (deletions need explicit user sign-off). Do NOT push or commit until the user approves — the default is plan-and-await.

Full working resolver script and a worked full-stack repo example live in `references/repo-hygiene-import-audit.md`.

## Pitfalls

- **Do not skip Phase 1 (broad search) for Phase 3 (reading).** Broad searches are cheap and catch unexpected code paths. Reading too early locks you into one mental model.
- **Keep generated/vendor paths out of the search scope.** Avoid `venv/`, `node_modules/`, and `__pycache__/` noise by choosing a precise `path` and `file_glob` in `search_files`.
- **Do not edit during the discovery phase.** Use `read_file` and `search_files`; move into an explicitly separated prototype/remediation phase only when the user requested an artifact.
- **File:line references must point to the actual commit.** Document the commit hash at the top of a reference file so future readers know which version was mapped.
- **If a signature search misses definitions, broaden the regex and inspect neighboring modules.** Decorators, indentation, generated wrappers, or dynamic registration can hide the obvious shape.
- **When a search returns zero results, try semantic variants and stems.** Search for `confirm`, `permit`, `allow`, `gate`, `block`, and `deny`, not only the feature's public name.
- **Contextvar vs threading.local vs os.environ matters for concurrent systems.** When mapping session identity, check which mechanism is used — it determines whether the system is safe under ThreadPoolExecutor executors.
- **Hook names do not prove scope or timing.** Trace the invocation site. Turn-level LLM hooks may omit auxiliary calls, and a pre-tool hook can still run before an inner approval gate.
- **Do not infer a complete lifecycle from prompt events.** Clean calls, hard blocks, allowlists, headless policy, teacher-only decisions, retries, and fallbacks may bypass them. Build a per-path capture matrix with explicit blind spots.
- **For observer POCs, prove non-interference and the storage path separately.** Callbacks return no directives, telemetry uses bounded non-blocking emission, redaction happens before IPC, ambiguous joins remain unjoined, and a synthetic E2E record is queried from the final bulk format.
- **Adversarial review belongs before closeout, not after it.** Exercise rotation boundaries, crash recovery, compressed streams, credential quoting, pseudonym-key defaults, exact correlation, and process/config cleanup; then rerun verification after fixes.
- **A README is a claim, not evidence.** In portability audits, always grep for disabled paths (`if False:`), main-loop gates, dead modules, and explicit "future work" sections before crediting a feature. Features that are merely *present* but never wired into the orchestration loop should be marked as such in the matrix.
- **Scale and determinism are portability filters.** A mechanism that works at 7 entities with per-entity Python objects or nondeterministic LLM calls may still be a good *concept* but a rejected *mechanism* for a dense-array, hash-identical, high-entity-count target. Judge each system against the target's stated invariants (storage model, RNG/hash contract, parallelism-ownership rules), not the source repo's.
- **Name the confound, don't just call it weak.** For LLM/self-report systems, state the specific failure mode (self-reported ground truth, judge reading the same text it cannot verify, parse-success-as-capability, circular feedback between the measured quantity and the model's own context). See the checklist in `references/portability-audit-methodology.md`.

## Reference Files

- `references/legacy-intelligence-recovery.md` — Recover relocated/WSL intelligence projects, distinguish designs from stubs, verify dormant corpora read-only, and identify safe decision-model reuse.

- `references/dsh-runtime-suitability.md` — DeepSeek Harness portability audit: custom profile versus agent runtime, SDK carrier semantics, minimal-profile shell privileges, HMR defaults, and source-inspection versus executable proof.

- `references/hermes-approval-observability-map.md` — A worked example: complete approval lifecycle + plugin observability surface for the Hermes Agent codebase, generated from a read-only discovery session at commit 4281151ae.
- `references/non-invasive-observer-prototype-checklist.md` — Checklist for observational plugin/proxy collectors, privacy-safe correlation, spool recovery, transparent proxy semantics, and synthetic E2E verification.
- `references/portability-audit-methodology.md` — Recipe for cross-codebase portability audits: verdict-matrix template, claim-vs-implementation verification, authoritative-vs-cold contract extraction, the LLM-agent confound checklist, and a condensed worked example (AI_Diplomacy → nation simulation).
- `references/ts-to-python-parity-porting.md` — The executable half of a portability audit: golden differential parity harness for byte-identical TS→Python ports (corpus + dumper in the source repo → committed goldens → test_parity), the yarl raw-normalization trap (why a WHATWG-lite layer is needed), empirically pinned Node URL behaviors, Python Unicode/percent-encoding gotchas, and discord.py 2.7 porting notes (`Message.edit(suppress=True)`).
- `references/read-only-performance-audit.md` — Full recipe for measuring a hot data path without editing tracked files: untracked vitest/Go bench harnesses, realistic-input generation (RFC3339Nano 9-digit timestamps), pre-flight tree verification, and a worked cost model (Go collector → WS/REST → React/Dither, 24.7 ms @7,320 vs 1.7 ms @520 per render).
- `references/repo-hygiene-import-audit.md` — Recipe for "pull a repo and find the simple mistakes before a cleanup commit": the working import-resolution auditor (with the 4 resolution rules that cost iterations to get right), odd-filename / dead-file / committed-junk / loader-semantics passes, and a worked full-stack repo example.
