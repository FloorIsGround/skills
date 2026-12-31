---
name: offline-observer-validation
description: Use when validating bounded offline observer pipelines.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [testing, validation, offline, observers]

---

# Bounded offline observer validation

## When to Use

Use for bounded motion/sensor observers with trusted learning, diagnostic estimates, immutable experiments and independently frozen holdouts.

- Read complete acceptance and independent review notes before final freeze. Record pre-DEV criteria separately; preserve historical reports and evidence rather than rewriting facts.
- Hash originals, exact archive members/CRC and protected evidence. Separate incoming bytes/fields, aligned observations, predictions and diagnostic estimates.
- Freeze clean tested commit/config/generator/scorer hashes and actual executables BEFORE generating disjoint holdout. Preserve exposed binaries when older DEV source was uncommitted; never retrospectively assign source commits.
- A genuine post-holdout engine/generator/scorer defect exposes that split. Keep old trace/labels/output/binary and failing regression immutable; repair on DEV and freeze a NEW independent split. Same-seed reruns are reproducibility, not independence.
- Distinguish transport freshness, actual absence/age expiry, duplicates and fresh frozen values. Actual reference expiry clears promoted candidate/last-fit state and requires new multisample support/span; brief pending pair skew can abstain without erasing current support. Test gaps below motion horizon so predictor expiry cannot conceal stale estimator support.
- Coherent reacquisition is not independent calibration truth. Expose source timestamps; count preceding-candidate retrospective fault promotions separately from current admission and persistent origin frames. Bar reacquired provenance from independent body/reference anchors.
- Combine quaternion tangents in one world frame and left-multiply prediction. Test noncommuting axes, q/-q and actual irregular intervals. Shared SE3 generators rotate all native positions about one origin and PREmultiply orientations; known-reference truth is T0*inverse(F).
- Score identical saved bytes across model/body/reference/recovery lanes; labels reach scorer only. Report frame/incident/class/role denominators, clean prediction availability, warning duration/censoring, current/retrospective wrong admissions and unresolved recovery. Shorter warnings do not establish fewer incidents or better rejection.
- Separate warmed process latency/allocation from full JSONL parse/process/serialize/file-I/O CPU/wall/RSS. Stress maximum identities/admission/control/event churn and same-phase requested heap; requested heap is not RSS and microbenchmarks are not full real-time frame budgets.
- Verify original/historical preservation and archived raw/compressed output hashes/counts. Aggregate totals in code. Require clean final Git and frozen tested source hashes; commit report/evidence separately. Report-only aggregation may summarize results, never quietly rescore labels.

Hardware capture, timestamp mapping, extrinsic truth, publication and active correction are separate authorization/validation boundaries; synthetic scores cannot establish them.
