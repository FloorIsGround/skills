# Reviewing test-suite growth and regression protection

## Inventory before interpretation

1. Identify the selected build root and its complete source manifest. Inventory the maintained `tests/` tree separately from archived evidence copies, helper scripts and generated output. Describe each comparison snapshot accurately; a committed baseline can omit accepted uncommitted tests.
2. Parse Python with `ast` to count test-function definitions and locate fixtures/import dependencies. Count helper lines separately when possible. Use pytest collection in the existing isolated verification environment to measure parameter-expanded cases:

```bash
uv run --offline --no-sync pytest --collect-only -q
```

Use the repository's actual command and environment, not this generic command blindly. Scrub application credentials and runtime-store paths; preserve established isolation/network guards and required pytest plugins. Collection is not a passing test run. Sum machine-readable or parsed collection results rather than mentally reconciling totals.
3. Identify where growth occurred by subsystem or preserved source snapshot. Do not label every parameter combination as an independent end-to-end scenario or infer waste from a test/runtime line ratio.

## Examine quality against behavior

Read current owner requirements, relevant historical contracts, assertions, fixture setup and the actual implementation together. Distinguish a genuine regression from an intentional restriction whose product tradeoff was never reconciled. Record which source snapshot a finding concerns when an undeployed repair already exists.

Inspect both positive and denial paths. Ask whether the test can still pass if the requested user-visible capability disappears. Integration tests that replace title generation, logging, approval or delivery with no-ops cannot validate those boundaries; retain them for their narrower purpose and identify the smallest missing composed scenario.

Trace shared isolation before proposing fixture cleanup. Imported autouse fixtures can reset registries, credentials, feature flags and transport stubs. Move genuinely shared fixtures into narrowly scoped support modules/conftest only in an authorized implementation, preserving fixture lifetime and guard behavior. Milestone names alone do not establish that an execution path is retired.

Use exact AST-body duplicate detection only as a lead. Normalize function names and source locations, but retain meaningful constants, decorators and identifiers to avoid equating distinct security cases. Absence of exact duplicates does not establish absence of semantic overlap. To recommend consolidation or retirement, name the retained assertion that protects the same observable contract.

## Execute a discriminating sample

When test execution is authorized, choose representative cases from the alleged weakness and run them in the existing disposable harness. Under strict read-only scope, inspect existing outputs and source instead, label reproduction unperformed and do not create fixtures or invoke collection merely to strengthen the report. A passing assertion enforcing a superseded ordering is direct evidence of requirements drift, not evidence that the desired feature works. Preserve source assertions during review; do not rewrite them merely to demonstrate your preferred verdict.

Do not escalate every audit into full coverage instrumentation, mutation testing or another framework. When useful, recommend a small future fault-injection check that demonstrably distinguishes the real defect; do not claim that an unexecuted probe reproduced it.

## Migrate an authorized suite to workflow-first acceptance

1. Start from the verified latest intended candidate, preserving its accepted fixes separately from the running build. Record an independently executed baseline in that exact checkout; old passing totals do not validate the new framework.
2. Write a requirements-to-scenario map using observable outcomes, actors, feature configuration, destinations, side effects and failure paths. For agent applications, select composed opening-request/follow-up, tool execution/logging, approval/private delivery, revocation, cancellation/restart and artifact-export scenarios as applicable. Trace the complete reachable disclosure path, not only each helper in isolation. Preserve explicitly authorized operator logging as a distinct sink rather than confusing it with public delivery or reinstating a superseded blanket suppression rule.
3. Build one working pilot using the existing test runner before expanding the scenario set. Keep production handlers, configuration, authorization, SDK serialization, dispatch, formatting and persistence real where those are the contracts under test. Replace external services at transport boundaries, not the behavior being accepted. Use disposable state and actual local process/protocol/HTTP boundaries when they improve discrimination; a new browser stack is not required merely to call the result E2E.
4. Label verification tiers precisely: deterministic application-level workflows with controlled external transports, opt-in real container/service integration, and live provider/Discord/browser E2E are different evidence. Prepare explicit entry points and prerequisites for live-only checks without using real credentials or sending messages absent operational authorization. Keep natural-language model quality evaluation separate from deterministic orchestration assertions.
5. Demonstrate a few representative regressions with reversible isolated fault injection or failing-before checks, such as delayed naming, missing logging or stale authorization. Preserve the failing output, restore and verify final source, then run the passing replacement gate. Avoid building an exhaustive mutation platform for a bounded migration.
6. Reconcile retirement proposals only after replacements pass. Maintain a ledger of former test/node, contract, redundancy/obsolescence rationale, replacement node or owner requirement, and unique denials/boundaries retained. Do not require a replacement for an explicitly retired requirement, but do not silently discard distinct security cases because a happy-path E2E exists. Extract only genuinely shared fixtures, preserving scope, autouse behavior and teardown.
7. Make acceptance-gate selection measurable. Scrub inherited test-selection/plugin environment before invoking the runner; compare default workflow results against an explicit expected node list, not only a zero exit code or count. Require no workflow skips/errors, reject unintended full-suite deselection, record actual JUnit results and measure temporary-state removal after cleanup. Prove a missing mark or inherited filter cannot turn a partial run into acceptance. Preserve any required parent network-guard bootstrap separately from arbitrary test-selection settings.
8. Before retiring a mocked test, inspect the precise state its double leaves behind. A no-retitle assertion after successful naming/customization does not replace a follow-up check while a failed first title remains a placeholder: separate early-return conditions can hide the missing guard. Retain or strengthen the replacement for that failure-state contract before removal.
9. Run retained focused checks and the final full quality gate, then freeze source for independent parent acceptance. Report named workflows, actual retired/consolidated cases, discriminating failure evidence, skipped live tiers and remaining gaps. A broad inspection fleet should feed implementation, not substitute for it.

## Findings and report

For each material finding record:

- Exact test/function/line and affected production boundary.
- Current requirement versus actual assertion or fixture behavior.
- Consequence, counterevidence and confidence/verification level.
- Applicability to deployed source, newer candidate, already-fixed or historical behavior.
- Keep/consolidate/rewrite/retire-candidate/missing-coverage recommendation and retained safety coverage.

Report test files, definitions, collected cases, selected passes, skips and runtime/external-boundary limits distinctly. Include an inspected-file map for delegated reviews; assigned is not inspected. Keep the audit read-only unless the user separately authorizes cleanup. Prefer a short ranked findings summary over a large green-test total as the acceptance argument.
