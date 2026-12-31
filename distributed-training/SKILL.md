---
name: distributed-training
description: "Validate training steps, sharding, and throughput."
license: MIT
metadata:
  author: FloorIsGround
  version: "0.1.0"
  hermes:
    category: mlops
    tags: [mlops, pytorch, fsdp2, distributed, silent-bugs, profiling, torch-compile]
    related_skills: [llm-pretraining, llm-training-workflows, dataset-ingestion-and-conversion, colab-training-operations, training-experiment-methodology]
---

# Distributed Training, Step Preflight & Systems Profiling

Verify that a single-GPU or multi-GPU training step actually computes the intended loss, gradients, and weight updates — and profile real memory, compute, and communication bottlenecks. Applies **before** scaling a single-device Colab run as well as multi-GPU FSDP2/TP/PP/CP/EP jobs. Objective design belongs to `llm-pretraining` or `llm-training-workflows`; tokenized fixtures belong to `dataset-ingestion-and-conversion`.

## When to Use

- Running the mandatory 4-stage silent-bug preflight before spending Colab CU or cluster hours.
- Debugging "loss drops, model is broken" bugs: grad-accumulation weighting bugs, double-reduced replicated norms, frozen-parameter decay, `model.eval()` stuck on, BF16 low-LR update underflow, or silent NaN skips.
- Setting up or migrating to PyTorch **FSDP2 (`fully_shard`)**, `DeviceMesh`, TP/PP/CP/EP, or `torch.compile`.
- Profiling MFU, tokens/sec/GPU, step-time breakdown, CUDA memory snapshots, or diagnosing NCCL hangs via Flight Recorder.

## Procedure

### 1. Run the mandatory 4-stage preflight (`scripts/preflight_step.py`)
Clear all four stages locally (CPU/1-GPU) before scaling (`references/step-parity.md`):
1. **Decoded batch check:** Run `dataset-ingestion-and-conversion/scripts/preflight_data.py` (`audit_chat` + `audit_packing`) on the production collator.
2. **Single-batch overfit (`overfit`):** Disable confounding dropout/regularization and drive loss down cleanly on a small deterministic repeated batch. Confirm every step is finite and predictions follow targets.
3. **Forward/backward/update parity (`token_mean_parity`, `norm_gradients`, `unchanged_fraction`):**
   - Compare 1-device eager FP32 reference against your accumulated/packed/compiled/sharded path on identical inputs and weights.
   - Force **unequal valid shifted target counts** across microbatches and DP ranks (e.g., 1 vs. 3 targets + a 0-target local rank): form the global sum of per-valid-token losses divided once by `global_valid_tokens` (for DDP mean-reducer over `R` ranks, scale each rank's local sum by `R / global_valid_tokens`).
   - Verify frozen tensors keep `grad is None` and unchanged values, replicated norms (including QK-Norm) are not double-reduced by world size, and active BF16 tensors actually update at the planned low LR.
4. **Length stress & fresh-process resume (`resume_parity`):**
   - Exercise max sequence length, extreme short/skewed lengths across ranks, and a zero-valid-token local microbatch.
   - Run `N` continuous steps vs. `N/2 -> save -> spawned fresh process -> load -> N/2` and require identical model, optimizer, RNG, dataloader cursor digests, and loss trace. Test packed, compiled, and mixed-precision features individually before combining.

### 2. Pick the smallest parallelism mesh that fits
Consult `references/topology-and-profiling.md`:
- **Fits on 1 GPU (Colab default):** Use microbatch sizing + gradient accumulation + activation checkpointing before adding complexity.
- **State exceeds 1 GPU:** Prefer **DDP** if replicated model+optimizer fits; otherwise use **PyTorch FSDP2 (`fully_shard` + `DeviceMesh`)** for cleaner mixed precision, DTensor composability, and `torch.compile` compatibility (keep FSDP1 only where legacy deps require it).
- **Intra-node memory/compute:** Add **TP** only across fast intra-node NVLink (up to 8 GPUs).
- **Cross-node / extreme length / MoE:** Add **PP** across nodes when inter-node FSDP traffic dominates; **CP** (Ring/Ulysses) for long-context activations; **EP** for MoE after measuring all-to-all vs. load imbalance.

### 3. Qualify `torch.compile` and kernels before benchmarking
- Run `torch.compile(fullgraph=True)` on the step during bring-up with `TORCH_LOGS="graph_breaks,recompiles"` to expose silent graph breaks, `.item()` syncs, and dynamic-shape recompile storms.
- Bucket sequence lengths so compilation amortizes; always measure cold compile time separately from warmed steady-state throughput.

### 4. Profile before optimizing
- Report **end-to-end step time**, **useful tokens/sec/GPU** (excluding padding), and **MFU** (explicitly declaring whether FLOPs include recompute, MoE active experts, or vocab head).
- Collect synchronized `torch.profiler` traces after warmup to separate compute, NCCL collectives, dataloader stalls, and recompiles (never sum overlapping streams).
- For OOMs: capture PyTorch CUDA memory snapshots + whole-device `nvidia-smi` memory (catches non-PyTorch allocators like vLLM/ggml).
- For hangs: capture rank-local collective sequence/shapes and **PyTorch Flight Recorder** traces.

## Pitfalls

- **Mean-of-microbatch-means loss bug:** Averaging per-microbatch mean losses when valid target counts differ silently reweights short vs. long examples and breaks parity between 1-GPU and accumulated/DP runs.
- **Double-reduced replicated norms:** In TP+FSDP setups, QK-Norm or RMSNorm gradients can silently get reduced twice (`TP x` gradient magnitude) while training loss still decreases.
- **Stuck `model.eval()` after validation:** Leaving dropout/norm layers in eval mode after an eval hook or checkpoint reload silently shifts training dynamics.
- **Silent NaN skipping:** An AMP scaler skipping 40% of updates keeps loss looking flat/smooth while wasting compute; always log `steps_attempted`, `steps_applied`, and `nonfinite_skips`.
- **Untested distributed checkpoints:** Verify save + fresh-process reload (and resharding if world size changes) on a 2-step smoke test before launching a multi-hour run.

## Verification Checklist

- [ ] `scripts/preflight_step.py` (`overfit`, `token_mean_parity`, `norm_gradients`, `resume_parity`) passed on production training step.
- [ ] Unequal valid-token counts and empty local batch tested across accumulation / DP ranks.
- [ ] `torch.compile` graph breaks/recompiles audited and warmed vs. cold timing separated.
- [ ] Distributed checkpoint save + fresh-process reload verified (model, optimizer, scheduler, RNG, data cursor).
- [ ] MFU, useful tokens/sec/GPU, max-rank peak VRAM, and skip counts logged.

## References & Scripts

- [step parity](references/step-parity.md) — Global token-mean derivation, silent-bug diagnostic table (TRAINCheck / OpGuard / SilentTrain Bench), and confident-token CE check.
- [topology and profiling](references/topology-and-profiling.md) — DDP/FSDP2/TP/PP/CP/EP decision table, distributed checkpointing, MFU accounting, CUDA memory snapshots, and Flight Recorder hang debugging.
- [preflight_step](scripts/preflight_step.py) — Executable PyTorch preflight module (`overfit`, `token_mean_parity`, `norm_gradients`, `unchanged_fraction`, `resume_parity`) with CPU self-test.
