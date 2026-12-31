# Training-Step Parity & Silent-Bug Diagnostics

Reference for `distributed-training`. Wire `scripts/preflight_step.py` to your production model, loss, optimizer, and checkpoint adapters before scaling.

## 1. Exact Global Token-Mean Weighting & Production Boundary Smoke
For standard causal token-mean CE across `M` microbatches and `D` distinct data-parallel replicas:
- Sum per-valid-token shifted losses (`reduction="sum"`, `ignore_index=-100`) across all microbatches and replicas, then divide **once** by `global_valid_tokens`.
- Under standard DDP (which averages gradients by `1/D`), scale each rank's local loss sum by `D / global_valid_tokens` (accounting for any trainer accumulation divisor already applied). Under sum-reduction collectives, omit the `D` factor.
- Under TP or CP, count each logical token **once** (never multiply by TP/CP replication).
- Test with unequal valid target counts (e.g., 1 vs. 3 shifted targets across microbatches/ranks) and include a zero-valid-token local rank (contributing a graph-compatible zero tensor so collectives stay aligned, and coordinating an all-zero skip cleanly).
- **Production train -> validation -> save OOM gate:** Before scaling, run one worst-shape production `train -> validation/generate -> save` transition with optimizer state still resident (and any grouped/top-k post-collator row expansion active). Log post-expansion rows/lengths alongside PyTorch allocated/reserved and whole-board free VRAM; for offloaded inference, assert execution device and cache device match per layer on the first forward.

## 2. Silent Training Bug Diagnostic Matrix

| Symptom / Failure Mode | Isolating Preflight Check |
| --- | --- |
| Loss falls cleanly, model generates garbage / never stops | Run `dataset-ingestion-and-conversion/scripts/preflight_data.py` (`audit_chat` + `audit_packing`). Check emitted stop supervision, label shift, and cross-doc mask. |
| Norm/bias grads off by TP/FSDP world-size factor | Reconstruct full logical gradients and compare against 1-GPU FP32 reference (`norm_gradients`); inspect extra all-reduce on replicated norms (especially QK-Norm). |
| Trainable weights barely move at low LR | Run `unchanged_fraction` comparing BF16 storage against FP32 master-weight deltas by parameter group and LR; separate genuinely inactive/sparse experts. |
| Frozen parameters drift or distort grad clipping | Assert `p.grad is None` and parameter digest unchanged across step; verify frozen params are excluded from optimizer groups and `clip_grad_norm_`. |
| Model stays in `eval()` after validation/resume | Assert `module.training` flags on every step after eval hooks and checkpoint restores; verify dropout/BN behavior explicitly. |
| Flat/smooth loss with hidden update starvation | Log `steps_attempted`, `steps_applied`, `nonfinite_skips`, and GradScaler scale; inject a tiny controlled NaN/Inf to confirm coherent rank handling and loud logging. |
| Confident-token CE gradient collapse | Test FP32 ordinary CE vs. `softplus(logsumexp(non_target - target))` and FP64 on logits `[9, -9, -9]`, target 0; measure real training margins before modifying fused kernels. |
| Stubborn multi-step divergence across identical stack | Bisect first diverging operator boundary using bitwise fingerprints (OpGuard pattern); use tolerance parity only when reduction order or precision intentionally differs. |

Inject deliberate fault fixtures (TRAINCheck / SilentTrain Bench style — e.g., masked stop, mean-of-means grad accum, stale compiled optimizer state, dropped RNG restore) to prove your preflight actually catches regressions.

## Sources

- [TRAINCheck (OSDI '25)](https://www.usenix.org/system/files/osdi25-jiang.pdf)
- [OpGuard: Bitwise Alignment for Production LLM Training (OSDI '26, pp. 1385-1406)](https://www.usenix.org/conference/osdi26/presentation/zhou-ziming)
- [Aligning Autoresearch / SilentTrain Bench §2 & App. B.3 (arXiv:2610.38882)](https://arxiv.org/abs/2610.38882)
- [A Fix for Softmax and Cross-Entropy (arXiv:2610.31642v1)](https://arxiv.org/html/2610.31642v1)
- [Hugging Face Gradient Accumulation](https://huggingface.co/docs/transformers/grad_accumulation)
