# Public SLM Research Playbook

Build controlled transfer experiments from public model cards, datasets, and reports. Check the precise source revision and license before using an artifact.

| Lab | Signature SLM Techniques to Borrow | Colab-Feasible Transfer Experiment |
| --- | --- | --- |
| **Cactus Compute (`Cactus-Compute`)** | **Needle 3** (8-29 MB tool-calling/extraction SLMs, exportable depth rungs, schema-derived byte grammar, `cactus` local runtime). | Generate schema-grounded synthetic tool datasets including near-duplicate tools, missing args, ambiguous prompts, and no-call abstentions; hold out entire tool families; score grammar validity, tool choice, arg exact match, and abstention separately; test sliced depths + quantized export on target device. |
| **Liquid AI (`LiquidAI`)** | **LFM2 / LFM3-1.7B** (gated short-conv + sliding-window + global GQA hybrids; tempered decoupled top-k logit distillation; difficulty-ordered curriculum; agentic/long-context tail; device-in-the-loop selection). | Compare dense GQA vs. gated short-conv/GQA hybrid at 50M-300M; run same-tokenizer top-k KL distillation vs. trace SFT (accounting for mass outside top-k); ablate a small curated agentic tail. |
| **Hugging Face Smol (`HuggingFaceTB`)** | **SmolLM2 / SmolLM3** (FineWeb-Edu + Stack-Edu + FineMath + Cosmopedia v2 synthetic textbooks; staged annealing; documented 4K->32K->64K long-context + reasoning-mode recipes; 49,152-token vocab). | Reuse pinned FineWeb-Edu/FineMath/Stack-Edu mixtures and 49k tokenizer as a strong dense control; ablate 0% vs. 5% verified synthetic textbooks at matched tokens. |
| **Qwen (`Qwen`)** | **Qwen3.5-2B / Qwen3.8** (Gated DeltaNet + periodic global attention hybrids; strong compact bases & reasoning/tool templates). | Benchmark Gated DeltaNet + periodic GQA at proxy scale; use Qwen checkpoints for same-tokenizer logit KD vs. cross-family trace SFT while enforcing identical tool templates and reasoning-token accounting. |
| **Prism ML (`prism-ml`)** | **Bonsai 1.7B** (`Q1_0` 1-bit binary GGUF compression & fast edge runtimes). | Compare serialized artifact size (including scales & FP16 tensors), batch-1 TTFT/decode, and accuracy across Q1_0 vs. Q4_K_M vs. BF16 on identical prompts. |
| **PleIAs (`PleIAs`)** | **Baguettotron / SYNTH / Common Corpus** (provenance-first open pretraining & verified synthetic curricula). | Compare verified synthetic text against subject/difficulty-matched natural text with strict family holdouts and prompt/verifier lineage tracking. |
| **Nous Research (`NousResearch`)** | **Hermes function-calling datasets**. | Use as format seeds, then harden with adversarially similar tools, multi-turn error recovery, and unseen-schema holdouts. |
| **Zyphra (`Zyphra`)** | **Zamba2-1.2B** (Mamba + shared-weight attention hybrid). | Isolate shared-weight attention as a standalone ablation — note weight sharing cuts resident params but still incurs per-occurrence compute and KV traffic. |
| **Prime Intellect** | **SYNTHETIC-1** (verifier-filtered reasoning trace generation). | Replicate the executable verifier contract on a small shard: deterministic tests/answers, explicit rejection logs, per-problem diversity caps, and transfer to independently authored tasks. |

## Sources

- [Cactus Compute Needle 3](https://huggingface.co/Cactus-Compute/needle3) · [Cactus Repo](https://github.com/cactus-compute/cactus)
- [LiquidAI LFM2 (2511.23404)](https://arxiv.org/abs/2511.23404) · [LFM3 Blog](https://huggingface.co/blog/LiquidAI/lfm3)
- [SmolLM2 (2502.02737)](https://arxiv.org/abs/2502.02737) · [SmolLM3 Blog](https://huggingface.co/blog/smollm3)
- [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) · [Prism ML Bonsai](https://huggingface.co/prism-ml/Bonsai-1.7B-gguf) · [PleIAs Baguettotron](https://huggingface.co/PleIAs/Baguettotron) · [Zyphra Zamba2-1.2B](https://huggingface.co/Zyphra/Zamba2-1.2B) · [Prime Intellect SYNTHETIC-1](https://www.primeintellect.ai/blog/synthetic-1-release)
