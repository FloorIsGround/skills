# Colab Storage, Atomic Checkpoints & Cross-Session Resume

Reference for `colab-training-operations`. Treat every Colab VM disconnect or preemption as total loss of `/content` scratch disk.

## 1. Storage Backend Selection

| Destination | Best Role | Key Failure Modes & Verification Rules |
| --- | --- | --- |
| **`/content` VM-local SSD** | Active dataset shards, caches, training scratch, temporary checkpoints | Wiped on disconnect/reclaim. Use same-filesystem `.tmp` -> atomic `os.replace` locally, then replicate off-VM. |
| **Google Drive mount** | Medium approved archives and low-frequency checkpoints when Drive is simplest | Grants notebook code access to Drive. Small random I/O and >10k files in one folder cause stalls/errors; subject to quota/bandwidth limits. Always copy archives to `/content` and extract locally. Verify uploads via a fresh API/workstation read, not notebook-local cache. |
| **Private Hugging Face Hub repo** | Named model/adapter revisions and moderate-frequency checkpoints | Use scoped write token (never in cells/logs). `HfApi.upload_folder(..., path_in_repo=unique_prefix, run_as_future=True)` -> await `future.result()` -> verify complete folder at immutable commit hash via cold read. Watch storage quotas and Git/Xet history growth for huge optimizer snapshots. |
| **Google Cloud Storage (GCS)** | Frequent or large resumable checkpoints needing IAM, lifecycle rules, and immutable generations | Use resumable uploads + CRC32C transport checks + SHA-256 content manifest. Write immutable data/marker objects with `if_generation_match=0`. Publish completion marker last; verify readback by pinned object generation. |

## 2. Atomic Last-2-Verified Checkpoint Protocol

1. **Snapshot at a committed optimizer boundary:**
   - Write to `/content/ckpts/step-<N>.<attempt_uuid>.tmp`.
   - Include: model/adapter weights, optimizer state, scheduler state + **original total horizon**, FP16/FP8 scaler state, completed `global_step`, `samples_seen`, `valid_tokens_seen`, CPU/CUDA/Python/NumPy RNG states, exact dataloader shard/cursor/shuffle state, and config/source/data/tokenizer SHA-256 hashes.
   - Flush and `fsync` files + directory, write `manifest.sha256.json`, run a lightweight deserialization check, and atomically rename to `/content/ckpts/step-<N>.<attempt_uuid>`.
2. **Upload immutably without overwriting known-good state:**
   - Push to `<remote_root>/<run_id>/step-<N>/<attempt_uuid>/`. Keep at most one upload in flight; never mutate local snapshot bytes until upload finishes.
3. **Verify cold readback, then publish marker:**
   - Read back `manifest.sha256.json` and verify every file hash/size from the committed remote revision/generation using a fresh client/session.
   - Only after verification succeeds, write `<remote_root>/<run_id>/verified/step-<N>.complete.json` (containing `run_id`, `global_step`, `manifest_sha256`, remote revision/generation IDs, and hardware/image fingerprint). Treat any `latest` pointer as advisory and rebuildable from `verified/*.complete.json`.
4. **Retain last 2 verified checkpoints:**
   - On resume, pick the highest `global_step` with a valid completion marker and matching hashes; fall back to the previous verified checkpoint if anything is corrupt or incomplete.
   - After verifying and marking a new checkpoint complete, prune only checkpoints older than the two newest verified checkpoints. Keep validation-selected best checkpoints in a separate protected prefix.

## 3. Surviving GPU SKU or Runtime Image Changes Across Sessions

Colab can assign a different GPU or updated runtime image on session 2+. Follow these invariants:

1. **Preserve exact effective global batch size:**
   - Maintain `B_global = microbatch * grad_accum * world_size` (e.g., `8 * 4 = 32` sequences/update on A100 becomes `2 * 16 = 32` on L4) over the **identical ordered sequence of examples**.
   - For variable-length or masked sequences, accumulate `local_loss_sum / total_global_valid_shifted_tokens` across the full logical update — never average microbatch means when valid-token counts vary.
2. **Diff environment before touching weights:**
   - Compare old vs. new session: GPU SKU, VRAM, compute capability, CUDA/Torch/Triton versions, dtype/TF32 flags, attention backend, and `torch.compile` status.
   - Never silently downshift precision (e.g., BF16 on A100 -> FP16 on T4) without an explicit compatibility policy, fresh GradScaler initialization, and documented regime change.
   - Move loaded RNG byte tensors explicitly to CPU before calling `torch.set_rng_state` / `torch.cuda.set_rng_state_all` (avoiding `map_location="cuda"` failures).
3. **One-step continuation gate:**
   - When possible, save a 1-step reference probe from the prior session (next batch IDs hash + expected loss/grad-norm/step delta from a disposable clone).
   - On the new VM, verify next batch IDs, valid token count, LR, loss, grad norm, and finite parameter delta on a disposable probe before launching the production continuation loop.
   - Record environment-segment transitions in the run ledger so downstream comparisons know which steps ran on which GPU/image.

## Sources

- [Colab External Data & Drive IO](https://colab.research.google.com/notebooks/io.ipynb)
- [Hugging Face Hub Upload Guide](https://huggingface.co/docs/huggingface_hub/guides/upload)
- [GCS Request Preconditions & Consistency](https://docs.cloud.google.com/storage/docs/request-preconditions)
- [PyTorch Saving & Loading / Reproducibility](https://docs.pytorch.org/docs/stable/notes/randomness.html)
- [Transformers Gradient Accumulation](https://huggingface.co/docs/transformers/grad_accumulation)
