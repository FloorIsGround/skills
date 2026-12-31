---
name: colab-training-operations
description: "Plan, run, checkpoint, or resume reproducible ML and small language model training on Google Colab through a notebook, the Colab CLI, or VS Code."
license: MIT
platforms: [linux, macos, windows]
metadata:
  author: FloorIsGround
  version: "0.1.0"
  hermes:
    category: mlops
    tags: [mlops, colab, gpu, tpu, training, slm, checkpoints, resume]
---

# Google Colab Training Operations

Use this skill for ML and SLM validation runs and multi-session training on Google Colab. Confirm the authorized compute budget and runtime scope before provisioning a session.

## When to Use

- Sizing an SLM pretraining, fine-tuning, distillation, or single-GPU RLVR run for a Colab GPU or TPU.
- Bootstrapping a repo-first Colab training run via browser, `google-colab-cli`, or VS Code (`Google.colab`).
- Designing disconnect-safe checkpointing across `/content`, Google Drive, private Hugging Face Hub repos, or GCS.
- Resuming a multi-session Colab run across disconnects, GPU SKU changes, or runtime image updates without silently altering the training objective.
- Verifying compute-unit usage, artifact durability, and clean runtime release.

## Prerequisites & Usage Boundaries

- **Account check before provisioning:** Verify available compute units and active sessions via **Connect -> View resources** in the browser or authenticated `colab usage` and `colab sessions` (`google-colab-cli` installed locally via `uv tool install`). Never print OAuth codes, keyring secrets, or tokens in logs or chat.
- **Usage boundaries.** Use Colab's official notebook, CLI, or VS Code interface. Keep RL rollout engines in-process or on loopback. Do not run external web serving, reverse tunnels/proxies, or distributed workers that violate Colab terms; check the [Colab FAQ](https://research.google.com/colaboratory/faq.html) for managed runtime restrictions and route those to an authorized dedicated runtime.
- **Local preflight first:** Never spend compute units debugging syntax, missing imports, tokenizer masks, or save/load bugs that can be caught locally on CPU.

## Procedure

### 1. Fit the workload to an eligible Colab accelerator
- Check the live account meter and assignable runtime shapes (`T4`, `L4`, `A100 40/80GB`, `H100`, `G4 / RTX PRO 6000 Blackwell`, `TPU v5e-1 / v6e-1`). Consult `references/accelerators-and-sizing.md` for VRAM, precision (`BF16`/`FP8`/`TF32`), FlashAttention, and SLM sizing bands.
- Estimate total compute units as `CU = measured_CU_per_hour * attached_hours` across all planned sessions, including staging, compilation, checkpoint upload/readback, and a recovery buffer.
- Rank candidate GPUs by **verified useful training tokens per CU**, not headline VRAM or peak TFLOPS.
- Use a separately authorized GPU environment when the run requires multi-GPU NVLink, a custom container or network topology, or uninterrupted leases beyond Colab's limits.

### 2. Use the six-cell repo-first notebook layout
Keep training code, configs, lockfiles, and tests in the training repository. Start with the [six-cell Python template](templates/colab_train_bootstrap.py) and connect it to the repository's environment setup, data staging, trainer, and checkpoint verification.

1. **Probe & fail fast:** Record GPU SKU, visible VRAM, compute capability (`sm_XX`), driver/wheel CUDA, `torch.__version__`, native BF16 (`is_bf16_supported(including_emulation=False)`), host RAM, and `/content` free disk/inodes. Abort immediately if the assigned runtime violates the run's hardware or disk floor.
2. **Fetch immutable source & pin env:** Checkout an exact Git commit or unpack a checksummed allowlisted source bundle (excluding `.env`, raw private data, and notebook outputs). Install pinned dependencies (`uv sync --locked` or hashed `pip` lock) into an isolated env rather than mutating the kernel in place; reprobe Torch/Triton/attention kernels.
3. **Stage immutable data locally:** Copy approved, revision-pinned datasets and base checkpoints to VM-local `/content/<run>/` scratch and verify SHA-256 manifests. Never train directly over mounted Google Drive random I/O.
4. **Two-step smoke & resume parity:** Run 2 uninterrupted steps vs. 1 step -> durable checkpoint upload -> cold redownload -> fresh-process reload -> step 2. Confirm parameter/optimizer/RNG/cursor parity, peak VRAM, sustained tokens/sec, and checkpoint latency before spending a full session.
5. **Bounded training loop:** Run with explicit step/token caps, a per-session wall-clock ceiling below the runtime limit, and periodic durable checkpoints (starting target: every 10-20 minutes at an optimizer boundary, leaving an explicit margin for final export and readback).
6. **Export, verify & release:** Wait for final upload, read back and checksum from durable storage in a fresh client, verify clean load of exported weights/adapters, then explicitly release the runtime and confirm it no longer appears in active sessions.

### 3. Enforce atomic last-2-verified checkpointing
Follow `references/checkpoint-and-resume.md`:
- Write checkpoints at **committed optimizer boundaries** to `/content` scratch (`step-N.<uuid>.tmp` -> fsync -> SHA-256 manifest -> local load check -> atomic rename).
- Upload to a unique run/step/attempt prefix on the chosen durable backend (private HF Hub, GCS, or Drive). Never overwrite the only known-good checkpoint in place.
- Publish a small completion marker **last**, only after independent readback verifies the remote manifest.
- Always retain the **newest two verified checkpoints** (plus any validation-selected best checkpoint). Prune older checkpoints only after the replacement is verified.

### 4. Survive disconnects and GPU/image changes across sessions
- Persist full resumable state: model/adapter weights, optimizer state, scheduler state + original total horizon, FP16/FP8 scaler, completed global step, processed samples/valid tokens, CPU/CUDA/Python/NumPy RNG, and exact dataloader cursor.
- **Preserve exact effective global batch size** if a reconnected VM lands on a different GPU (`B_global = microbatch * grad_accum * world_size`, summing token losses divided by total valid shifted tokens across the full logical update — never mean-of-microbatch-means on unequal valid lengths).
- Diff the new VM's SKU, CUDA, Torch, dtype, and attention backend against the prior session. Run a 1-step continuation check against the prior checkpoint before resuming production steps; if precision/kernels changed (e.g., BF16 GPU -> T4 FP16), log the regime change explicitly or reject the downshift.

### 5. Control from the workstation and confirm release
Consult `references/workstation-control.md` for Browser, `google-colab-cli` (`colab new` / `exec` / `stop` / `sessions`), and VS Code (`Google.colab`) specifics.
- Closing a browser tab or restarting a kernel does **not** guarantee runtime release. Explicitly stop/disconnect the runtime and confirm zero unintended active sessions via `colab sessions` or **Manage sessions** in a separate check.

## Pitfalls

- **Training directly on mounted Drive:** Causes I/O stalls, quota throttling, and silent corruption; always stage to `/content` and copy atomic snapshots back.
- **Unverified `latest` overwrites:** A mid-upload disconnect corrupts your only checkpoint if you overwrite in place instead of writing immutable step prefixes and keeping two verified copies.
- **Silent batch-size drift on GPU change:** Halving microbatch on a smaller GPU without doubling gradient accumulation (and preserving global valid-token normalization) changes the optimization trajectory mid-run.
- **Assuming T4 supports BF16/FA2/Triton:** T4 (`sm_75`) lacks native BF16, TF32, mainline FlashAttention-2, and upstream Triton (`>=sm_80`); require an explicit FP16+scaler/SDPA fallback or abort.
- **Trusting `colab exec --timeout` as a job deadline:** That flag bounds output silence, not total wall time; enforce an internal wall/step deadline inside the trainer itself.

## Verification Checklist

- [ ] Account CU balance, active sessions, and per-hour rate checked before full run.
- [ ] Local CPU preflight passed before touching Colab.
- [ ] Six-cell hardware probe, pinned install, `/content` staging, and 2-step resume parity passed.
- [ ] Last-2-verified durable checkpoints confirmed by independent readback and SHA-256 manifest.
- [ ] Exported weights/adapters reloaded in a clean process and session release confirmed in active-session list.

## References

- [Accelerators and sizing](references/accelerators-and-sizing.md) covers GPU and TPU selection, compute-unit budgeting, and memory estimates.
- [Checkpoint and resume](references/checkpoint-and-resume.md) covers storage backends, atomic checkpoints, and cross-session verification.
- [Workstation controls](references/workstation-control.md) covers the browser, Colab CLI, VS Code, and provisioning failures.
