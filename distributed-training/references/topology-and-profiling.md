# Parallelism Topology, Distributed Checkpointing & Profiling

Reference for `distributed-training`.

## 1. Parallelism Selection Order

| Bottleneck | First Strategy to Test | Key Invariants |
| --- | --- | --- |
| Fits on 1 GPU | Single GPU + grad accum + activation ckpt | Establish eager parity and baseline useful tok/s first. |
| Fits replicated across GPUs | **DDP** | Simplest scaling; keep until comm or input stalls dominate. |
| Model + optimizer state exceeds 1 GPU | **PyTorch FSDP2 (`fully_shard` + `DeviceMesh`)** | Prefer FSDP2 over FSDP1 for DTensor composability, clean mixed precision, and `torch.compile`. Tune wrap policy, `reshard_after_forward`, activation ckpt, and dtype one at a time. |
| Per-layer activation/compute > 1 GPU | **TP (intra-node NVLink only, <=8 GPUs)** | Keep within high-bandwidth NVLink domain; audit replicated norm grads (QK-Norm/RMSNorm). |
| Model exceeds intra-node TP+FSDP | Hybrid inter-node FSDP vs. **PP** | Add PP only when cross-node FSDP traffic outweighs pipeline bubble and checkpoint complexity. |
| Extreme context activations | **CP (Ring or Ulysses attention)** | Verify length divisibility, packed block-diagonal mask semantics, and KV exchange parity. |
| Sparse MoE capacity | **EP** | Compare max-rank expert load, dropped/rerouted tokens, and all-to-all time against useful tok/s. |

## 2. Distributed Checkpointing & Resume
- Check installed PyTorch / TorchTitan / DCP versions for DTensor layouts, compile boundaries, and resharding support.
- Use `torch.distributed.checkpoint` (DCP) or the trainer's native distributed checkpoint API for resumable sharded state; explicitly gather/export portable weights (`FULL_STATE_DICT` / safetensors) separately and validate clean reload in the target inference engine.
- Persist and restore: model/adapter weights, optimizer state, scheduler + original horizon, scaler, per-rank CPU/CUDA/Python/NumPy RNG, exact per-rank dataloader cursor, and rank mapping. Verify world-size resharding explicitly if you plan to resume on a different GPU count.

## 3. Profiling, MFU & Hang/OOM Forensics
- **Throughput & MFU:** Measure synchronized end-to-end step wall time, **useful tokens/sec/GPU** (excluding padding), and `MFU = declared_step_FLOPs / (step_seconds * num_gpus * peak_device_FLOPs_at_dtype)`. Explicitly disclose whether FLOPs include activation recompute, MoE active experts, and vocab head.
- **`torch.profiler`:** Capture 2-3 steps *after* warmup/compile; inspect compute vs. NCCL collectives vs. host dataloader wait vs. compile/recompile tails across max-rank timelines (never sum overlapping async streams).
- **OOM diagnosis:** Record PyTorch CUDA memory snapshots (`torch.cuda.memory._record_memory_history`) alongside `nvidia-smi --query-gpu=memory.used` to catch allocations outside PyTorch's caching allocator (e.g., vLLM, Triton, ggml).
- **NCCL hangs & rank desyncs:** Enable **PyTorch Flight Recorder** (`TORCH_FR_BUFFER_SIZE`), inspect rank-local collective sequence/tensor shapes and upstream dataloader/step counters, and reproduce length-skewed batches with production packing.

## Sources

- [PyTorch FSDP2 Tutorial](https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html)
- [PyTorch CUDA Memory Snapshots](https://docs.pytorch.org/docs/stable/torch_cuda_memory.html)
- [PyTorch Flight Recorder Tutorial](https://docs.pytorch.org/tutorials/unstable/flight_recorder_tutorial.html)
- [TorchTitan](https://github.com/pytorch/torchtitan)
