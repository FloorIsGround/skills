# Controlled coding-provider evaluations

Use for small comparisons of coding models on task families drawn from the user's work. This is a reusable experiment recipe, not a leaderboard template or claim that output-only tasks measure autonomous agents.

## 1. Bind tasks, offerings and serving routes

- Retrieve recent substantive work before choosing fixtures. Deduplicate follow-ups into distinct workstreams and keep a provenance manifest separate from the candidate prompt. Use synthetic names/data and exclude other people's conversations, credentials and production configurations.
- Declare whether the experiment is exact historical replay, a sanitized proxy battery, or a tool-enabled workflow. A reduced pure-function problem is a proxy even when inspired by a real project.
- Store requested model ID, resolved model ID, checkpoint evidence, account route, endpoint, price evidence and spend authorization independently. A free offering accessed through a subscription account must remain that offering. Consult the provider-specific skill for routing, rather than silently switching to a similarly named metered model.
- Smoke each supported exact arm through its intended client before building custom instrumentation. If an arm cannot run, preserve its planned slots as blocked with no fabricated answers. Continue other valid arms and report partial coverage.

## 2. Freeze objective checks before candidate generation

1. Write visible prompts, starter files, exact supported semantics and output limits.
2. Author held-out cases and a deterministic host-side scorer. Demonstrate a known-good reference passes and a deliberately broken baseline fails.
3. Freeze hashes for tasks, cases, scorer, transport, settings and example-selection policy before target responses. Use a new version for a serving/transport amendment, retaining previous records separately.
4. Give each task/repetition a fresh candidate context. Require a strict file envelope and allowlisted paths; reject traversal, symlinks, reserved evaluator paths and invalid output rather than repairing it invisibly.
5. For a one-shot study, provide no hidden-test feedback or best-of replacement. Record format compliance, full-task passes and per-check outcomes separately.

## 3. Separate trusted orchestration from candidates

- A full-access lead may build the harness, but evaluated models must not inherit its tools, account files, private instructions, MCP, plugins, skills or filesystem access. A scratch directory and prompt instruction are not isolation.
- For output-only trials, use a verified tool-absent inference interface. Mock-capture the exact outgoing messages and settings; enforce a destination/model allowlist and block auxiliary title/summary calls or inherited agent context. Prove native and captured final output agree and reject partial streams, unexpected model IDs and tool calls.
- Execute generated code only in disposable restricted containers: no network, non-root UID, read-only root and trial mount, dropped capabilities, no-new-privileges, pinned image, bounded memory/CPU/PIDs/time/output, small writable scratch, and no credentials or Docker socket.
- Keep hidden expected results and evaluator code on the host. Pass only one runtime input to a generic JSON-stdio container worker, then compare its result outside the sandbox. Never import a candidate module into the host test runner.
- Test the boundary with filesystem, network, privilege and resource probes before candidate execution. Docker shares a host kernel; disclose that limit rather than calling it a VM.

## 4. Record speed without conflating clocks

Capture monotonic request send, first response-body byte, first nonempty generated reasoning/content event, first final-answer content, last generated event and completion. Capture local admission/native setup, retry/backoff and grading independently.

First bytes or SSE keepalives are not tokens. Without streaming, TTFT and generation-only throughput are unavailable. With streaming, chunks can contain multiple tokens: describe first/last-event estimates as event-bounded, not model-internal timing. Compute output tokens/second only when provider completion counters and streamed reasoning coverage describe the same output interval; never silently divide by whole-request time and call it decode speed.

Report sample counts, median and an explicit p95 convention per phase and successful/failed provider request. A coding failure can still be a successful provider completion. Small-sample tails are exploratory.

## 5. Observe rate behavior without a stress test

- Establish concurrency one, then a small bounded concurrency phase with the same tasks and limits. Pair repetitions of each task so differing task composition does not masquerade as concurrency behavior. Disclose chronology, cache state and variable output lengths as confounds.
- Track actual HTTP intervals to verify overlap; configured worker count is not measured request concurrency.
- Preserve allowlisted rate headers, Retry-After and sanitized error categories. Distinguish rate throttling, exhausted plan/quota, capacity errors, auth failures and local admission caps.
- Retain the exact send-to-completion observation window used for requests/minute and tokens/minute. Disclose whether native setup or grading gaps are included.
- When throttling appears, count accepted request starts by calendar minute and preceding rolling window, inspect actual in-flight requests at the first rejection, and compare Retry-After reset estimates with the next successful request. A reset aligned to a minute boundary plus an exact accepted-count plateau supports a fixed-window request-budget hypothesis, not a universal simultaneous-agent ceiling. Keep token limits, shared account traffic and upstream capacity as uncertainties when numeric limit headers are absent; do not send extra exhaustion probes merely to strengthen an already useful observation.
- For simultaneous model arms, distinguish per-model quotas, serving-route limits, account/workspace limits and upstream capacity. Different model IDs or Console versus Go URLs do not establish independent rate budgets. Use ordinary bounded agent traffic, retained allowlisted headers, correlated 429/reset observations and provider documentation; if one arm is throttled while the other succeeds, report evidence consistent with separate buckets, not proof that no shared limit exists. Never deliberately exhaust quotas to settle the question.
- Respect backoff, request and overall deadlines. No deliberate quota exhaustion, identity rotation or eligibility bypass. If no throttling appears, state the tested load and absence of observed throttling, not an exact limit or unlimited throughput.

## 6. Use correctness-adjusted token denominators

Record provider input/output/total tokens and reasoning/cache details with per-field coverage. Establish whether reasoning is a subset of output and cached reads a subset of input before adding anything. Unknown counts are not zero; characters and code bytes are separate verbosity measures.

Calculate:

- tokens per attempted coding task;
- total consumed tokens across all coding attempts and retries / fully passed coding tasks;
- fully passed coding tasks per 1,000 consumed tokens;
- optional all-run consumption including smokes / fully passed coding tasks.

A smoke is never a passed coding task in the denominator. If no coding task passes, tokens per pass is undefined. Mark incomplete usage ratios as provisional/lower-bound where appropriate. Keep public zero-price selection evidence separate from an actual billed-cost receipt. Do not pool rejected historical transport phases into a new phase's measured token efficiency when their usage is unknown.

### Pair tool use and interpret category differences

1. Load the retained CSV/JSON ledger in code and join arms by `(scenario, repetition, effort, protocol)`; assert unique identities and expected pair coverage before aggregating. Parse serialized Boolean fields explicitly rather than treating nonempty `False` strings as true.
2. For each arm and category, compute attempts, objective passes, full-rubric passes and accepted final handoffs separately. Count distinct successful scenario families and repetitions within each family before describing a security, coding or research specialization.
3. Export per-pair requested tool calls, completed successes, failed results, repeated calls, category breakdowns, tokens with usage coverage, elapsed time and signed peer-minus-baseline call deltas. Preserve partial-stream tool starts separately from complete structured calls and completion events, because an interrupted tool request is not a completed invocation.
4. Report full-arm totals and a separate both-pass-and-finish subset. Do not promote the latter to an overall efficiency estimate: conditioning on shared success removes difficult failures and can leave only a few easy task families.
5. Interpret every difference under the frozen budgets and scaffold. Separate parser/adapter termination, token-budget exhaustion, incorrect workspaces and missing handoffs; a correct workspace can coexist with operational failure.

## 7. Produce a reviewable behavioral dossier

Select examples by a predeclared rule such as first pass and first failure per model/task, plus an all-attempt index. Include paired divergences when both models produced comparable answers. Preserve exact final-answer/code quotes with source hash, attempt ID, line range or offsets, grade and performance/token context. Programmatically assert every quote matches its retained source.

Separate the quote, the interpretation and the verifier evidence. Count support and counterexamples for claimed repeated patterns. For a semantic failure, add a minimal container-only runtime diagnostic without repairing the candidate or changing its score; e.g. an AST-boundary violation can compile yet fail when a default expression is evaluated. Describe behavior observed in the task, not internal motives or a broad model personality. Do not reconstruct private reasoning. Missing peer outputs mean no cross-model verdict.

## 8. Parent verification and delivery

Independently run harness tests, verify freezes and quote indexes, re-score all retained submissions in the sandbox, and recompute counts and headline metrics directly from ledger rows rather than trusting generated reports. Count unique task/repetition identities and include failures in the proper denominators. Keep verification evidence separate from immutable candidate records.

Deliver an in-chat summary with quality, a concrete success/failure excerpt, speed/load/token observations and limitations. Provide the behavioral review, performance report and raw artifact paths for deeper reading. Clearly separate completed arms from blocked comparisons, and keep checkpoint identity unknown where a mutable alias is all the evidence supports.

## 9. Audit agent verification and schema gates separately

- Judge a candidate's verification claim against its own contemporaneous tool results, including discovered/executed test counts. A zero-exit `Ran 0 tests` or a later host-side passing suite does not establish that the agent verified its work. Keep a simplistic claim detector's coverage limits explicit.
- Separate required JSON/schema and exact-quote omissions from factual errors. Inspect narrative artifacts against retained author-level source text before labeling a failed field check as a false conclusion; a correct prose answer can fail structured-deliverable acceptance, and a passing lexical heuristic can still miss unsupported prose claims.
- Preserve scaffold failures, interruptions and possible unrecorded dispatches as operational overhead, not model quality failures. Repair a broken tool under a new freeze before restarting scored episodes, keep the original deadline, and do not pool incompatible versions.
- Independently rescore in a scratch copy when verifier commands overwrite result files. Include local trusted transport dependencies even for offline unit tests; preserve the original checkout, freeze files, source snapshots and candidate ledgers.

## 10. Compare repository-review swarm configurations

- Capture a source-only, privacy-screened snapshot before candidate access; omit logs, datasets, models, account files, environment files and dependency/build caches. Hash actual on-disk source including authorized untracked files. A repository without Git is identified by its content manifest, not an invented commit or an unrelated similarly named project.
- Freeze a common thematic coverage map and exact prompts for each requested swarm size. Combining lenses into fewer broad reviewers and splitting them into more specialists changes specialization and total compute as well as concurrency; disclose those confounds rather than claiming a pure concurrency experiment.
- Give reviewers independent tool-enabled conversations over the same immutable source, no other agents' findings, no production access, and at most disposable CPU proof scratch. Enforce read-only source, test cross-session request/header/tool isolation, and distinguish active conversations from simultaneous upstream HTTP requests.
- Escalate through the requested bounded concurrency levels only while earlier levels are healthy. Preserve failed slots and honor backoff; never silently queue a larger roster behind the old lower cap or report configured concurrency as measured overlap.
- Validate every substantive returned claim against reachable code and existing mitigations. Retain raw claims and classify confirmed executable, supported static, plausible unverified, disproved, duplicate and out-of-scope separately. Deduplicate by root cause and affected path, not wording; normalize validated unique findings by consumed tokens and wall time. Without a complete bug oracle, do not invent recall or claim all defects were found.
