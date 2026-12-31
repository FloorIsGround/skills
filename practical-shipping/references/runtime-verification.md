# Verifying stateful runtimes and composed applications

Use this depth when the changed behavior involves controllers, subprocesses, persistence, packaged releases, UI interactions or evidence projections. Apply only the checks that discriminate the changed contract; this is not a mandatory acceptance matrix. Execute only within the user's authorization and keep production credentials/state inaccessible to disposable probes.

## 1. Bind the harness to the artifact

1. Derive the intended checkout from the supplied manifest or explicit argument. Assert the resolved root, bind subprocess cwd and imports to it, and record interpreter/package paths. Prefer `uv run python -m pytest` over an inherited test-runner executable. Equal test totals do not prove equal source selection.
2. Retain bootstrap paths for existing outbound-network guards when replacing env or PYTHONPATH in nested subprocesses, because an outer guard can disappear in child verification. Describe Python audit guards as Python-level protection, not an OS sandbox.
3. When actual HTTP behavior matters under an all-IP guard, serve the unchanged application through a Unix socket with a matching client connector and realistic Host/Origin. Do not silently exempt loopback or mock the behavior being accepted.
4. Keep opt-in configuration absent when testing missing-configuration denials. Isolate HOME/state rather than pre-enabling the feature that baseline assertions require to be absent.
5. Compare packaged runtime members with final accepted source hashes and record the artifact digest before promotion. Passing checkout tests do not update a stale wheel or release directory.
6. Preserve author evidence during parent execution. Redirect a test's fixed output directory with an external fixture and verify original evidence unchanged; do not overwrite reports and then claim independence.
7. For tight timing fixtures, preserve the original failure and unchanged-source rerun separately. A passing rerun does not identify the cause. Inspect journal/diagnostics without weakening production safety timing to hide a flake.
8. Parse subprocess lifecycle markers independently of test-runner progress prefixes. A progress dot before a marker can invalidate an anchored parser even when cleanup ran. Reconcile exact names and owned resources before alleging leaks.
9. Assert the target job/entity by stable identifier, not list position, because sorting or adding a scenario can make an ordinal assertion pass against an unrelated completed row.

## 2. Exercise composed lifecycle behavior

1. Seed actual persisted state, not only a clean database. Include prior jobs, goals, authentication attempts, drain flags, timing state, reservations and uncertain effects relevant to the changed path. For interrupted-runtime tests, reconstruct both the executor and the simulated external service from separate durable stores; retaining an in-memory fake can conceal missing recovery evidence. Count send attempts separately from unique applied effects, because an idempotent fake can hide an unsafe resend. Fresh fixtures can hide guards that permanently block the next genuine job.
2. After reconciliation, exercise the next genuinely unused action through the ordinary public interface. A correct baseline read or safe refusal alone does not prove productive continuation. Preserve original effect identities, uncertain history and cumulative costs; never clear counters or replay a mutation to obtain a green path.
3. Test same-job continuation and a genuinely new job separately. Old goal rows can admit movement while rejecting the first productive action of the next job; an accepted workflow must handle its declared lifecycle, not only its initial invocation.
4. Test at the default transport boundary as well as through injected fakes. Skipped inherited constructors can omit endpoint registration while high-level workflow doubles still pass. Confirm exact permitted path/body reaches the mocked opener and forbidden requests fail before it.
5. Exercise incremental identities through positive invalid-session/login recovery, not only the original built-in roster. A dynamic normal-read path can coexist with a static post-login validator. Preserve exact identity checks and distinguish a sent auth request with local validation failure from positively undispatched work.
6. Seed prior completed authentication attempts when testing restart. Distinguish completed, uncertain and replaced sessions; neither counter resets nor uncertain-login retries establish a valid recovery.
7. Use actual post-action response projections as well as full canonical status. Rich fixtures can retain typed equipment fields omitted from live reduced responses. Obtain the canonical evidence the next action needs after settling the completed effect, rather than weakening identity/fit validation or restarting the task.
8. Exercise an already-arrived planned movement leg and the contrasting different-destination case. Skip only an unused leg after fresh identity-verified idle state; never classify a previously sent or ambiguous leg as a no-op to erase history.
9. Keep execution, delivery, accounting and resource reservation distinct. Test release after a positively undispatched refusal, settlement after confirmed completion, unknown-result exposure and safe use of already-confirmed assets. A deliberate accounting stop can preserve safety while still failing the requested continuation contract.
10. Model subtotal, tax and wallet debit independently from delivery evidence. Preserve uncertain financial reconciliation without replaying a confirmed purchase, and verify an authorized zero-new-spend continuation using the delivered asset.
11. Check field semantics before scaling a validator: total requested outputs, execution count and per-run production may differ. Preserve actual response shapes rather than fixtures that encode the desired arithmetic.
12. Verify unconsumed exposure and prior uncertainties survive stop/restart, while unrelated safe jobs remain eligible. Treat another task's unresolved accounting as a blocker only when it affects the next action's real resources or authority.
13. Close disposable SQLite connections explicitly in `finally` or a closing context manager; `with sqlite3.connect(...)` controls commit/rollback but does not close the connection. Fix resource warnings and rerun rather than suppressing them, because apparent test success can leave handles and locks alive until garbage collection.

## 3. Verify existing source-acceptance gates without creating new ones

Use this section only when the project already requires source-bound acceptance. It is not a recommendation to add receipt infrastructure, per-job grants or candidate directories to an ordinary application.

1. Freeze source/tests/evidence and verify installed-source equality before relying on a receipt. Run the focused checks and real entry point's pre-acceptance denial, issue the required acceptance, then verify its accepted behavior.
2. For denial-before-store contracts, use a nonexistent disposable store and prove denial did not create it. A mocked gate predicate does not establish ordering.
3. Make repeated negative checks use independent missing/malformed receipt fixtures. Do not remove an accepted live receipt, because doing so can revoke another owner's working runtime.
4. Read the runtime validator and proposal schema before issuing a payload. A proposal can wrap the actual receipt under `expected_receipt` alongside metadata. Issue only the exact accepted runtime fields; strict equality or `additionalProperties: false` can reject extra verification notes. Keep test totals, timestamps and reviews in separate evidence.
5. Check protected receipt-directory owner/write bits before diagnosing a missing-receipt refusal. A permissions guard may correctly reject packaging first. Correct only authorized task-owned packaging, preserve the original evidence and rerun the unchanged entry point.
6. Distinguish pre-acceptance ordering from accepted-state construction. A missing-source gate may deny before SQLite while an accepted CLI constructs public workflow state before role checks. Test the actual contract rather than inventing a universal role-before-store requirement.
7. Distinguish module import from runtime construction. An entry point may define executor classes before rejecting missing authority without opening credentials, stores or network. Instrument actual constructor/access boundaries instead of asserting every imported module must be absent.
8. Inspect what the runtime enforces. A budget written only in a brief/receipt is not executable enforcement, and a same-user local receipt is not a security boundary against that user. Separate offline acceptance, installation, live-route smoke and verified remote outcomes.

## 4. Inspect UI, evidence projections and collectors

1. Reconcile stable IDs, source payloads and observation timestamps separately from generated-at/age values. Sequential reads may legitimately change presentation clocks without changing underlying evidence; preserve an over-strict failed comparison before correcting only that contract.
2. Test collector discovery against both the newest real source filename and its payload schema. A narrow filename allowlist can omit new evidence while isolated normalizer tests pass. Match projected facts to identity-bound source observations, not the page/cache generation time.
3. Prefer original event/post-action observation time over older current-state rows or later verifier/file mtimes. Preserve source provenance and failed-source history; do not retimestamp old measurements or pin changing real balances in fixtures.
4. Set or verify the required expanded/collapsed state rather than blindly toggling persistent controls. Remembered UI state can make a second click undo the intended disclosure.
5. Count domain entities with their own selector, not generic layout rows. Honest empty-state placeholders are not data. Verify zero actual entities, empty explanation and count/range together before alleging a filter defect.
6. Send a complete CDP Enter sequence including carriage-return text or a char event. Compare the same sequence against a native control before attributing an automation-specific nonactivation to application code.
7. Measure actual visible controls across clean and edited forms. Containers can align while trailing status text pushes buttons out of alignment; verify filter/count behavior after interaction, not only direct URLs.
8. Compare AST functions by qualified lexical path rather than bare name. Repeated methods can overwrite dictionary entries and hide changed behavior; derive expected symbols from the diff before classifying fixtures.

## Report the result

Name the exercised workflow, source binding, fixture/transport tier, actual outputs and unresolved limits. Label harness mistakes separately from product defects. Retain useful narrower tests, but do not substitute a passing mocked stop, source receipt or build for the requested reusable behavior or authorized real runtime outcome.
