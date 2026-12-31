---
name: council
description: "Use when T3 software changes need independent review."
version: 0.1.0
author: FloorIsGround (adapted from t3dotgg/tstack)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [review, t3-code, multi-model, software]
    related_skills: [practical-shipping, ai-coding-agent-workflows]
---

# Bounded Software Review Council

Default independent/formal review protocol for software/repository changes executed through T3 Code, replacing the legacy one-reviewer/automatic-fixer pipeline. Adapted from [Theo Browne's tstack council](https://github.com/t3dotgg/tstack/tree/main/skills/council), reviewed at commit `7de017b3fc9d50c03cf3ecb98fb71e0ca65a78bd`. See `references/LICENSE-tstack.txt` for attribution.

## When to Use

- The user asks for a council or multi-provider review.
- Nontrivial T3 software work is ready for independent/formal review, especially security, lifecycle, concurrency, persistence or cross-subsystem changes.
- Not every small edit needs a panel. Routine low-risk changes can finish with proportionate checks and parent review under `practical-shipping`.
- For smaller nontrivial changes where a full three-provider panel is disproportionate, a lightweight 1-advisor mode (one independent read-only reviewer) is acceptable when explicitly chosen or proportionate to risk. Disclose it as a reduced review rather than a full council.
- Explicit user-selected reviewers, narrower review scope and project requirements take precedence. Do not apply this software workflow to every research, infrastructure or conversational task.

## Prerequisites

An external harness outside T3 launches one task-scoped lead through its T3/delegation integration. That lead calls T3-owned `orchestrator_capabilities` and `delegate_task`; a harness's similarly named native delegation tool is not interchangeable. Discover current schemas and real provider/model availability. Use normal service tiers and effort proportional to risk.

## Procedure

1. **Freeze scope.** Record repo/workspace, base/ref, current commit or file hashes, complete tracked/untracked diff, intent, excluded paths, actual checks and known baseline failures. Never stash/discard unrelated work to manufacture a clean baseline. Reviewers inspect one frozen checkpoint; no moving edits while they review.
2. **Resolve three independent seats.** Prefer three distinct model providers from the live catalog (e.g., an OpenAI/Codex model, an Anthropic/Claude model and a Google/Gemini model). For lightweight 1-advisor mode, select one strong independent reviewer different from the writer. Existing configured user choices win. Use structured provider/model/options, not guessed effort suffixes or a generic 'latest flagship' alias. A required unavailable/failed seat must be reported. Do not silently collapse diversity onto one provider or claim a partial council is complete; a clearly disclosed reduced review may still supply useful evidence.
3. **Dispatch in parallel through T3.** Use a distinct `clientRequestId` per seat and round, stable only for retries of that same request. Pass `role: review`, a self-contained brief and read-only instructions: exact checkpoint/paths, intent, relevant code, checks/results, boundaries, prior findings if any, and no edits/commits/pushes/posts/subagents. Keep one code writer. Suggested lenses: correctness/regressions; security/state/concurrency; API/maintainability/test gaps. Each reviewer may flag a concrete issue outside its lens.
4. **Collect evidence, not votes.** Track exact task/child/provider/model IDs and returned results. Use T3 completion delivery, not watcher/poll loops inside the council lead. A timeout, empty answer or provider error is not approval. Request file:line evidence, realistic consequence, severity, minimal recommendation and APPROVE/CHANGES/UNVERIFIED verdict. A score out of ten is optional; record only returned scores and never chase 10/10.
5. **Reconcile centrally.** Parent/lead verifies each finding, deduplicates overlaps, accepts supported fixes and rejects false positives with evidence. Reviewers do not auto-edit. Preserve unresolved disagreements explicitly; consensus is not achieved by ignoring a missing seat or changing a finding's severity to finish. No scope creep for speculative nits.
6. **Re-review only substantive deltas.** Maximum three council rounds total by default, with a 20-minute aggregate review budget unless the task sets another limit. Start a fresh T3 `delegate_task` for each required seat/round, including original scope/checkpoint, findings ledger, accepted/declined responses, unresolved objections and changed code. Recheck behavior-changing fixes; formatting/nits alone need no full fresh panel. No nested councils. The user can authorize a different budget, but budget exhaustion is never approval.
7. **Hand off honestly.** APPROVED requires substantive review of the current behavior checkpoint with no unresolved material issue and independent parent checks. Otherwise report PARTIAL, CHANGES or UNVERIFIED with missing seats/open findings and concrete next action. Separate reviewer opinions, lead reconciliation and parent acceptance.

## Output and Authority

Report the reviewed/final checkpoint, seats actually run, rounds, actual verdicts, material fixes, justified rejections, checks and remaining uncertainty. For authorized GitHub work, results may be added to the requested PR description; no PR creation, comment, push, merge-setting edit or publication follows merely from running council. Keep local/LAN work local by default. Do not expose private prompts, infrastructure or credentials in public summaries.

## Examples

- **Good:** three read-only providers inspect a fixed sync patch, lead proves a reported conflict bug, fixes it once, requests a bounded fresh check of that behavior, and parent independently reruns fixtures.
- **Bad:** launch reviewers that edit the same files, keep looping until every score reaches ten, reuse a failed Gemini response as approval, or automatically push a PR because council finished.

## Pitfalls

- A model in the catalog can still fail at execution. Record the error and missing contribution instead of guessing IDs or changing authentication.
- Subagents get only their brief, not this conversation. Include all required context and exact identifiers.
- Outside T3 use an actually supported cross-provider route or report that council is unavailable. Do not invent model-switching native agents.
- Do not stack council on top of redundant sequential review and automatic-fixer pipelines. Use one coordinated review protocol; specialized methods can inform reviewer lenses.

## Verification

Read actual child results and terminal states, confirm the frozen checkpoint and final delta, preserve a findings ledger, verify accepted fixes in the parent, and distinguish full from reduced/failed coverage. No active reviewers may be abandoned at handoff; preserve exact IDs when work is genuinely pending.
