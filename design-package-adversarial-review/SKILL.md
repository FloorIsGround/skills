---
name: design-package-adversarial-review
description: Use when auditing a design/docs package, or a PR's integration surface (docs/UI/health checks vs implementation/tests), against live code.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [design-review, adversarial-audit, schema-validation, docs-claims, feasibility]
    related_skills: [paper-claim-audit, fan-out-delegation]
---

# Design / Documentation Package Adversarial Review

## When to use

Task is "adversarially review this completed design package / docs / world-design
options for correctness, completeness, feasibility", where the target is a
directory of design markdown + JSON schemas + example fixtures that claims to be
grounded in a live repository (and sometimes in a referenced external checkout,
e.g. `/tmp/SomeProject`). Read-only: do not edit the package. The deliverable is
ranked findings with exact paths and concrete patches.

## Core principle

A design package is a web of claims, and all three kinds must be verified
mechanically, never taken on authority:

1. claims about the **live repo** ("the current codebase already supports X");
2. claims about a **referenced external checkout** ("project X's `foo.py` does Y");
3. claims that its **own schemas/examples satisfy its own prose**.

A package's "Status: design scaffold, not implemented" disclaimer excuses missing
*code* mechanisms; it does NOT excuse false statements about code that exists
(yours or a referenced project's).

## Workflow

1. **Inventory** every file (md, schemas, examples); read all markdown first to
   extract the claim surface.
2. **Verify claims about the live repo.** For each "current codebase fit /
   already supplies X" claim, open the named source file and grep for the exact
   mechanism/field. Confirm or refute with the actual line. Also verify
   cross-referenced repo docs (phase graphs, schema docs, architecture docs)
   actually say what the package quotes them as saying.
3. **Verify claims about referenced external checkouts.** If the package cites a
   local checkout, grep the actual files for every claimed field, method, and
   file responsibility. This is where "invented current functionality" hides:
   e.g. a doc claims `agent.py` "stores objectives, relationships history,
   private messages, declarations, strategic plans" but the class fields are
   `goals`, `relationships`, and journals. Also run `git remote -v` on the
   checkout so the cited URL matches the actual origin.
4. **Validate examples against schemas mechanically.** `python3` +
   `jsonschema` `Draft202012Validator` over each example↔schema pair, plus a
   recursive `$ref` walk for schema self-consistency. State "VALID" explicitly —
   a clean validation result is itself a finding worth reporting.
5. **Scale-consistency check.** Compare every numeric value in example fixtures
   against the codebase's unit constants (money scale, basis-point ranges,
   population bounds). This catches fixtures off by orders of magnitude (a
   "treasury forecast" 5 orders below actual country magnitudes, a "grant" of 50
   whole units vs 260e9 micro/day maintenance). Flag undefined payload units
   (e.g. `amount_minor` where the schema's `payload` is an untyped object).
6. **Invariant-conflict check.** For each scenario/generator parameter in the
   examples, ask: does applying it break a `validate()` / structural invariant
   in the code? Classic catch: a scenario's `initial_treasury_multiplier` cannot
   be applied to the country treasury alone when the code enforces
   `country.treasury == Σ owned region budgets` — only scaling region budgets
   keeps validation green, and the package never says so.
7. **Schema/prose mismatch.** Enumerate the record types / proposal fields the
   prose requires and diff against schema enums and `required` arrays. Frequent
   catches: ledger schemas with no `message_received` / `commitment_transition`
   / `command_accepted` record types while the prose documents exactly those;
   proposal schemas missing prose-required start/end, conditions, signatures.
   Check both directions: prose → schema (missing record types) and schema →
   prose (fields the schema requires that prose never defines).
8. **Deterministic replay design check.** Look for rules that contradict each
   other at campaign scale: "checkpoint only at clean pre-decision boundaries
   with no queued command pending" vs a schema permitting arbitrarily
   future-dated `effective_tick` (a pending queue survives the checkpoint);
   "only new mechanism needed is a command queue" vs scenario generator
   parameters the generator doesn't accept; observation-determinism gates vs
   observations that include non-authoritative memory. When the package
   distinguishes scripted vs replayed counterpart policies, verify a replay
   fallback rule exists for branches that invalidate old actions.
9. **Sequencing / scope check.** Dependency graph vs gates: does each phase's
   gate reference mechanisms the plan never defines? Unbounded-scope red flags
   (markets "grow without bound", "all-LLM population") and whether the plan
   explicitly gates them.
10. **Link / citation check.** Relative links resolve; arxiv IDs verified via
    `https://export.arxiv.org/api/query?id_list=...` (grep `<title>`); cited
    repos match the remote of any local checkout.
11. **Rank** blocker/high/medium/low with exact file path + section/line and a
    **concrete patch** for each; state explicitly when there are no blockers or
    highs. Lead the summary with the verdict, then findings; include a short
    "verified-correct" list so the reader knows claims were actually checked.
12. **Treat the review as a completion gate.** When the review runs through a
    background/delegated worker, continue drafting and running non-destructive
    checks, but do not publish, commit, or tell the user the package is final
    until the review status is complete and its findings are incorporated. An
    asynchronous review that returns after the final claim is a failed gate,
    even if a later follow-up repairs the docs.
13. **Close the loop after patches.** Re-run schema↔example validation, semantic
    regression probes for the exact false/obsolete strings, citation checks,
    relative-link checks, repository lint/tests, and `git diff --check`. Commit
    review corrections separately when preserving the audit trail is useful.

## UI / status-string and test-coverage checks (integration & UX audits)

When the target is a live product surface (settings pages, provider status,
health checks, first-user setup flows) rather than a design doc, add these
mechanical checks:

1. **Trace user-visible strings to their source.** Grep the exact string a user
   reported (or any suspicious status copy) across the repo. Determine whether it
   is a *fallback default* in a formatter (`detail: provider.message ?? "…"`)
   rather than a server-authored message. Then trace what server state triggers
   the fallback: which probe path returns `status:"ready"` with
   `auth.status:"unknown"` (or no message at all)? The bug is usually the semantic
   gap — `"unknown"` (never checked) rendered as "could not be verified" (checked
   and failed), or a probe that just succeeded while the UI implies a failed
   security check.
2. **Check test coverage on BOTH sides of the contract.** A misleading string that
   shipped means: the formatter file has no test, and/or the server probe test
   asserts `status`/`version`/`models` but not the `message`/`auth` fields that
   drive the UI. Report each missing side separately with file:line.
3. **Generalize to siblings.** After finding a defect shape (e.g. `ready` +
   `auth: unknown` + no message), grep sibling implementations for the identical
   shape — one fix often covers N providers/components. Say so explicitly.
4. **Use local run artifacts as evidence.** If a smoke test / manual run left
   artifacts (SQLite state, provider logs, marker files), read them read-only to
   prove the *functionality* works — then separate "works in practice" from
   "misleading presentation". Distinguish the two in the verdict; a green
   end-to-end run and a wrong status line can coexist.
5. **Verify security-posture claims mechanically.** When a doc claims a capability
   is "blocked / never used / not implemented" ("does not mint a credential"),
   grep the implementation for the actual mechanism. Docs written against a
   pinned protocol revision often lag code that already implements the full
   lifecycle (negotiate → mint → scope-verify → revoke).

## Build/test orchestration audits (false-green gate auditing)

When the target is a test harness, CI matrix, or build pipeline ("profile X
passes", "the matrix is green", "artifacts are verified"), the review question
inverts: find the ways a **green result can be wrong**. Mechanical checks:

1. **Enumerate every term of the PASS decision.** A gate like `exitCode==0 &&
   statusFile=="PASS" && requiredSuites⊆observedSuites` is only as strong as its
   weakest term. For each term ask: does it fail closed or fail open? Classic
   fail-open terms: a status file read from a path that can be *stale* (verify
   the clean task actually runs before the reader), presence-only suite checks
   that count a suite as "observed" even when all its tests failed (present-only
   gates are presentation — the status term must carry the real behavior gate),
   and wrapper exit codes that don't propagate child failures.
2. **Grep declared-but-unverified inputs both directions.** Systems declare
   things they never check: mods declared in a profile but never cross-checked
   against runtime `loadedMods` (a client-only or incompatible mod silently not
   loading still yields green when the other mods' suites pass), flags passed but
   never read (`-Pflag=true` with zero consumers — grep the flag name), profile-
   declared scenarios/benchmarks never forwarded to the child runner (docs
   promise per-profile subsets that no-op at runtime).
3. **Verify name/suite matching against real runtime artifacts, not assumed
   formats.** Before trusting a "required suite prefix" gate, read one actual
   emitted report (XML/JSON) from a live run and confirm the prefix extraction
   matches (e.g. Fabric gametest XML testcase `name="suiteprefix.method"`).
4. **Check artifact freshness, not just existence.** A version-pinned local jar
   path silently tests a *stale* build after the source changed; a glob resolves
   to multiple after a version bump (hard fail). No hash/mtime cross-check
   against the producing build = stale-artifact false-green.
5. **Timeout/cleanup paths leak resources that corrupt later runs.**
   `process.destroy()` on a launcher does not kill forked children (a JavaExec/
   gradle child JVM can orphan, holding locks/RAM); kill the process *group* or
   `process.toHandle().descendants()`. Also check: does one profile's exception
   abort the whole matrix before the summary is written?
6. **Scheme/security enforcement is only as wide as its widest hop.** HTTPS
   checked on the declared URL while `setInstanceFollowRedirects(true)` permits
   https→http hops — separate integrity (hash pin, usually holds) from
   confidentiality (downgraded in clear) and report both.
7. **Confirm isolation claims with live processes.** `ps aux` for the child +
   forked server JVMs, and read the per-run dirs (mods/, manifests,
   environment.json). "Fresh JVM per profile" and "clean mods dir" are provable,
   not trustable.

## Benchmark / gate / record-replay infrastructure audits

When the target is benchmark engines, regression gates, baseline promotion, or versioned
record/replay subsystems, review for **false greens and gate-integrity holes** — these are
the patterns that make CI look green while measuring nothing:

- Promotion gates that check only `status=="PASS"` and ignore `authoritative`/`mode`/settings
  (non-authoritative smoke runs become immutable gates).
- Cross-mode baseline comparisons that never verify the baseline's own settings
  (opsPerSample mismatch → ratio ≈ 0.1 → always PASS).
- Authority flags read in code but not forwarded by the task layer — unreachable from the
  documented CLI means every real run is non-authoritative.
- The only registered fixture can't fail its own gate, and the pipeline was never run
  end-to-end — prove with live artifacts (a `{}` placeholder report + existence-only task
  checks = hard false green).
- Self-referential oracles: expected values generated by the same handler under test;
  tautological channels (expected==input); benchmark handlers that return `expected`.
- Cap-violation leaves a codec-valid partial artifact that passes validation and promotion;
  zero-event artifacts are valid and promotable.
- Timing contracts: `tickLimit` doesn't bound synchronous work on a blocked server thread
  (hang, not fail); redundant/inconsistent gates (`minSpeedup=0.95` ⟺ ratio ≤ 1.0526,
  tighter than documented `maxRegressionRatio=1.10`); p95 degenerating to max for n<20.

### In-game tick-level measurement audits (live-server MSPT/TPS designs)

When the benchmark measures real server ticks, add the tick-specific checks on top of the
gate audit — these are the ways a tick benchmark looks valid while the numbers lie:

- **Boundary alignment**: arm/disarm driven from an in-tick callback (GameTest `runAtTick`
  fires AFTER the world tick and after START_SERVER_TICK) captures a partial first sample and
  lags scheduled actions by one tick. Arm/disarm must be on the server-tick events; sample
  count must equal the policy exactly (truncation = INVALID).
- **In-window pollution invisible to cross-validation**: per-tick autosave (1.21.1: every
  `max(300, 100×tickRate)` = 2000 ticks, inside `tick()`), GC pauses, chunk gen. When the
  polluter sits inside the SAME boundaries as the reference measurement (raw tick events and
  Spark MSPT share START/END_SERVER_TICK), the "they agree" correlation check cannot detect
  it — both inflate together. Suppress/account for the polluter and assert its absence.
- **Rolling vs exact windows**: time-windowed aggregates (Spark 10s/1m/5m) cover different
  sample populations than an N-tick exact window. Like-for-like comparison only; state window
  coverage on every derived number; never label a partial window as sustained.
- **Provider API semantics**: verify throw-vs-null (`SparkProvider.get()` throws
  `IllegalStateException`), windowed averages vs snapshots (CPU stats), cumulative counters
  (GC since start) against the pinned artifact/docs — not the design's prose.
- **Constant-overhead dilution**: fixed per-tick framework/provider overhead biases
  candidate/reference ratios toward 1.0 (masks regressions). Demand a sensitivity check —
  injected known-delay workload must move MSPT by the injected amount — not just a no-op
  noise floor.
- **Environment-gate coverage**: flag missing compared fields (artifact hashes, JVM flags,
  CPU model, world seed, sim/view distance, policy counts) and invocation paths that silently
  produce different environments (profile `jvm:` args forwarded by the matrix runner but
  dropped on direct runs).
- **Workload actually does work**: AI-disabled spawners, mob cramming (max 24/block),
  entities outside simulation distance, unpinned `level-seed` — each can make the workload
  measure nothing while counters look plausible. Demand live counters > 0 and pinned seeds.

Full checklist with concrete file:line catches: `references/benchmark-gate-and-replay-audit.md`.
Tick-level worked case (tps-mspt-measurement review, MC 1.21.1 + Spark): `references/in-game-tick-benchmark-review.md`.

## Release-gate re-audits (verify prior fixes, report only blocker/high regressions)

When the task is a final read-only gate on uncommitted milestone work *after* an
adversarial fix round ("confirm prior critical/high findings are resolved; identify
only blocker/high regressions with exact file:line evidence; return SHIP/BLOCK"):

1. **Prior review results are context, not proof.** Re-derive every claimed fix from
   the current working tree (`git status` + `git diff` + the file itself). New files
   are often untracked (no diff to inspect) — read them in full.
2. **Run the fast non-Minecraft suite** (`./gradlew test --offline`) and read the
   results-XML totals. Green tests prove which rules are *locked in by tests*; a rule
   with neither enforcement nor a test is where the surviving gap hides.
3. **Validation-asymmetry grep.** When every sibling name type is sanitized (profile
   name, baseline name, regression name all match `[a-z0-9._-]`-style patterns) but
   one is only null/blank-checked, the odd one out is the finding — especially when
   it feeds a filesystem path (install dirs, cache keys).
4. **Prove suspected code-level vulnerabilities empirically**, don't assert from
   reading. Compile a scratch probe against the repo's own built classes
   (`build/classes/java/main` + dependency jars via
   `find ~/.gradle/caches -name "<dep>.jar"`). Find the JDK Gradle actually uses via
   `ls ~/.gradle/jdks/` — system `javac` is frequently absent while `java` exists
   (JRE-only install). Craft inputs that satisfy validation gates *upstream* of the
   vulnerable line (a declared-id == jar-id gate means the probe jar's
   `fabric.mod.json` must carry the malicious id to reach the path build).
   **Normalize paths before judging escape** (`toAbsolutePath().normalize()`): an
   unnormalized `run/mods/../../x` string looks contained but resolves outside.
   Run the probe in /tmp, then delete it. A demonstrated escape in a named focus
   area (e.g. artifact-ID safety) blocks the release even when exploitability is
   constrained and everything else is resolved.
5. **Stale live-run artifacts are evidence, with a caveat.** Old build outputs
   (matrix dirs, XML/JSON reports) verify end-to-end naming/format compatibility
   against the real runtime; a *missing* summary file proves the last live run never
   completed. Label them as snapshots from an earlier state, not the current tree.
6. **Verdict shape:** SHIP/BLOCK + blocker/high list (exact file:line, why, one-line
   fix) + confirmed-resolved list + non-blocking observations (dead flags, unused
   properties, inconsistent null-guards).
7. **Sidecar-detail files must not be able to move the pass/fail signal.** When rich
   failure details are written separately (a `parity-failures.json`-style sidecar merged
   into an authoritative `failures.json`), verify in order: (a) the in-game/runtime
   writer FAILS the authoritative test whenever the detail list is non-empty; (b) the
   merge fires only when the authoritative report already carries a failure for the
   matching suite (enrich with `putIfAbsent`, consume once); (c) the `failed` count
   derives solely from authoritative failures — the sidecar can neither inject nor zero
   them; (d) malformed/oversized sidecars throw and fail the conversion loudly
   (fail-closed). Prove the suite-name mapping against one real emitted report, not the
   assumed format.
8. **Defaults keyed on the requested task, verified at both layers.** "Promotion
   defaults to full/authoritative when the flag is omitted" is a two-layer claim: the
   Gradle default (`providers.gradleProperty(...).orElse(defaultKeyedOnTaskName)`) AND
   the promotion CLI re-validating `mode`/`authoritative` on the OUTPUT report. Verify
   both; also verify freshness (the run task deletes report+run dirs) so "defaults to a
   fresh run" holds.
9. **Stale-docs re-hunt across ALL repos in the change set, not just the fixed one.**
   Re-grep every repo for the stale vocabulary (`stub|staged|placeholder|later|not
   implemented|unimplemented`) and cross-check each hit against code. A line that
   contradicts its OWN file's checklist is the fastest staleness proof. One unmet
   criterion in a stated audit list = BLOCK with exact file:line, even when every other
   criterion and all live evidence pass.

## Dependency-removal / renderer-consolidation audits

When the change is "delete renderer/library X, make Y the sole implementation"
(renderer swap, dual-path removal, dependency purge), the review target is what the
consolidation **dropped by accident**, not the user-decided removals:

1. **Whole-repo case-insensitive sweep** for the removed tech name — src,
   package.json AND package-lock.json (deps can linger in the lock), plus the
   preference/config surface (`$renderer`, `initRenderer`, `setRenderer`, env vars,
   localStorage keys) as separate greps. Confirm tracked status (`git ls-files`,
   `git check-ignore -v`) before flagging doc hits — gitignored scratch notes are
   not findings.
2. **Diff deleted vs surviving implementation** (`git show HEAD:<deleted>` vs the
   merged file) to find what the merge silently dropped — classic catch: the old
   component's per-graph connection-status empty-state overlay vanished, leaving a
   silent blank canvas for bound-but-empty panels.
3. **Orphaned-export / written-but-unread store hunt.** After removing a feature's
   only consumer, exported helpers and stores (`$revision`, `$annotations`) go dead.
   Distinguish accidental orphans from intentional retention by grepping TESTS: a
   helper still tested is a documented follow-up; zero-ref one is cleanup debt.
4. **Validate identity-based `useMemo` optimizations against the store's actual
   mutation semantics** — read the buffer append path (new object on accept ⇒
   identity retained ⇒ optimization sound). Never trust the comment's authority.
5. **Grep the edited doc files** for surviving pre-removal vocabulary ("stale bands
   are visible" left in a README the diff touched) — untouched files are the easy
   hunt, touched-but-missed lines are the real find.
6. **Re-run typecheck + tests yourself**; parent claims are context, not proof.
7. **Respect the intended-removal boundary**: selector UI, preference storage, and
   dep removal are user-decided — flag only accidental drops and false doc claims;
   a known-limitation comment in the component header that discloses what isn't
   drawn yet is correct, not a finding.

Full checklist with worked-case file:line evidence:
`references/renderer-consolidation-review.md`.

## Backend contract audits (REST/WS implementation vs frozen docs + client types)

When the target is a backend implementation (Go/Python REST/WS server, ring buffers,
collectors) that must satisfy frozen protocol docs AND a TypeScript client's contracts
(docs/schemas/*.md + web/src/lib/types.ts + client code):

1. **Read order: normative docs first, then client types, then implementation.** Docs
   are the checklist; TS types show what consumers actually rely on (and optional/
   fallback fields that mask server omissions); implementation is the evidence.
2. **Verify behavior, not shapes.** Grep the implementation for every documented error
   code, query param, and frame field — confirm each is actually emitted/consumed
   somewhere. A code present in docs+TS that no server path ever sends (`not_found`)
   is a dead claim.
3. **Echoed-but-ignored params.** A response field built as `q.Get("resolution")`
   round-trips garbage verbatim and proves the param is decorative. Validate it, or
   add a `truncated`/coverage flag when a bounded buffer silently under-covers the
   requested window (ring cap vs 24h query).
4. **Method/status validation.** Go `http.ServeMux` patterns match ANY method — every
   handler without an `r.Method` check returns 200 for POST/DELETE on GET endpoints.
5. **Route catch-alls swallow other documented endpoints.** A `/prefix/` handler that
   treats any suffix as an ID will serve e.g. `.../annotations` as a history query for
   a bogus ID. Route documented-but-unimplemented suffixes explicitly.
6. **Zero-value serialization in partial frames.** `time.Time{}` encodes as
   "0001-01-01T00:00:00Z"; bare `int` fields encode 0 — replay/partial replies leak
   both without `omitempty`.
7. **uint64 → JS number.** JSON numbers above 2^53 silently round in JS. Telemetry raw
   counters (ifHCInOctets) cross 2^53 in days at ≥40 Gb/s; sequence counters are safe.
   Fix pattern: string mirror field, TS prefers exact.
8. **Trace the data producer before trusting a counter's meaning.** If the collector
   emits a sample every poll (incl. timeouts), ring sequences are contiguous and a
   sequence-gap `missing_count` is ~always 0 — contradicting a doc that says it reports
   timeout/stale intervals. Read the emit path, not the counter.
9. **WS hub concurrency.** `close(send chan)` in broadcast/disconnect racing
   reader-goroutine blocking sends is a send-on-closed-channel panic (kills the whole
   process). Reader sends must be non-blocking with a `select` on `stopCh`.

Full worked case with file:line evidence: `references/backend-contract-audit.md`.

## Flaw taxonomy (check each dimension)

- contradictory recommendations (two docs recommend incompatible sequences)
- missing mechanisms (prose promises a mechanism no schema/plan defines)
- invented current functionality (false claims about existing code)
- deterministic replay flaws
- schema/prose mismatch
- unbounded scope
- weak causal design
- bad implementation sequencing
- broken links
- claims not adequately caveated

## Pitfalls

- Schema validity ≠ semantic validity: examples that pass JSON Schema can still
  have implausible magnitudes or unitless payloads.
- A claim "file X stores Y" is verified by grepping X for the fields — never by
  the citing doc's authority.
- Generator parameters that alter initial state collide with hard validation
  invariants more often than expected; scaling the derived field alone breaks
  the invariant.
- Determinism designs that defer "the command queue must be snapshotted" while
  allowing future-dated commands leave a replay hole in the very first slice;
  flag it even if the doc says "later".
- Verify citation IDs and repo URLs rather than trusting them — a fabricated
  arxiv ID is a finding, but verify against the arXiv API before calling it one.
- A delegated adversarial review is not merely advisory if it was dispatched as
  the final quality gate. Do not commit/finalize while it is still running;
  otherwise its most valuable corrections arrive after the package has already
  been represented as complete.
- After fixing findings, do not rely on the pre-review test run. Revalidate the
  changed schemas/examples and use a small regression scan for the exact stale
  claim names, obsolete units, or enum values the review caught.
- A formatter fallback string is the last line of defense: the moment a
  server/component returns `ready` without a message, the generic fallback
  becomes the user-facing truth. Any status path that omits `message` while a
  UI default exists is a latent misleading-UI bug — flag it even if today's
  probe happens to supply copy.
- `unknown` ≠ `failed` in status enums. Any rendering that equates "not checked"
  with "could not be verified" is a semantic lie users read as a failed security
  check. Also flag "checking" states rendered as warnings ("Needs attention").
- A timing-calibration fix (e.g. "derive the display window from sample cadence
  via a short first fetch") fails silently when the initial window yields <2
  samples: calibration is undefined, no expansion triggers, and the underfill
  only *appears later* once live data reveals cadence. Verify the
  "no calibration data" fallback, not just the happy path.
- When a fix adds a second request (expanded fetch, retry, follow-up), check
  the failure-mode regression: if the second request fails and the first
  response is discarded, the new code renders *less* than the old code did
  (partial-but-something → nothing).
- For fetch/backfill/window fixes, verify server-side semantics mechanically:
  a client `resolution`/`window` param may be echoed-but-ignored, and retention
  math must use the actual server ring/capacity, never the client doc comment.
- A fix that routes frames by a mutable "pending <request>" marker (e.g.
  replay-reply snapshot frames vs authoritative snapshots) is a classification
  race in disguise: check whether ANY frame of that type consumes the marker
  (not just the intended reply), whether two frames of the type can be in
  flight per series, and whether global clears (e.g. `buffer_rotated`, no
  series_id) wipe markers while a reply is in flight. Do the ordered-stream
  analysis against the server write path before calling it a regression — the
  misroute may converge to by-design behavior (rotation re-snapshot wipes
  anyway). Severity differs by direction: reply→authoritative merge = history
  wipe; authoritative→reply merge = stale data kept one frame, self-heals.
- Delegated reviews of uncommitted work: the working tree can mutate mid-review
  (the parent iterates on findings). Re-capture `git diff` + `git status` at the
  end, re-run tests/typecheck on the final state, and state in the report that
  the tree changed under you.
- Build-artifact listings are snapshots, not guarantees: a concurrent `clean`/rebuild can
  delete the exact report/artifact files you just enumerated (search listing succeeds, the
  read one call later fails with "File not found"). Regenerate evidence via the fast
  verification path (unit tests, task graph) and prefer retained run logs as behavioral
  evidence over build outputs a clean can wipe.
- Verify "fails loudly" guard claims on EVERY task path, not just the primary one: a
  `-Pselector` rejection wired only into the main task silently no-ops on sibling tasks
  (`./gradlew build -Ptarget=x` exits 0 while docs claim it "deliberately fails"). Grep
  the build script for where the guard is attached, then run one sibling path to prove
  the docs overreach.
- A PASS gate composed of N checks is only as strong as its weakest term: enumerate the
  terms and prove each fails closed (stale status files surviving a clean, presence-only
  suite checks, wrapper exit codes that don't propagate child failures).
- "Declared" ≠ "verified": cross-check declared inputs (mods, scenarios, flags) against
  runtime evidence (loadedMods, child command line, emitted reports). Dead flags with
  zero readers and declared subsets that no-op in children are findings, not trivia.
- Suite-name gates depend on the report's actual naming — read one real emitted report
  before trusting the prefix extraction.
- Version-pinned artifact paths go stale silently; a hash/freshness cross-check against
  the producing build is the only guard against testing an old artifact.
- Killing the launcher doesn't kill forked children: a timeout that `destroy()`s only the
  parent process can orphan the actual workload (server JVM keeps locks/RAM and poisons
  later runs).
- System `javac` may be absent while `java` exists (JRE-only install); the JDK Gradle
  downloaded lives under `~/.gradle/jdks/<name>/bin/` — use its `javac`/`java` for scratch
  probes against `build/classes`.
- A scratch probe blocked by an upstream validation gate proves nothing about the
  vulnerable line: craft inputs that pass the gate (e.g. a jar whose `fabric.mod.json` id
  equals the malicious declared id) so execution actually reaches the path build.
- Sidecar files must never inject or remove failures: the authoritative XML drives the
  `failed` count; the sidecar merge fires only alongside a real authoritative failure for
  the matching suite; a malformed sidecar must fail the conversion, not be ignored.
- Doc-staleness proof needs no external authority: a line that contradicts its own file's
  checklist (e.g. "integration staged in <mod>-tests/" next to a milestone list marking it
  DONE) refutes itself — that is a finding on its own.
- Oversized shell one-liners (loops + greps + heredocs) can trip the terminal's hardline
  parser blocklist mid-audit; keep terminal commands small and put multi-step logic in
  execute_code.

## Deliverable shape

Ranked findings: blocker/high/medium/low. Each finding carries exact file path +
section/line, why it matters, and a concrete patch (rewrite text for prose
findings; enum/field additions for schema findings). Explicitly say when no
blocker/high issues exist. Include the verified-correct list so positive checks
are distinguishable from unexamined claims.

## Worked example

`references/nation-sim-design-package-review.md` — a full worked review of an
agentic-world design package against a live nation-sim repo and an
AI_Diplomacy checkout, showing each checklist item with the concrete catch.

`references/large-pr-ux-audit-worked-example.md` — a worked PR-integration/UX audit:
tracing a misleading provider-status string from UI fallback to server probe to
test coverage, using smoke-test DB artifacts as evidence, and catching a stale
security-posture doc. Includes reusable techniques (read-only sqlite via python3,
base..HEAD diff when the PR head SHA is not a local ref, sibling generalization).

`references/large-pr-security-audit-worked-example.md` — the security-angle companion
for the same PR: command/path injection, auth/boundary, subprocess env
propagation, remote-gateway trust, secrets, SSRF/path traversal, approval bypass.
Includes the distilled agent-provider-integration security checklist (env-breadth
first, endpoint fail-closed assessment, capability-gated RPC auth scoping,
mutation operationId fences, signed-TTL asset serving with O_NOFOLLOW + canonical
realpath containment, approved-roots for gateway-supplied paths). Use it whenever
a PR wires an orchestrator to an external agent runtime/gateway (Hermes
Serve/ACP, Codex app-server, MCP).

`references/large-pr-adapter-review-methodology.md` — the server-side
correctness/architecture companion for reviewing a large PR's new provider
adapters, wire clients, and migrations (read-only, file:line + severity
deliverable). Covers the base..HEAD fallback when the PR head SHA is unfetchable
(`git merge-base --is-ancestor <base> HEAD` first), migrations-first reading
order and huge-file outlining (`Effect.fn` grep), the tool-output elision trap
(verify suspicious bytes with `od -c` before reporting source corruption —
display layers can elide identifiers near sensitive tokens), and the
serialized-dispatch check before claiming event races in streaming clients.

`references/adaptive-window-history-review.md` — reviewing client
history/backfill/window fixes (worked case: the snmp-traffic-monitor 25%-fill
underfill fix). Covers cadence-discovery sufficiency (<2 samples in the first
fetch = silent calibration failure), retention math vs the actual server ring
capacity, echoed-but-ignored `resolution` params, failure-mode regressions from
added requests, monotonic window promotion across panels, and ms-vs-point-count
units at the client/server boundary.

`references/renderer-consolidation-review.md` — reviewing a "remove renderer X,
keep only Y" consolidation diff (worked case: snmp-traffic-monitor uPlot → Dither
Kit sole-renderer switch on feat/dither-kit-proto). Covers the whole-repo
case-insensitive sweep of removed tech names incl. package-lock and env/localStorage
surfaces, gitignored-scratch-vs-tracked-doc discipline, deleted-vs-surviving diff
to catch the silently-dropped empty-state overlay, orphaned-export and
written-but-unread-store hunts (tests distinguish intentional retention from dead
code), useMemo-identity-vs-store-semantics verification, stale docs inside edited
files, and the intended-removal boundary (selector/preference/dep removals are
user-decided, not regressions). Verdict shape: severity + file:line, explicit
"no blockers", verified-clean list.

`references/benchmark-gate-and-replay-audit.md` — reviewing benchmark engines,
regression gates, baseline promotion, and versioned record/replay subsystems
(worked case: M3/M4 of a Minecraft systems-test harness). Covers the
false-green checklist: status-only promotion gates, cross-mode baseline
comparisons, authority flags unreachable from the CLI, unexercised gates proven
via `{}` placeholder reports, self-referential record/replay oracles, promotable
cap-truncated partial traces, non-binding `tickLimit` for synchronous work,
redundant/inconsistent speedup-vs-ratio gates, and determinism claims vs
`Map.copyOf` ordering.

`references/ws-replay-classification-review.md` — reviewing WS frame-classification
fixes where a mutable "pending replay" marker routes snapshot frames to a
replay-preserving merge (worked case: the snmp-traffic-monitor replay-wipe fix).
Covers the marker-consumed-by-any-frame race, two-frames-in-flight analysis,
global `buffer_rotated` clears vs in-flight replies, ordered-stream analysis via
the server write path (no initial snapshot on subscribe), replay-reply wire
signals (`missing_count`/`start`/`end` zero), merge-semantics checks for the
replay vs authoritative paths, and the temp-adversarial-test-then-delete
verification technique.

`references/build-orchestration-false-green-audit.md` — reviewing a fresh-JVM
compatibility matrix (worked case: a JVM game-mod systems-test harness, M2 profiles/
materialization/matrix). Applies the false-green checklist above to a
Gradle/Loom/Fabric gametest matrix: the declared-mods-vs-loadedMods gap,
abort-on-first-exception matrix losing its summary, dead `matrixChild` flag and
no-op scenario/benchmark subsets in children, timeout-orphaned MC JVM,
https→http redirect downgrade under a SHA-512 pin, version-pinned stale local
jar, plus the live-verification moves (ps JVM lineage, per-profile XML/manifest/
environment.json reads) and Fabric gametest XML naming/finalizedBy domain notes.

`references/harness-release-gate-audit-worked-example.md` — the final release-gate re-audit of the
same harness after the adversarial fix round (worked case: a JVM game-mod systems-test
harness, M2–4). Verifies each prior finding is
actually resolved (matrix declared-vs-loaded gates, SSRF/redirect re-validation,
SHA-512 cache, benchmark promotion env/settings gates, parity execution, trace
zero-event/partial-output/namespace rules) and demonstrates the one surviving HIGH —
unsanitized mod `id` feeding `modsDirectory.resolve(id + "--" + jar)` /
`cache.resolve(id + "-" + sha512 + ".jar")` — with a scratch Java probe compiled
against `build/classes/java/main` (probe transcript + JDK-discovery and
gate-bypass pitfalls included).

`references/harness-followup-release-audit-worked-example.md` — the read-only follow-up after that
BLOCK verdict (worked case: same harness + companion simulation mod). Verifies the
ModArtifact-id fix (constructor funnel + schema + test agreement), the
parity-failures.json sidecar false-PASS safety (four-point check), the
promoteBenchmarkBaseline full-mode default at both the Gradle and promotion-CLI layers,
and the cross-repo stale-docs re-hunt — BLOCK narrowed to three remaining stale doc
lines (companion mod README.md:60, AGENTS.md:54, docs/compatibility.md:31) plus the on-disk
evidence discipline for audits that must not re-run long tasks.

`references/backend-contract-audit.md` — full read-only audit of a Go REST/WebSocket
collector against its frozen docs/schemas and TypeScript client contracts (worked case:
snmp-traffic-monitor @ b816a1d). Covers the backend-contract checklist: method/status
validation gaps (ServeMux matches any method), echoed-but-unvalidated `resolution`,
coverage/truncation of bounded rings, unknown-series behavior (documented `not_found`
never emitted; route catch-all serving `/annotations` as history), uint64→JS precision,
zero-value time in replay frames, `missing_count` semantics vs producer behavior, and the
WS hub close-channel/reader-send race. Includes the read-order and grep moves that found
each class plus backward-compatible fix patterns (omitempty, string mirrors, coverage
flags, 405/not_found).
