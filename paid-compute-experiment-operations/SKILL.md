---
name: paid-compute-experiment-operations
description: "Run paid remote ML experiments safely end to end."
license: MIT
metadata:
  author: FloorIsGround
  version: "2.0.0"
  hermes:
    category: mlops
    tags: [mlops, cloud, gpu, colab, cost-control, experiments, reproducibility, teardown]
    related_skills: [colab-training-operations, training-experiment-methodology]
---

# Paid Compute Experiment Operations

Provider-neutral lifecycle skill for running cost-incurring remote ML experiments without losing artifacts or leaving compute billable.

Choose a runtime whose accelerator, lease length, and interruption policy fit the workload. Include data staging, checkpoint export, and recovery time when comparing cost.

## When to Use

- Authorizing and bounding spend on Google Colab compute units, Vast.ai instances, cloud VMs, or serverless GPUs.
- Running a bounded remote training, distillation, RLVR, evaluation, or quantization job.
- Protecting multi-gigabyte checkpoints and receipts before releasing or destroying a remote resource.
- Auditing whether a paid experiment is truly complete, locally verified, and cleanly released.

## Core Invariant

A paid experiment is complete only when all four conditions hold:

1. the bounded workload has reached an explicit terminal state;
2. required outputs and receipts are preserved and verified outside the remote resource;
3. the billable compute/storage resource is released or destroyed (or explicitly retained under a new lease); and
4. provider-native active-resource listing confirms zero unintended active sessions or billable disks.

A closed browser tab, a stopped VM with billable storage, or an unverified download is not complete. An agent claiming teardown succeeded is not provider evidence.

## Procedure

### 0. Clear the technical and scientific preflight gate
Before comparing offers or provisioning compute, verify the post-fix workload across three independent lanes: mathematical correctness, experimental design/dataset isolation, and reproducibility/recovery (`references/preflight-adversarial-gate.md`). A timed-out review lane does not count. Reconcile blocker/high findings before switching NO-GO to GO.

For two-phase stability-before-quality runs (sensitivity gate before primary paid phase), follow `references/gated-sensitivity-runs.md`.

### 1. Choose the hosted runtime
- **Hosted notebooks.** Check available accelerators, the account balance and active sessions. Include setup, compilation, and checkpoint readback when comparing useful training tokens per compute unit. See `colab-training-operations` if available.
- **Dedicated or marketplace GPUs.** Use these when the workload requires guaranteed hardware, multi-GPU interconnects, custom containers or networking, or longer leases. Compare compute, persistent storage, and transfer charges together.
- **Project adaptation & data boundary:** Keep code and private data strictly separate; use an allowlisted, checksummed source bundle and confirm explicit permission before transferring private data or prompts to any remote runtime (`references/ephemeral-runtime-adaptation.md`).

### 2. Define a lease before provisioning
Record before launching:
- provider, account/project, accelerator shape/offer, and region/runtime ID;
- expected rate (CU/hr for Colab; GPU + disk + transfer for VM rentals) and approved total budget;
- expected duration, hard internal stop time, and export/recovery margin;
- durable artifact destination, local verification destination, and minimum acceptance criteria.

Reserve orchestration/tool budget for readiness checks, progress inspection, retrieval/readback, release/destroy, and active-list confirmation. Never launch paid compute near a session or context ceiling.

### 3. Use least-privilege credentials
- **Colab:** Use official OAuth/keyring or documented ADC flows (`colab-training-operations`); never paste OAuth codes or tokens into chat, notebooks, or repo files.
- **VM/API providers:** Prefer a dedicated revocable key scoped to instance lifecycle only (no billing or key-management permissions). Never embed secrets in scripts, logs, or source control, and never copy private keys across hosts.

### 4. Make the workload bounded and restartable
- Enforce an internal wall-clock deadline independent of the agent loop or CLI timeout.
- Write atomic checkpoints at optimizer or per-unit boundaries and replicate off-instance periodically (last-2-verified pattern for Colab; periodic off-instance sync for VMs).
- Separate portable final weights/adapters from heavy temporary optimizer/cache state.
- Emit a machine-readable closeout receipt with source/data/model revisions, hardware/image segments, steps/tokens, elapsed time, and artifact hashes.
- For dedicated remote model servers where data stays local, bind privately over an authorized SSH tunnel (never public serving, and never tunnels on Colab).

### 5. Monitor without blind polling
Use tracked background execution with completion notifications where supported. Treat `offline`, `unknown`, `exited`, preemption, disconnect, disk-full, and non-finite training state as explicit terminal branches with cleanup actions.

### 6. Retrieve and verify before secondary work
Immediately on workload exit (before report writing, plotting, or analysis):
1. inventory expected outputs and sizes;
2. transfer or verify remote durable artifacts, manifests, logs, and exact source/config revisions;
3. compare remote vs. local per-file SHA-256 checksums;
4. run local readback/reload validation from a clean process;
5. only then release/destroy the compute resource.

### 7. Keep release/teardown isolated and backed by a watchdog
- Release the exact resource using the provider's lifecycle command. Verify its absence and check for retained billable storage with a separate provider-native listing.
- [Independent watchdog](references/lease-watchdog-pattern.md). For unattended paid rentals, set a provider-native deadline or run an independent watchdog on a reliable scheduler. Define stop, export grace, and final release deadlines before launch.

### 8. Reconcile billing and retain the run record
Record provider resource/session ID, lease times, device/image segments, resume/parity verdicts, cumulative steps/tokens, remote/local checksum manifests, artifact reload verification, release/destroy confirmation, and observed CU or dollar cost (plus any authorized persistent storage). Log failed or aborted runs honestly rather than omitting them.

## Pitfalls

- **Spending compute on local bugs:** Always run CPU syntax, mask, shape, and resume tests before provisioning.
- **Confusing stop with cleanup:** On Vast.ai/VMs, stopped instances keep billing disk; on Colab, closing a tab or restarting a kernel does not guarantee session release.
- **Remote-only checkpoints:** A watchdog or preemption can cleanly terminate a runtime and wipe the only copy of your run.
- **Incomplete resume reports:** Merged multi-session runs must aggregate coverage, cumulative steps/tokens, and per-segment hardware/image records explicitly.
- **Finite != stable:** Passing NaN/Inf checks does not prove healthy training dynamics; inspect per-layer activation/gradient magnitudes and held-out metrics (`references/gated-sensitivity-runs.md`).

## Verification

Complete only when provider-native output confirms zero unintended active sessions/instances/disks, local tools independently validate preserved artifacts and checksums, and observed CU/cost accounting is recorded. If cleanup is blocked by an approval or auth error, report the resource as **still presumed active** immediately.

## References

- [ephemeral runtime adaptation](references/ephemeral-runtime-adaptation.md) — Provider-neutral repo bundling, data-privacy boundary, and checkpoint/isolation preflight for ephemeral notebooks and VMs.
- [preflight adversarial gate](references/preflight-adversarial-gate.md) — Three-lane pre-spend review gate, conditioning checks, and restartable export contract.
- [gated sensitivity runs](references/gated-sensitivity-runs.md) — Two-phase stability-before-quality run pattern and executable acceptance gates.
- [lease watchdog pattern](references/lease-watchdog-pattern.md) — Deterministic external lease watchdog design for unattended compute.
