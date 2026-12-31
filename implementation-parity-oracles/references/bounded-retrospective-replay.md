# Bounded retrospective replay validation

Use for an offline numeric observer whose diagnostic candidate measurements are recomputed from independent evidence. This is not authorization for live publishing or hardware/configuration changes.

## Procedure

1. Verify authorization and immutable original dependencies before writing. Copy only pinned source/tests/small fixtures when snapshots need private state access. Alias the copied Rust package separately from the untouched oracle. Restrict changes to authorized Clone/snapshot mechanics; record original object ID, every copied file digest and exact diff so algorithm/config/admission/recovery changes cannot hide behind a checkpoint patch.
2. Write the estimator schema, epoch controls, candidate policy and acceptance criteria before DEV. Separate immutable incoming bytes/fields, native/source coordinates, aligned/output coordinates, candidate measurement and each lane's full result. Reject label/truth fields at the runtime boundary and keep scorer paths out of the CLI. Make explicit authority/source/clock/frame/mounting/extrinsic fields available to independently constructed reviewer cases.
3. Test authority and numerical contracts before coverage claims. For SE3 composition A*B applying B first, native baseline is expected*native ONCE; after_application baseline is already aligned, and its application candidate is expected*inverse(applied)*observed. Reject overflow before retention rather than silently retaining source coordinates under an output-frame label or granting authority after failed math. Compare noncommuting rotations/translations against independent point action and test q/-q identity. Require an explicit epoch for intended calibration/source/frame/clock/extrinsic changes; applied-transform telemetry may change within an epoch because that is the observable application mismatch.
4. Implement exact rolling checkpoint and bounded foreground replay, then exercise full serialized oracle parity and full-prefix/rollover parity. Freeze the clean tested source, config, generator, scorer, DEV bytes and real executable hashes before final benchmarks and fresh held-out generation.
5. Measure complete preparation/replay and retained memory, run frozen evaluations on saved bytes, preserve all failure/abstention/counterexample outcomes, then verify immutable originals and source fingerprints again. Commit reports/evidence separately and finish every task job before independent terminal handoff.

## Authority limitations

A trusted application receipt establishes expected/applied application operation, not native tracking truth. A reference must independently measure the SAME rigid target with reliable full pose, known target-to-reference mounting and matching source identity, output frame, epoch and capture clock. Presence of a reference is not proof of those conditions; a freely moving HMD does not establish articulated-foot truth. With reference=target*target_to_reference, measured_target=reference*inverse(target_to_reference).

Use exact contemporaneous pairs when interpolation is not authorized. Nonzero skew, absent/unreliable/unknown reference, invalid tracking and nonmonotonic pairs must not latch or extrapolate a previous correction. A supported identity return removes correction immediately. Coherent reacquisition and expired predictions remain diagnostics, never reasons to freeze or hold candidate output.

Declare any deadband and multisample count/span/dispersion/offset/revision-delay limits as NEW candidate-policy parameters, not core thresholds. Count every actual nonidentity output change as an intervention even when numerically harmless. Keep physical fault onset unknown when evidence only localizes supported changes or application-telemetry sample intervals. Wrong reference/extrinsic evidence can support a confidently wrong candidate: demonstrate it as a failure of the external authority assumption and include all resulting false interventions in totals.

## Checkpoint and catch-up invariant

The raw anchor represents EXACT Observer state immediately before the oldest retained observation: raw/trusted/provisional history, last_seen, context, origin, config and policy. Eviction advances it through the evicted canonical raw measurement and explicit epoch control. Candidate jobs clone that anchor and reprocess EVERY retained subsequent mapped measurement; downstream decisions depend on corrected history, so raw cached decisions and generated predictions are not candidate measurements. Never relabel the raw checkpoint as corrected.

Prove original/copy serialized parity on long suspect/invalid/duplicate/gap/context/recovery streams under each exposed recovery policy. Prove rollover parity beyond capacity and candidate-history differences for an identifiable error that would otherwise induce sticky expiry. Separately prove long degraded and coherent-reacquired pose-only paths continue unchanged output motion.

Bound one active job and maximum caller-owned step output. Initially shared Arc records can become one complete OLD snapshot plus one complete NEW journal after eviction. Stress that phase with maximal valid fields and accepted line-cap padding, keep maximum step outputs alive, then drop the invalidated job and measure again. Report requested heap separately from RSS.

Catch-up must bind snapshot and append watermarks. Eviction/epoch change or revised already-replayed support requires explicit invalidation/new full job unless a different algorithm is implemented and proven. Old emitted rows retain original watermarks; do not imply their interval metadata was retrospectively updated. A proposed repair before the retained boundary abstains because an already-wrong pre-window anchor cannot be undone with retained evidence.

## Nonvacuous fixtures and scorer gates

Assert actual perturbations in saved observations, including both components of a combined translation/rotation fault. Use explicit component switches rather than substring names that overlap. Generate rapid legitimate motion with a smooth bounded pulse/continuous onset; keep instantaneous steps separately named as ambiguity or faults.

Create a pair with EXACT identical sustained translation/rotation estimator bytes but legitimate-motion versus drift scorer truth. Require byte-identical abstaining runtime results while scorer residuals differ. For unreliable/missing-mount/wrong-frame/wrong-clock negatives, inject nonidentity target corruption: a clean target inside the deadband cannot expose ignored guards. Keep a lone bad-reference spike as a clean-target false-intervention test, and label oversized target corruption as a fault even when abstention is required.

Require positive long supported cases to have a minimum actual intervention count, coverage overall AND on declared eligible subintervals, residual bounds and improvement versus baseline on modified eligible rows. Publish authority, availability and deadband-margin exclusions and denominators. Verify that a deliberately substituted TEST no-op fails positive coverage/improvement; zero wrong modifications alone is vacuous under total abstention. Preserve clean noisy-reference cases and count any nonidentity change rather than scoring noise interventions away.

Report clean/fault/available frames and incidents, false intervention duration/censoring, legitimate pose/displacement/orientation-increment errors, missing output versus evicted prefix, current/retrospective wrong changes, snap-back residual and repair recovery separately from Observer state/admission/recovery. Do not invent physical onset estimates or hide external-authority failures in aggregate success.

## Measurements and receipts

Build and hash the actual runtime before launching evaluation. Preserve precondition failures as such, not scored outcomes. Keep intentionally malformed original fixtures and actual tool-output bytes unchanged; if a generic whitespace check rejects evidence, scope source-only checks explicitly rather than rewriting originals or captured logs.

Measure warmed ingestion with its parser boundary declared, snapshot creation plus COMPLETE evidence scan, step-only replay, full job and catch-up full rescan separately. Time actual ingestion excluding generation while measuring allocations around that operation, not just combined harness allocation. Use allocator positive controls and consistent live/peak phase boundaries. Record maximal old-snapshot/new-ring/held-output heap and per-phase RSS plus whole-process CPU/wall/maxRSS. Instrumentation adds overhead; throughput headroom at target rates is not a live callback deadline.

Fresh seeds/parameters from a shared synthetic generator are parametric independence, not empirical hardware validation. An exposed holdout defect requires retaining the split, DEV repair, a new freeze and fresh split. Report-only aggregation must not quietly rescore labels. Hash compressed AND decompressed artifacts/counts, verify frozen source and executable bytes after evidence writes, exclude a manifest's own circular hash, and return final Git HEAD after committing reports rather than embedding a self-referential commit hash inside that same commit.
