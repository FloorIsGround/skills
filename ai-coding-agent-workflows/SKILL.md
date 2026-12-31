---
name: ai-coding-agent-workflows
description: Use after coding-agent delegation has been selected, or when the user explicitly asks to delegate coding, debugging, PR review, or implementation work to autonomous CLI agents such as Claude Code, Codex, OpenCode, or Hermes subagents.
version: 1.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [autonomous-agents, claude-code, codex, opencode, subagents, coding]
    related_skills: [fan-out-delegation]
---

# AI Coding Agent Workflows

## Overview

Execution workflow for software tasks delegated to internal or external coding agents. Select the agent by capability, isolation needs, interactivity, and expected duration; construct a bounded prompt; monitor actual execution; and independently verify the result.

When it is not yet clear whether delegation or parallel fan-out is warranted, use `fan-out-delegation` first. This skill governs execution after the delegation pattern has been selected or when the user explicitly requests a coding agent.

## Agent Selection

- **Hermes `delegate_task`**: background implementation, research, focused review, or isolated reasoning. Children receive only the supplied context, and their summaries are self-reports.
- **Claude Code, Codex, OpenCode, or another CLI agent**: bounded or interactive coding and review when the binary, credentials, and repository access are available.
- **Isolated branch/worktree execution**: overlapping implementation, risky changes, external agents, or lanes that should return commits or patches.
- **Shared-checkout execution**: only for concurrently active workers with disjoint ownership and frozen contracts.
- **Kanban lanes**: durable work with persistent phases, dependencies, approvals, retries, or progress tracking; route to `kanban-agent-workflows`.

Choose by task fit rather than brand. Prefer non-interactive execution for bounded work and PTY/background execution for interactive CLIs. Capture logs and use timeouts appropriate to the task.

## Universal Delegation Checklist

1. Pass a self-contained task: absolute repository path, branch/WIP state, product intent, exact scope, forbidden files, frozen contracts, dependency policy, focused checks, and expected return.
2. Choose isolation deliberately. Use disjoint ownership for a shared checkout; use branches/worktrees or patch-only output for overlap or elevated risk. Trace helper subprocess and module paths used by the installed runtime before assigning a source checkout: a live process can still invoke a mutable development helper even when its main plugin was copied elsewhere. Isolate edits until acceptance and authorized promotion rather than assuming the development checkout is inert.
3. State whether commits, pushes, network calls, dependency changes, secrets, deployment, and destructive actions are forbidden or explicitly authorized.
4. Monitor actual execution and capture changed paths, command output, blockers, and any durable handle.
5. Inspect real changes and rerun relevant checks in the parent. Worker summaries and self-reported tests are navigation aids, not proof. For stateful features, independently exercise lifecycle transitions on disposable data and, when migration compatibility remains in scope, preservation from the actual accepted old schema; a passing fresh-schema test or static dashboard screenshot does not establish either. Use a consistent copy of actual data only when that access is authorized, and keep that rehearsal separate from fixture acceptance. Follow `references/stateful-feature-verification.md` before accepting agent controls, live telemetry, or durable-state migrations.
6. For read-only delegations, do not assume the prompt or a runtime label is an enforcement boundary. Configure and read back supported restrictive tool permissions before dispatch, and keep review-only scope explicit regardless of runtime mode. Record pre-run file hashes and Git status, including untracked files, for review worktrees and protected source checkouts; compare them after execution because unchanged Git status can hide edits to already-dirty files. Separate parent-owned reports from source, capture reviewer output outside its tool permissions, and account for unexpected artifacts without automatically deleting or committing them. Before reporting a fleet as running, verify actual live process/thread identifiers and successful task-relevant tool events rather than prepared worktrees or a coordinator's launch claims.
7. Revalidate live system and ecosystem claims in the parent. Guest CPU topology does not prove physical hardware, architecture-derived performance estimates are not benchmarks, and version-sensitive claims require current authoritative sources or a real probe.
8. If the user changes a frozen premise while background workers are running, amend the task contract with an explicit superseding section, notify the active owner and affected consultants, and require later reviewers to read it. Mark earlier advice stale only where it depends on that premise, then re-dispatch or independently redo the affected portion. When legacy campaigns or checkpoints are deprioritized, prefer clean in-scope changes to the shared architecture over a parallel runtime built solely to preserve old source pins. Separate retired compatibility requirements from retained accounting, authorization, idempotency and restart safeguards; retiring compatibility does not authorize data deletion, allowance resets, deployment or paid execution.
9. Freeze downstream-facing contracts at callable precision: exact module paths, symbol names, signatures, serialized fields, and errors. If a dependent lane must start before its provider exists, create parent-owned stubs/protocols and contract tests first; otherwise serialize the lanes. Phrases such as “provide a suitable helper” are not frozen APIs.
10. Build integration mocks from the real provider's result constructor or validated return schema. Extra mock-only fields can let a full mocked pipeline pass while the real adapter fails before journaling. Explicitly normalize caller-owned fields at the boundary and test an unaugmented real return contract.
11. Keep canonical control/hash serialization separate from native inference transport. Verify nonalphabetical multi-key requests, response order, UTF-8 and high-precision numeric bytes across every new hop; single-key fixtures cannot expose sorting or numeric reserialization defects. Exercise a held real-process request across configuration publication: an already-admitted old request may finish with its pinned revision, an old queued request must either execute that revision or fail closed without dispatch, and fresh work must use the new configuration. A gateway-only mocked drain test plus a separate happy-path worker test does not directly prove this composition.

## Cross-Boundary Progress and Provenance Checks

- Freeze request evidence into an explicitly returned immutable result before resetting its ContextVar, then test rendering after teardown. A ledger-only unit probe can pass while the real handler drops all sources after scope reset.
- Test source registration against the exact tool text delivered after the configured truncation budget. Put trusted source IDs and validated redirect URLs in a retained header; metadata appended after a long body may never reach the model. Do not attest search rows omitted from delivered output.
- Treat public progress as a separate output boundary: use only assistant content on valid tool turns, bound callback awaits by cancellation/deadline, check live authorization around awaits, suppress mentions/previews, and redact before shortening. Tie terminal status to actual request outcome and delivery, not merely an LLM function returning.
- Require a composed regression check for new behavior even when the inherited full suite passes. An unchanged test count and a probe checking only helper symbols do not establish handler, SDK, transport or lifecycle integration.
- Treat durable reminders, queued jobs and other later-delivered payloads as additional disclosure boundaries when composing private integrations. Trace the actual model/tool continuation first, then test every reachable route into persistent payloads and public delivery; separately safe features can expose private data when joined. Preserve backend actor/thread binding and owner-confirmed disclosure rather than trusting model-selected recipients.

## Decomposition and Parallel Implementation

Partition by disjoint file or subsystem ownership, prefer narrow acceptance contracts, and retain architecture, integration, and final verification in the parent. Do not infer partitionability from file count alone.

Before launching a multi-lane implementation fan-out, read `references/targeted-parallel-refactor-lanes.md` for the lane contract, shared-checkout and worktree safety rules, parent integration loop, and verification examples.

### Parent freeze while workers are active

Do not launch acceptance checks in an active writer's checkout merely because the current manifest hashes match. A pending review can trigger source/test edits during the suite, producing a mixed checkpoint. Wait for explicit terminal/frozen handoff, or verify an independently copied immutable snapshot. If a run overlaps edits, preserve its failed evidence, classify the snapshot race separately from any real defect, and rerun the final terminal checkpoint into a new evidence directory.

The parent may:

- perform read-only discovery;
- refine acceptance criteria that do not change frozen contracts;
- edit files explicitly designated as parent-owned.

The parent must not:

- alter worker-owned files;
- change frozen shared interfaces or behavior;
- move ownership boundaries without notifying every affected lane and resolving the new dependency.

## Review Fan-Out

Use multiple read-only reviewers when distinct problem classes can inspect the same frozen checkpoint. Give each reviewer a narrow lens and require exact evidence, severity, reproduction where relevant, existing mitigations, and a minimal recommendation. Do not let reviewers concurrently edit the same checkout unless each is isolated. The parent triages findings, rejects unsupported claims, applies accepted fixes centrally, and reruns verification.

Make review effort proportional to risk. Deterministic checks and one parent review are sufficient for routine low-risk changes; security, concurrency, lifecycle, authorization, destructive, or large cross-subsystem changes may justify multiple focused reviewers. For durable accounting or authority validators, require discriminating negative probes and supported positive controls beyond the passing shipped suite. Establish valid state through real domain operations before corrupting disposable fixtures, and distinguish a validator gap from a demonstrated public API exploit; otherwise a failure can be caused by invalid setup rather than the claimed invariant.

## Stateful Acceptance Gates

- For sequential milestones, independently accept and record the prerequisite's exact clean commit before launching dependent implementation when commits are authorized. If the existing task contract expressly prohibits commits, preserve that boundary: archive the full accepted tracked/untracked source with a per-file SHA-256 manifest, create the separate worktree from the recorded Git base, copy accepted files and verify every hash before dispatch. Git HEAD alone does not identify accepted uncommitted source. Resolve the source manifest from the actual selected launcher/build pin rather than assuming an older handoff's manifest is still current; verify its digest and every copied file before dispatch. Compare successor deltas to the acceptance manifest and keep the original source/archive read-only; do not call this a clean commit. Explicitly pass parent-owned untracked plans by absolute path because Git worktrees do not inherit them. Give each lead one bounded milestone with a clear stopping point, even when the parent is authorized to complete the whole roadmap. Record checks and acceptance limits in a project-owned artifact, not persistent memory. Development acceptance does not authorize deployment, real-ledger access or paid inference.
- If combined integration is authorized while an input still has pending acceptance checks, freeze that input as provisional and explicitly transfer each outstanding check into the combined acceptance matrix. Do not describe the input as accepted merely because its code suite passes; the combined gate must close those checks before promotion. Keep merge preparation, local commit packaging and actual live activation explicit so a request for testing does not silently restart a service or spend provider budget.
- For asynchronous milestone chains, persist the accepted base, exact lead thread/run IDs, verified workspace, monitor handle, pending acceptance checks and next milestone in the project-owned tracker. On completion notification, read the actual lead and child results, verify the final checkpoint and record acceptance before dispatching its successor. Distinguish a monitor that merely started from a successful wait; a launch record or completion notification alone is not acceptance.
- Treat a worker's stop-for-parent-verification instruction as a handoff, not an automatic pause of the overall authorized roadmap. After independent acceptance, advance the next already-authorized slice or promptly name the concrete missing permission/blocker. When prioritizing something testable, separate essential safety/runtime checks from deferred roadmap features and target a bounded usable pilot instead of requiring every future milestone. This does not authorize deployment, credentials, spend or external destinations by implication.
- Translate retry requests into an explicit failure-class matrix before delegating: malformed responses, deterministic input rejection, domain refusal, authority loss and uncertain effects are different cases. Define retries as additional attempts after the initial failure, and test the user's actual failing class; response-only retries do not satisfy a recoverable tool-input failure.
- Separate resilience for new work from recovery of already-failed work. If historical recovery remains supported, verify both outcomes and name any still-blocked checkpoint; deploying a corrected runner does not establish recovery of retained partial effects. If that compatibility requirement is released, explicitly disable unsupported recovery entry points and document their retirement instead of repeatedly attempting recovery or replacing historical attestation hashes. Keep prior acceptance reports as evidence of their original commits, and revise only obsolete compatibility tests, not current safety coverage.
- Treat newly added historical counters as unknown unless independently reconstructable from durable evidence. Do not present migration-default zeros as measured absence of failures, skipped work or retries.
- Accept the final repaired checkpoint, not the earlier reviewed one. Independently inspect and exercise fixes made after the last delegated review, and state that boundary rather than converting an earlier change-request verdict into unconditional approval. Record the reviewed runtime SHA, final lead-handoff SHA and resulting parent-acceptance SHA separately. Inspect `git diff --name-only <reviewed-runtime> <final-handoff>` and the complete intervening diff: if only documentation/reports changed, retain the executed runtime evidence without inventing another test run or review; if executable, UI, test or dependency behavior changed, rerun affected checks and reassess the review boundary. Finalize parent acceptance only after all writers are terminal, then bind any authorized successor to the clean acceptance commit or the verified full-source manifest when commits are forbidden. Preserve independent parent command output separately from worker evidence and place the final manifest and acceptance record in durable project-owned storage; scratch-cache retention is not an evidence-retention guarantee.

Use `references/stateful-feature-verification.md` for the transaction, migration, retry, telemetry and runtime verification sequence.

## CLI and Subagent Execution Patterns

- Before running an inherited offline baseline, inspect its established harness for required environment, disposable stores and nested-process network guards. Restore that harness rather than weakening a test that asserts the guard is active; a missing guard is not a product regression. Propagate test-only guards into child Python processes, scrub credentials, and keep temporary paths task-local. Record the initial failure and corrected rerun separately. Inspect a probe's CLI before invoking it, since container probes may require image, scratch and evidence arguments. A baseline pass does not exercise newly added behavior, and skipped container cases remain unverified.

- Verify the selected tool exists and is configured before constructing a tool-specific command.
- Prefer bounded, non-interactive modes when the task has a clear acceptance contract.
- Use tracked background sessions for long-running bounded commands and PTY only when interaction requires it.
- Kill or rescope stuck agents rather than letting them drift.
- Never paste secrets unless the worker and execution environment are explicitly trusted.
- For Hermes subagents, include all relevant context in the prompt; they do not inherit the parent conversation.
- Require verifiable output: changed paths, commands with actual results, assumptions, blockers, and commit/patch handles only when that mode was authorized.

## Common Pitfalls

1. **Underspecified prompts.** Repository access does not replace product intent, ownership, contracts, and acceptance checks.
2. **Trusting self-reported success.** Inspect diffs, files, tests, and external side effects independently.
3. **Wrong isolation.** Shared checkouts require disjoint ownership; overlapping edits require serialization or isolation.
4. **Wrong execution mode.** Interactive CLIs need PTY handling; bounded work should normally use non-interactive execution.
5. **Over-delegating.** Keep work serial when one agent can complete it coherently, proposed lanes are tightly coupled, or most lanes need the same files or contracts. Multiple files alone do not justify fan-out.
6. **Parent contract drift.** Do not change interfaces or ownership underneath active workers.
7. **Delegating integration.** Workers produce bounded outputs; the parent owns reconciliation and the final green checkpoint.
8. **Treating “read-only” as enforced.** A worker can still write to its working directory or another accessible checkout. Compare pre/post status and verify every artifact path before declaring the lane non-mutating.
9. **Accepting plausible hardware or performance claims.** Virtualized topology, cache reporting, physical-core assumptions, and projected tick times are frequent self-report errors. Verify live state and require executable benchmarks.
10. **Integrating results based on superseded premises.** Background analysis may finish after a user correction or architecture decision. Identify which claims depend on the old premise and rework them explicitly.
11. **Calling a vague capability a frozen contract.** A downstream lane cannot safely target “a deterministic bounded helper” when its module, name, signature, and error behavior are unspecified. Freeze exact callables or serialize the dependency; do not force integration to guess what workers meant.

## Completion Gate

- [ ] Delegation or fan-out was justified.
- [ ] Agent and execution mode were appropriate.
- [ ] Lane ownership was disjoint or workers were isolated.
- [ ] Every prompt was self-contained.
- [ ] Actual outputs and command results were captured.
- [ ] Read-only lanes were checked for unexpected filesystem changes.
- [ ] Version-, hardware-, and performance-sensitive claims were independently grounded.
- [ ] Results produced under superseded premises were revised or re-dispatched.
- [ ] Cross-lane APIs were frozen with exact symbols/signatures, or dependent lanes were serialized.
- [ ] The parent inspected real changes and verified the integrated result.
