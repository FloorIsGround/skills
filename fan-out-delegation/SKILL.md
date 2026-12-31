---
name: fan-out-delegation
description: Use when deciding whether a coding, debugging, review, migration, or refactor task should remain serial, be delegated to one worker, split into parallel lanes, or become a durable multi-stage workflow. Especially relevant for independent subsystems, parallel review opportunities, repetitive migrations, or broad work likely to overload one agent context.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [delegation, fan-out, decomposition, coding, review, orchestration]
    related_skills: [ai-coding-agent-workflows]
---

# Fan-Out Delegation

## Overview

Fan-out is a coordination decision, not the default response to task size or file count. First understand the architecture and behavioral invariants, then choose the least complex execution pattern that improves elapsed work or protects the parent context.

The parent remains responsible for understanding the architecture, establishing acceptance criteria, freezing shared contracts, selecting the execution pattern, integrating the result, and independently verifying the final behavior.

## Delegation Decision Modes

1. **Serial parent execution** — Use for one coherent task that fits one working context, has tightly coupled changes, or costs more to coordinate than to implement directly.
2. **Single bounded delegation** — Hand one isolated subtask to one worker under a clear acceptance contract. The worker may return analysis, a patch, test evidence, or an implementation.
3. **Parallel implementation fan-out** — Use when two or more meaningful work units have disjoint ownership or isolated worktrees, shared contracts can be frozen first, outputs are independently verifiable, and parent integration remains manageable.
4. **Parallel review fan-out** — Give multiple reviewers the same frozen checkpoint but distinct problem classes, such as security, concurrency/correctness, maintainability, deployment, or test completeness. Reviewers should remain read-only; concurrent edits require explicit isolation.
5. **Durable Kanban or staged workflow** — Use when phases, dependencies, sessions, retries, approvals, or progress state must persist beyond one fan-out.

## Decision Heuristic

Use observable gates rather than a numerical score:

- Can the parent describe the architecture and behavioral invariants?
- Are there at least two meaningful independent units of work?
- Can each unit receive exact file or subsystem ownership?
- Can shared APIs and behavior be frozen before workers begin?
- Is each output independently verifiable?
- Will parallelism save context or elapsed work rather than multiply coordination?
- Can the parent integrate the results safely?
- Would read-only analysis be safer than concurrent editing?

If these gates are weak, keep the task serial, delegate one bounded investigation, or stabilize the design first.

## Signals in Favor of Fan-Out

- Independent subsystems, directories, or disjoint file ownership.
- Several review categories against one frozen checkpoint.
- Repetitive migrations governed by a stable transformation contract.
- Focused test additions that do not overlap active implementation.
- Broad discovery or implementation that would flood the parent context.
- One parent-owned architecture with several narrow implementation tasks.

## Delegation Floor and Signals Against Fan-Out

Multiple files alone do not justify fan-out. Keep work serial when one agent can complete it coherently; most lanes need the same files or nearly the full repository context; architecture is not understood; contracts are changing; dependencies are strongly sequential; coordination dominates the change; or integration would be harder than the original implementation.

Keep destructive operations, security-sensitive actions, secrets, deployment, commits, and pushes parent-owned unless the user explicitly delegates them and isolation is appropriate.

## Partitionability Test

Before approving parallel implementation, write a provisional lane map for every lane:

- purpose;
- exact owned files or subsystem;
- forbidden and shared files;
- frozen API or interface;
- focused verification command;
- dependencies on other lanes;
- expected return.

If meaningful ownership cannot be stated without substantial overlap, choose serial execution, isolated worktrees, or read-only proposals instead.

When nested delegation is authorized, budget the entire active tree before dispatch: the lead, coordinating consultants, implementation children and advisors all consume the same global concurrency ceiling. State the permitted delegation depth, model scope, disjoint write paths and accountable owner of each shared resource in every nested brief. Reserve slots before launching children and release them only after reconciling completion; a coordinator role does not create extra capacity or reset deadlines and experiment allowances. Keep inference or other exclusive resource use under one named coordinator while CPU/read-only lanes proceed independently.

## Handoff

After deciding:

- For a single delegation, parallel implementation, or parallel review, route execution to `ai-coding-agent-workflows`.
- Before multi-lane implementation, route to `ai-coding-agent-workflows` and require its `references/targeted-parallel-refactor-lanes.md` operational contract.
- Route persistent multi-stage work to `kanban-agent-workflows`.
- Keep architecture, shared-contract changes, integration, final verification, deployment, commits, pushes, secrets, and destructive actions in the parent unless explicitly delegated.

This flow is one-way: this skill decides; the execution skill launches and monitors workers; the lane reference supplies detailed parallel mechanics; the parent integrates and verifies.

## Decision Output Contract

Return a compact decision containing:

```markdown
Delegation decision: Parallel implementation fan-out

Why:
- Three independently owned subsystems.
- Shared interface can be frozen first.
- Each lane has focused tests.

Execution mode:
- Shared checkout with disjoint ownership, or isolated worktrees.

Parent-owned responsibilities:
- Freeze interfaces.
- Integrate lanes.
- Run full verification.

Proposed lanes:
1. Persistence — owned files...
2. Runtime — owned files...
3. Tests/documentation — owned files...

Next skill:
- ai-coding-agent-workflows
```

Adapt the form to the selected mode, but always state the decision, rationale, proposed ownership, parent responsibilities, and next workflow.

## Self-Contained Lane Briefs

Subagents do not inherit the parent's conversation. Every lane brief must inline the evidence contract instead of referring to "the user's claims," "the files above," or "the earlier error." Include:

- the exact claims, acceptance criteria, and disputed wording to audit;
- authoritative identifiers and concrete file paths/URLs;
- required output language and format;
- whether the lane is read-only or may edit;
- verification evidence and file/line references expected in the return.

For source audits, quote or enumerate every claim in the delegation payload even when the worker is also told to fetch the paper. A worker that only receives “audit the five user-supplied claims” cannot reconstruct those claims and will return a clarification request instead of useful independent evidence.

## Common Pitfalls

- Over-delegating small or tightly coupled work.
- Using agent count as a proxy for progress.
- Partitioning before understanding the architecture.
- Letting multiple workers edit central registries, manifests, or shared contracts.
- Parallelizing sequential dependencies.
- Delegating integration itself.
- Treating worker summaries as verification.
- Referring to parent-chat context instead of inlining exact claims, paths, and acceptance criteria.
- Creating arbitrary lane counts to satisfy a pattern.
