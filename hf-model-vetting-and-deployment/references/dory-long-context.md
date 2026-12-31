# Dory BF16 long-context preflight

Use for NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16; refresh releases, offer prices and wheel availability before deployment. These are source-derived capacity estimates, not measured runtime results.

## Runtime discovery

- Query GitHub API PR 60149 plus releases/latest; do not trust an outdated model-card statement that support remains under review. At inspection on 2026-10-26, PR merged 2026-10-25T11:13:23Z at 75fc05a53a366068f534a61ab3ee6b50485419f2. Latest stable v0.32.0 (Oct 18) registry lacked Dory. A published x86_64 nightly wheel existed at https://wheels.vllm.ai/75fc05a53a366068f534a61ab3ee6b50485419f2/vllm/ . Pin a supporting commit rather than installing an unsupported stable release or following moving PR head.
- Inspect wheel CUDA variant against actual host driver. At this commit default nightlies were cu129, cu130 was another supported variant; commit-specific and nightly cu128 indices returned 404. Do not invent a cu128 nightly install URL.
- CUDA 12.8 max on Vast is not an absolute rejection of CUDA 12.9 binaries: CUDA 12.x minor compatibility exists, but newer PTX/JIT features can fail on older drivers. Treat old-driver operation as unverified; prefer a newer-driver host for a first experiment rather than burning rental time compiling. Container runtime does not upgrade the host driver.
- Inspect actual model source for native architecture. Do not assume generic Transformers backend works: PR discussion identifies duplicate per-loop virtual attention layers, MLP-only layers and learned vocabulary scaling as incompatibilities.

## Capacity calculation

Pinned model config at b366b87f762ea334ba3eb55912031baba1515810: 3,975,229,440 BF16 parameters (~7.40444 GiB raw); context 262144; head_dim=256, KV heads=4, sliding window=1024. 72 configured modules include MLP-only modules, not 72 attention layers. Input/recurrent/output module counts are 16/40/16, with alternating attention/MLP. Physical attention counts: 9 full + 27 sliding. Recurrent block contributes 5 full + 15 sliding per application.

BF16 KV per layer/token is 2(K,V)*4*256*2=4096 bytes. At one 262144-token sequence, assuming hybrid sliding-window reclamation:
- Two loops, per_loop: 14 full + 42 sliding, ~14.1641 GiB KV; weights+KV ~21.5685 GiB.
- Four loops, per_loop: 24 full + 72 sliding, ~24.2813 GiB KV; weights+KV ~31.6857 GiB.
- last_loop at any loop count: 9 full + 27 sliding, ~9.10547 GiB KV; weights+KV ~16.5099 GiB.

Exclude block/group padding, temporary live SWA allocations, prefill activations, workspaces, CUDA graphs and runtime overhead from those estimates. Verify allocator-reported capacity and a real long request before calling a 48 GiB card proven. Cache allocation may use most configured GPU utilization even when logical resident KV is smaller.

## Experimental baseline

- Preserve BF16 weights and BF16 KV; begin with publisher-recommended two loops and per_loop mode, concurrency 1, chunked prefill with bounded batched tokens. Do not copy publisher max-num-seqs=128 onto one card as evidence of 128 long sessions.
- Add last_loop and four-loop arms separately. Last-loop caching changes semantics and can be prefill-chunk dependent. PR discussion traced reported FP32 drift largely to Triton default TF32 precision; this is not proof of an unresolved shared-cache defect. Record backend and chunk size when comparing cache modes.
- Test streaming chat and requested tool/schema features, then retrieval at multiple positions over increasing exact-token context lengths, measuring TTFT, decode speed, peak VRAM and finish reason. max_model_len includes prompt+output; leave output space below 262144 and verify no truncation.
- Keep endpoint on loopback with SSH tunnel, or explicitly authenticate remote exposure. Use public/synthetic prompts on rented hosts. No rental without explicit bounded spending approval and independent teardown watchdog.
