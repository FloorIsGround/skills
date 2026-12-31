# Preflight adversarial gate for paid ML experiments

Use this pattern when a corrected baseline must clear technical and scientific review before cloud spend.

## Gate structure

Keep paid compute at NO-GO until three short, independent lanes return final verdicts against the current post-fix code:

1. **Mathematical correctness:** update algebra, residual tracking, deployment-grid invariants, degenerate coordinates, non-finite handling, and objective monotonicity.
2. **Experimental design:** fit/evaluation separation, sample-to-parameter conditioning, objective labeling, complete-model scope, and held-out metrics.
3. **Reproducibility and recovery:** exact source/data provenance, checkpoint binding, deterministic replay, strict export validation, hardware sizing, and interrupted-run recovery.

A timed-out reviewer without a final verdict does not count as review completion. Preserve useful partial findings, reconcile them, and dispatch a narrowly scoped replacement. Name exact files, provide the working venv/path when execution might be needed, cap tool calls, and require `GO/PASS` or `NO-GO` with blocker/high evidence.

## Conditioning before spend

For calibration-fitted parameters, compute the largest design width before provisioning. Require a defensible sample-to-coordinate ratio for the primary experiment and make lower-ratio runs explicit sensitivity controls. A practical default gate is at least 4 observations per fitted coordinate unless stronger regularization or rank evidence justifies otherwise.

Example for one scale per 128 input weights and a 12,288-column projection:

- 96 fitted scales per output row;
- 128 samples = 1.33 per coordinate (sensitivity-only);
- 512 samples = 5.33 per coordinate (defensible primary fit).

Record this diagnostic in the run contract and reject low-ratio primary runs unless an override is explicitly logged.

## Derive dataset isolation; do not assert it

A report field such as `calibration_is_disjoint = true` is not evidence. Derive and store the proof:

- exact array role and raw-content hash;
- one frozen protocol hash;
- source tuple `(repository, configuration, split, revision)` for each role;
- zero overlap among recorded source-row hashes;
- rejection when calibration and evaluation share a source partition.

Distinct whole-array hashes alone do not prove source disjointness.

## Restartable final export

Atomic per-unit checkpoints protect paid work even when final artifact-directory writes are not atomic. Bind each checkpoint to source tensor bytes and the complete run fingerprint. On export interruption, preserve validated checkpoints, remove only partial export directories, and reassemble. Verify final numerical identity with a canonical sorted tensor-content hash rather than relying only on container-file bytes whose metadata ordering may vary.

## Launch packet

Before renting, prepare and syntax/test:

- a bounded resume-aware workload runner;
- complete artifact validation and independent invariant checks;
- frozen held-out evaluation;
- a retrieval checksum manifest;
- an independent stop/grace/destroy lease watchdog;
- a current capable-offer shortlist and conservative all-in estimate;
- explicit retrieval, local readback, standalone destroy, and active-list confirmation steps.

Do not launch merely because code tests pass; launch after all required review lanes clear and confirmed blocker/high findings are reconciled.
