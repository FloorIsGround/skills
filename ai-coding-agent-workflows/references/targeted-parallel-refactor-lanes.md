# Targeted Parallel Refactor Lanes

Use this operational contract after the parent understands the architecture and `fan-out-delegation` has selected parallel implementation. The parent supplies the design; narrow workers implement independently owned slices without flooding the parent context.

## Preconditions

- Trace the relevant code and define behavioral invariants before delegating.
- Record the active branch and protect uncommitted WIP before parallel edits.
- Partition by non-overlapping file or subsystem ownership. If two lanes need the same file, serialize them, assign that file to one lane, or isolate workers in worktrees.
- Choose shared-checkout or isolated execution explicitly before launch.
- Keep architecture, integration, final verification, deployment, commits, pushes, secrets, and destructive actions in the parent unless explicitly delegated.

## Acceptance and Frozen-Contract Ledger

Before implementation, record a compact ledger for each requirement: owner lane, canonical files, shared API, focused check, dependencies, and final verification.

Freeze cross-lane contracts before workers begin. Neither parent nor workers may silently change:

- function signatures;
- serialized formats or field names;
- error shapes and compatibility behavior;
- ownership of cancellation or timeout behavior;
- state ownership;
- external side-effect ownership.

A needed contract change is a blocker until the parent approves a revision, identifies every affected lane, updates their prompts or ownership boundaries, and confirms the new integration order.

For concurrency-sensitive work, scenario-level invariants may include: unrelated keys run concurrently; equal keys serialize; blocked keys do not spin the queue; cancellation settles every promise; late cleanup cannot delete a newer owner; and one user cannot consume every slot. These are examples, not universal refactor requirements.

## Lane Contract

Every worker prompt should state:

1. Absolute repository path and active branch/WIP state.
2. Product intent and relevant security boundary.
3. Exact files or subsystem the lane may modify.
4. Exact forbidden, shared, and parent-owned files.
5. Frozen APIs, serialized behavior, errors, state, cancellation/timeouts, and side-effect ownership relevant to the lane.
6. Concrete implementation requirements and rejected approaches.
7. Dependency policy, normally no new dependency without parent approval.
8. Focused tests and verification commands.
9. Commit/push and repo-wide formatting boundaries.
10. Required return: changed paths, commands with actual results, assumptions, blockers, and unresolved risks.

Prefer a few narrow lanes—often two to five—over one broad "refactor everything" task, but create only lanes with meaningful independent ownership. Lane count follows partitionability; it is not a target.

## Execution Models

### Shared-checkout execution

Workers edit one checkout under disjoint ownership.

- Protect current WIP first. A tracked binary diff plus an archive of relevant untracked files is one option; exclude secrets as appropriate.
- Tell every worker that other workers are active and prohibit repo-wide formatting, clean/reset/stash operations, and edits outside owned paths.
- Assign package manifests, shared configuration, generated indexes, and central registries to at most one lane or keep them parent-owned.
- Changes are already present in the checkout; the parent does not apply each lane afterward.
- As a lane finishes, the parent inspects the diff for that lane's owned paths and runs its focused checks.
- Worker checks may observe transient partial states, so parent-run focused and final integration checks are authoritative.
- Delay repo-wide formatting and the full integration gate until all lanes have settled.

If ownership begins to overlap, stop the affected lanes and either revise the partition explicitly, serialize the work, or switch to isolated patches/worktrees.

### Isolated worktree or patch execution

Workers operate in separate worktrees/branches or return patches without editing the parent checkout.

- Give each lane a known base revision and explicit branch, patch, or no-commit return contract.
- Integrate lanes in dependency order by applying a patch, cherry-picking an authorized commit, or manually transferring the bounded changes.
- Inspect the real diff and run focused verification after every integration step.
- Resolve conflicts and contract mismatches centrally; do not ask workers to merge against one another's moving branches.
- Run formatting and the full gate only after all intended lanes are integrated.

Use isolation when paths overlap, changes are risky, external agents should not touch WIP, or independent rollback matters more than shared-checkout speed.

## Parent Integration Loop

The parent remains technical lead. Choose a dependency order such as primitives/schemas, services, orchestration, runtime, then documentation/configuration, but adapt it to the repository.

1. Freeze the lane map, contracts, execution model, and focused checks before launch.
2. While workers run, perform read-only discovery, refine criteria without changing frozen contracts, and edit only explicitly parent-owned files.
3. For shared-checkout lanes, inspect each completed lane's owned-path diff and run focused checks; do not "apply" changes already in the tree.
4. For isolated lanes, apply, cherry-pick, or manually integrate one lane in dependency order, then inspect its diff and run focused checks before the next.
5. Resolve cross-lane mismatches centrally and minimally. A contract change requires an explicit parent-approved revision, not silent adaptation.
6. After all lanes settle or integrate, format once if needed, run the full deterministic gate, and freeze the resulting checkpoint.
7. Scale independent review to risk. Use focused adversarial reviewers for security-sensitive work, concurrency-heavy changes, daemon/process lifecycle changes, authentication or authorization boundaries, destructive operations, large cross-subsystem refactors, or difficult-to-mock behavior.
8. For routine low-risk work, deterministic tools, focused tests, the full gate, and one parent review may be the final gate.
9. Triage findings rather than merging them mechanically, rerun affected checks, and report implemented fixes, actual results, residual risks, and deferred work.

Worker summaries and test claims are not proof. The parent inspects real changes and reruns the relevant checks in the integrated state.

## Illustrative Verification Cases

Illustrative verification cases from concurrency, persistence, and daemon-backed systems:

- A process timeout may kill only the client while daemon-owned work survives. For lifecycle-sensitive changes, probe the real daemon and clean up deterministically.
- A reviewer claiming a missing hidden file, broken mutex, or rate-limit bug may be wrong. Inspect source and framework behavior before accepting the recommendation.
- In a single Node.js process, synchronous read-modify-write code does not interleave without a yield such as `await`; for file persistence, investigate atomic crash-safe replacement and multi-process contention rather than assuming a same-process race.
- Mocks can verify logic but may not prove security, persistence, or lifecycle boundaries. Add a bounded live probe when those boundaries carry material risk.

These examples illustrate how verification follows actual runtime ownership; they are not mandatory technologies or test cases for every refactor.

## Example Lane Prompt

```markdown
You are implementing the persistence lane of a larger refactor.

Repository: `/workspace/example-app`
Branch state: The parent has uncommitted WIP on the active branch. Do not reset, clean, stash, or modify unrelated files.

Goal:
Move file-backed session persistence behind the existing `SessionStore` interface without changing caller behavior.

Allowed files:
- `src/session/file-store.ts`
- `tests/session/file-store.test.ts`

Forbidden files:
- `package.json`
- `src/session/index.ts`
- shared configuration or registry files
- files owned by other active workers

Compatibility requirements:
- Preserve all existing `SessionStore` method signatures.
- Preserve serialized field names.
- Preserve current error behavior.
- Keep timeout/cancellation and external side-effect ownership unchanged.
- Do not add dependencies.

Implementation requirements:
- Use atomic replacement for persisted writes.
- Keep the change scoped to the file-backed implementation.
- Do not introduce compatibility wrappers or dead code.

Verification:
- `npm test -- tests/session/file-store.test.ts`
- `npm run typecheck`

Do not commit or push.
Do not run repo-wide formatting.

Return:
- changed paths;
- commands run and actual results;
- assumptions;
- unresolved risks or blockers.
```

## Example Worker Return

```markdown
Changed paths:
- `src/session/file-store.ts`
- `tests/session/file-store.test.ts`

Verification:
- `npm test -- tests/session/file-store.test.ts` — passed, 8 tests
- `npm run typecheck` — passed

Assumptions:
- Callers continue to provide normalized session IDs.

Unresolved risk:
- Multi-process write contention is not covered by the existing test suite.
```

This return is a terse navigation aid and self-report, not proof. The parent still inspects the lane's real diff and reruns relevant checks in the integrated state.

## Cost Discipline

- Delegate bounded implementation or review only after the parent supplies the architecture and acceptance contract.
- Use the fewest meaningful lanes; do not invent cleanup lanes or arbitrary agent counts.
- Prefer deterministic tools over additional agents for routine formatting, linting, type checking, and test execution.
- Give each reviewer one problem class and one frozen checkpoint. Require evidence, severity, classification (`bug`, `hardening`, `design risk`, or `false-positive candidate`), reproduction where relevant, existing mitigations, and a minimal fix.
- Keep worker returns terse and verify them independently.
