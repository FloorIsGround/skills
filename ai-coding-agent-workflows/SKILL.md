---
name: ai-coding-agent-workflows
description: Use after coding-agent delegation has been selected, or when the user explicitly asks to delegate coding, debugging, PR review, or implementation work to autonomous CLI agents such as Claude Code, Codex, OpenCode, or Hermes subagents.
version: 1.1.0
author: Hermes Agent (Floor IsTired)
license: MIT
metadata:
  hermes:
    tags: [autonomous-agents, claude-code, codex, opencode, subagents, coding]
    related_skills: [fan-out-delegation, kanban-agent-workflows]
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
2. Choose isolation deliberately. Use disjoint ownership for a shared checkout; use branches/worktrees or patch-only output for overlap or elevated risk.
3. State whether commits, pushes, network calls, dependency changes, secrets, deployment, and destructive actions are forbidden or explicitly authorized.
4. Monitor actual execution and capture changed paths, command output, blockers, and any durable handle.
5. Inspect real changes and rerun relevant checks in the parent. Worker summaries and self-reported tests are navigation aids, not proof.
6. For read-only delegations, do not assume the prompt is an enforcement boundary. Record pre-run status for every accessible relevant checkout, then verify post-run status and any reported artifact paths; workers may create files despite explicit instructions. Keep unexpected artifacts uncommitted, report them, and move/remove them only with appropriate authorization.
7. Revalidate live system and ecosystem claims in the parent. Guest CPU topology does not prove physical hardware, architecture-derived performance estimates are not benchmarks, and version-sensitive claims require current authoritative sources or a real probe.
8. If the user changes a frozen premise while background workers are running, mark older results as stale for that premise. Update the integration criteria and either re-dispatch the affected lane or independently redo that portion; do not merge the old recommendation unchanged.
9. Freeze downstream-facing contracts at callable precision: exact module paths, symbol names, signatures, serialized fields, and errors. If a dependent lane must start before its provider exists, create parent-owned stubs/protocols and contract tests first; otherwise serialize the lanes. Phrases such as “provide a suitable helper” are not frozen APIs.

## Decomposition and Parallel Implementation

Partition by disjoint file or subsystem ownership, prefer narrow acceptance contracts, and retain architecture, integration, and final verification in the parent. Do not infer partitionability from file count alone.

Before launching a multi-lane implementation fan-out, read `references/targeted-parallel-refactor-lanes.md` for the lane contract, shared-checkout and worktree safety rules, parent integration loop, and verification examples.

### Parent freeze while workers are active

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

Make review effort proportional to risk. Deterministic checks and one parent review are sufficient for routine low-risk changes; security, concurrency, lifecycle, authorization, destructive, or large cross-subsystem changes may justify multiple focused reviewers.

## CLI and Subagent Execution Patterns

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
