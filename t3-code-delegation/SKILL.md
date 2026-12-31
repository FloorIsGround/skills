---
name: t3-code-delegation
description: Delegate scoped Hermes work through T3 Code.
version: 0.2.0
author: FloorIsGround
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [delegation, t3-code, orchestration]
    related_skills: [ai-coding-agent-workflows, mcp-integration-workflows]
---

# T3 Code Delegation

Use this adapter when Hermes has an authorized reason to delegate through T3 or manage an identified T3 task. Hermes keeps the user relationship and acceptance responsibility; the assigned lead owns its execution and integration. Small coherent work can stay in Hermes. An agent already running inside T3 follows its own runtime's delegation instructions rather than launching another Hermes-to-T3 layer.

## Establish the task and authority

Recover the user's requested result, corrections, existing owner and current project instructions. Distinguish human requirements from an agent-authored handoff delivered in a user-message role. Bound the next assignment without shrinking the requested product: a milestone can limit implementation breadth while preserving the required interface and abstraction.

Name the deliverable, observable acceptance, permitted side effects, owned paths and relevant resource limits. Existing approval covers subsequent work within that scope; do not ask again for routine authorized steps. It does not authorize unrelated secrets, installs, accounts, publications, deployments, spending or destructive operations. A read-only review inspects source and saved evidence without running live workflows or changing files.

Use the user's chosen provider, model, effort and team for the stated roles. Consultation permission is not permission to replace the execution lead, launch implementation workers or change an application's runtime model. If current standing preferences are needed, consult `ai-coding-agent-workflows`; do not embed another model ranking here. Honor task-specific exceptions only for their named roles and workstreams. Report an unavailable requested route instead of silently substituting one.

## Resolve the live route

Identify the active Hermes profile, consuming runtime and host. Discover the native T3 MCP tools and their actual schemas; configured servers and cached catalogs do not establish callable access. Read `orchestrator_capabilities` before the first delegated dispatch, and again after a relevant error or user-selected provider change. Select advertised identifiers and structured options, preserving an explicitly requested effort value. Verify returned model/options before attributing the work.

A controlled Hermes-to-T3 connection may permit task-scoped full-access execution where the caller's current grant allows it. Match `runtimeMode` and `interactionMode` to the operator's standing policy and task scope (for example, some providers may require `runtimeMode: "full-access"` under operator policy when `approval-required` blocks non-interactive workflows); use default interaction unless planning-only work was requested. Runtime permissions do not turn a review brief into an enforced sandbox or authorize out-of-scope changes: state its no-edit scope, isolate its worktree and check protected files before and after. Keep global permission settings unchanged. A denied native call requires resolving that denial, not switching transports to evade it.

Prefer native tools. The bundled OAuth helper is a conditional local transport fallback, not a second execution policy. Load [transport recovery](references/transport-recovery.md) only for that fallback, lost responses, truncated evidence or transport failures. Use `mcp-integration-workflows` for connection setup or authentication repair. Never print credentials, guess account state or treat tool discovery as operational approval.

## Bind the workspace and owner

Resolve the actual repository/project, branch or base ref, dirty tracked and untracked work, and intended checkout before dispatch. A broad home-directory project is not an adequate binding for an identified repository. Scratch is appropriate for isolated research, not an accidental replacement for the user's source tree.

Choose isolation through the supported T3 API before work starts. For a prepared delegated checkout, use the advertised worktree isolation. For a requested top-level worktree thread, use its workspace strategy and honor the requested base; otherwise follow the runtime's documented base-selection rules. Uncommitted files are not inherited merely because the child starts at the same Git commit. A shell-created worktree does not rebind an agent or T3 thread.

When an existing root-bound coordinator needs isolation, send it the accepted base and a durable, self-contained continuation brief, then have that owning T3 thread perform its native worktree handoff. Do not invoke a self-bound handoff from external Hermes as though it targeted another thread. Read back the actual worktree, branch and successor run ID before pinning the implementation monitor: the handoff ends the old provider turn, so that run's completion is not completion of the continued implementation.

When continuing accepted uncommitted work, identify it through the accepted source manifest and verify copied files against it; Git HEAD alone is insufficient. Keep credentials, live stores and environments out of source handoffs. Put detailed composition procedures in the project's handoff rather than copying them into every brief.

Continue an existing coordinator when it already owns the mission. A request for a subagent or parallel work is not a request for a new top-level thread. Hermes outside T3 cannot make its messaging conversation a T3 parent; use the admission route supported by the actual caller. Create a standalone T3 thread only when that thread/lead is requested or otherwise explicitly authorized by the user's established task.

## Dispatch a proportionate brief

Use [the lead brief](templates/lead-brief.md) when its structure helps; a small task needs a small self-contained instruction, not every optional field. Include the user objective, exact source and WIP, owned outputs, exclusions, acceptance evidence, selected model/options, and a finite task-appropriate budget. Children do not receive the parent's conversation automatically. Supply actual paths, contracts and required assets instead of telling them to recall an earlier discussion.

Distinguish launch shapes: `t3_thread_launch.modelSelection` identifies its provider with `instanceId`; `delegate_task.target` uses `providerInstanceId` and, when needed, `driverKind`. Put effort and tier settings in the option object the live schema accepts. Preserve the actual project/workspace binding and use the runtime's native-versus-T3 delegation rules for the requested model, settings and isolation.

Assign a stable request identifier before a retryable dispatch. Persist the returned task, thread, run and project identifiers exactly, including percent escapes, before optional investigation. Record the accepted workspace and model/options. For a context-only handoff, say acknowledge-and-wait with no tools, edits or delegation; do not commission new work. A requested empty idle thread instead omits its initial message and attachments.

Keep one accountable owner per shared resource. Parallel writing lanes need disjoint paths and callable interface contracts; dependent work waits for accepted inputs unless a real shared contract already exists. Read-only advisers inspect a frozen checkpoint. Use independent review when requested or justified, not as a compulsory extra stage. `council` supplies an optional review protocol; do not stack it with separate mandatory review aliases. A new review round needs a fresh review task with the original brief, new checkpoint, findings, responses and unresolved objections.

## Follow the task's continuation contract

Follow the returned `next`. When a delegated task says completion will wake its parent, end the turn rather than polling, sleeping, or adding a watcher. Use a supported wait only when the current call contract requires it. Keep a wait below the outer transport deadline. A timeout does not cancel the work, and a completed parent turn does not prove its children or detached work finished.

For a lost or uncertain dispatch response, reconcile the saved request and actual task before retrying. Reuse the same request ID for recovery of that operation; a new ID can duplicate it. A confirmed pre-execution denial differs from an unknown outcome. Retain useful partial work and use the task's supported cancellation API when replacing an assignment; do not interrupt a child through an unrelated thread-control route.

Before steering or continuing, read the current owner and frontier. A result delivery or answer may already have started a successor. Native worktree handoff completes its old run and can automatically start a new run in the worktree; bind subsequent monitoring to the read-back successor run and workspace, not the completed handoff run. Do not resend a correction already consumed, restart a mission to restore notifications, or infer parent-child relationships from shared project membership. T3 thread reads can acknowledge delegated delivery; strict read-only audits should use saved/pure transcript access appropriate to their scope.

For an actual pending question, use its advertised request schema and answer only decisions within the parent's authority. Human-only secrets and consequential approvals remain with the user through the supported private-input/approval surface. Propagate substantive corrections to the current mutable contract and affected briefs, explicitly replacing conflicting operative clauses while retaining historical evidence and cumulative accounting.

Long-running fleets, idle admission, pause/resume and monitoring-owner handoffs have additional conditions. Load [campaign operations](references/campaign-operations.md) only for those tasks. The existence of that reference does not authorize a new campaign, scheduler, background worker or monitoring loop.

## Verify and return the result

Read the substantive result from the exact task and checkpoint. Follow pagination and per-item continuation when necessary; a terminal status, title or reviewer score does not establish source access, completed implementation or useful runtime behavior. Inspect the actual artifact and relevant diff. For a read-only assignment, compare protected-file hashes as well as Git status: edits to already-dirty files can leave status unchanged.

Run independent checks appropriate to the change and the authorized side effects. During a strict read-only audit, evaluate saved checks and state the missing execution coverage. Distinguish authored code, static/mocked checks, installation, live smoke and verified remote outcomes. Preserve worker evidence separately from parent verification. Confidence and agreement can inform review judgment; they are not executed tests. Report missing or failed reviewers without calling them approval.

Reconcile known children and successor runs before declaring the assignment complete. Return the useful result, actual model contributions, checks and concrete remaining limits concisely. Mention a T3 thread using its returned link. When a task includes PR work, use the runtime's PR registration and monitoring rules; neither a skill nor review readiness grants publication or merge authority.

## Load other operations only when requested

- Provider readiness failures: [provider-health diagnostics](references/provider-health-diagnostics.md).
- Provider Settings UI or Android/Tailscale access: [provider and access configuration](references/provider-configuration.md).
- T3 installation/service updates: [runtime updates](references/runtime-updates.md). For disruptive Hermes self-updates, use `hermes-update-operations` and an independently owned supervisor.
- Shared-skill discovery/export or instruction-drift audits: [shared-skill audit](references/shared-skill-audit.md).
- Factory Droid integration feasibility: [Droid SDK interoperability](references/droid-sdk-interoperability.md).

Read the reference for the current problem, not the whole library. Skill files distribute instructions; they do not supply another harness's tools, credentials, memory or permissions.
