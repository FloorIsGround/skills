# Gated sensitivity-run pattern

Use this pattern when a corrected method needs a cheap numerical-stability transfer test before a primary paid experiment.

## Scientific separation

Define two run classes before provisioning:

- **Sensitivity phase:** intentionally low-sample or reduced-budget evidence used only to test stability, execution, and representation integrity. It cannot enter the primary quality table.
- **Primary phase:** adequately conditioned, table-eligible evidence. It remains prohibited until the sensitivity phase passes unchanged.

Freeze method identity, ratio/regularizer, source revision, initializer, representation, and evaluation protocol across phases. A finite but poor sensitivity result may clear a stability gate; it is not evidence of competitiveness.

## Executable acceptance gate

Run the gate before any `COMPLETE` or `run_complete` marker. Independently require:

1. exact source and protocol revisions;
2. exact method and hyperparameter identity;
3. explicit sensitivity/primary sample-class label;
4. calibration/evaluation source disjointness;
5. complete artifact validity and physical bpw;
6. representation invariants such as fixed signs or scale bounds;
7. finite perplexity, activation, and logit metrics, reparsed rather than trusting one status flag;
8. diagnostic JSON written before a nonzero exit on failure.

Use shell fail-fast behavior (`set -euo pipefail`) so a failed gate cannot fall through to a completion marker. Put gate and independent verification reports into the retrieval manifest.

## Launch sequence

1. Close mathematical, experimental-design, and operational/reproducibility review lanes. A timed-out lane does not count; dispatch a narrower replacement.
2. Run the complete local suite, lint/compile checks, shell syntax, and a local preflight.
3. Query live credit and capable offers; confirm zero unintended active resources using the provider response's actual instances collection, not the number of top-level response fields.
4. Provision only after the frozen gate is GO.
5. Arm the independent lease watchdog immediately and verify its deadline.
6. Verify the remote execution channel and accelerator identity.
7. Create a minimal stage archive, checksum it locally, upload it, and compare the remote checksum before extraction.
8. Install/pin the remote environment, download pinned public inputs, and rerun tests remotely.
9. Run the same preflight remotely and compare source/config/protocol hashes with the local preflight.
10. Launch the bounded job as a tracked background process with completion notification. Start a separate periodic checkpoint/result synchronization process.
11. Verify the exact remote command line and observe at least one real progress record before reporting the run active.

## Custody and cleanup

Synchronize checkpoints frequently but exclude large reproducible temporary materializations. On terminal completion:

1. Retrieve immediately. If the periodic sync process is sleeping between intervals, run one manual transfer instead of waiting while billing continues.
2. Compare every retrieval-manifest entry locally on existence, byte count, and SHA-256.
3. Rerun all independent local checks, not only the artifact parser: representation validation, source-sign verification, source-relative scale verification, and the executable acceptance gate.
4. Stop or confirm completion of the synchronization process.
5. Issue provider destruction as a standalone action, confirm no active resource remains, then cancel the watchdog.
6. Record remaining credit and actual cost before interpretation or a later paid phase.

Interpretation and manuscript work come after this custody checkpoint. If a passed sensitivity phase authorizes a primary phase, still complete retrieval, verification, destruction, and cost accounting first; provision the primary phase as a separate paid lifecycle.

## Finiteness is not stability quality

A gate that rejects NaN and Infinity establishes representability, not useful hidden-state dynamics. After a sensitivity pass, inspect finite metric magnitudes and compare them with the strict baseline:

- per-layer activation NMSE and cosine, especially abrupt finite spikes;
- held-out perplexity and logit KL relative to the baseline;
- trust-region boundary occupancy and scale-ratio tails;
- local-objective improvement versus composed-network behavior.

Report stability and quality separately. A finite sensitivity run can advance under a prospective rule even when its quality metrics fall below the baseline.
