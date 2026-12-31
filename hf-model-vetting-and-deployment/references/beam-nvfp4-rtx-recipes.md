# Beam NVFP4 on four RTX PRO 6000 Blackwell GPUs

## Evidence and its limits

- Exact-hardware third-party benchmark: https://www.millstoneai.com/inference-benchmark/beam-1-0-501b-a23b-nvfp4-4x-rtx-pro-6000-blackwell . Report dated 2026-10-17: official Beam NVFP4, four RTX PRO 6000 Blackwell 96 GB, vLLM, FP8 KV cache, speculative decoding enabled, prompt caching disabled. Reported single-request TTFT: 128K 11.8 s, 256K 27.4 s, 512K 70.3 s, 1024K 201.4 s; single-request decode at 1024K 99.6 tok/s. These are vendor-reported results, not parent-verified execution or guarantees for arbitrary Vast topology/power limits. Public report lacks a pinned engine revision, full launch command and kernel build/configuration. Treat it as deployment evidence, not a fully reproducible recipe.
- Official vLLM recipe: https://recipes.vllm.ai/reflection/Beam-1.0-501B-A23B . At lookup it specifies `vllm/vllm-openai:reflection-beam`, because Beam support was not yet in a release. NVFP4 TP4 command uses `--tensor-parallel-size 4 --kv-cache-dtype fp8 --enable-auto-tool-choice --tool-call-parser beam --reasoning-parser beam`. Recommended Blackwell hardware there is B200/B300 or GB200/GB300, not explicitly RTX SM120. Set `VLLM_ENGINE_READY_TIMEOUT_S=3600` for initial tuning. Recheck current docs and image digest before deployment. Do not present a B200 backend choice as verified on RTX Blackwell.
- SGLang: https://docs.sglang.io/cookbook/autoregressive/Reflection/Beam-1_0 . Its published NVFP4 recipe states B300/GB300; not an exact RTX recipe.
- TokenSpeed: https://lightseek.org/tokenspeed/recipes/models#beam . Beam defaults at lookup apply to SM100-SM103 and were validated on GB200 SM100 only. Do not label this an RTX SM120 recipe.

## Capacity reasoning

Official NVFP4 index: 293616910208 bytes = about 273.45 GiB, not simply 501B * 0.5 bytes; unquantized components and scales matter. Beam has 43 window-512 attention layers plus 9 full-attention layers, 8 KV heads and head_dim 128. BF16 KV per sequence under efficient sliding retention is `4096 * (9 * tokens + 43 * min(tokens,512))` bytes. If every layer retained full context it would be `4096 * 52 * tokens`. Tensor-parallel duplication/layout and actual cache grouping can change resident allocations. BF16-cache fit estimates do not inherit the FP8-cache benchmark's measured capacity or speed.

## Procedure

Distinguish (1) model memory fit, (2) documented backend support, (3) exact-hardware benchmark evidence, and (4) independently reproduced deployment. Search exact model + precision + hardware before concluding evidence is unavailable. Pin the chosen container/checkpoints, inspect SM120 kernel support, verify PCIe P2P and power limits, then test long-context prefill, decode, tool parsing and correctness. Do not rent without current task-specific spending authorization.
