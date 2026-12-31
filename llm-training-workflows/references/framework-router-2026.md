# 2026 SLM Training Framework Router (Colab & Custom-Arch Lens)

Reference for `llm-training-workflows` and `llm-pretraining` (Nov 2026). Scores are 1 (high integration/debug friction) to 5 (most direct fit). Always test the pinned package tuple on a 2-step smoke before committing compute.

## 1. Framework Matrix

| Stack | Colab 1-GPU | Non-Standard Arch | RLVR / Colocate | Debug Transparency | Best Use Case |
| --- | :---: | :---: | :---: | :---: | --- |
| **Minimal PyTorch (`nanochat` / `modded-nanogpt` / LitGPT style)** | 4 | **5** | 1 | **5** | Custom mixers (short-conv, DeltaNet, looped, diffusion, micro-MoE), exact token accounting, custom optimizers/masks, and reference parity. |
| **TRL** | 4 | 3 | **5** | 4 | HF-compatible SLMs needing readable SFT, DPO/SimPO, GKD/OPD, or GRPO/DAPO with native-gen fallback and `vllm_mode="colocate"`. |
| **Unsloth** | **5** | 2 | 4 | 2 | Supported dense/standard SLM families for maximum single-GPU LoRA/QLoRA/GRPO speed on Colab (verify native logprob & merge parity first). |
| **Axolotl** | 3 | 2 | 3 | 3 | Declarative YAML configs for repeatable standard-model runs and multi-GPU FSDP/DeepSpeed jobs. |
| **TorchTitan / Direct FSDP2** | 2 | 4 | 1 | 4 | Multi-GPU pretraining once 1-GPU state binds; wrap your verified PyTorch model directly with `fully_shard` + `DeviceMesh`. |
| **veRL** | 2 | 3 | **5** | 3 | Multi-GPU hybrid RLVR/TIM experiments with explicit IS/IcePop/scoring controls (check Ray overhead on single-GPU Colab). |
| **OpenRLHF** | 2 | 2 | **5** | 3 | Ray-based distributed PPO/GRPO/RLOO hybrid-engine training on multi-GPU nodes. |
| **Prime-RL** | 1 | 3 | 3 | 3 | Async multi-turn agent environment orchestration when separate rollout workers and staleness studies justify setup cost. |

## 2. Quick Selection Tree

1. **New/non-standard architecture, custom mixer, looped depth, diffusion, or custom loss/optimizer?** -> Start in **minimal PyTorch** (eager FP32/BF16 parity -> `torch.compile` -> wrap in **FSDP2** only when multi-GPU state binds).
2. **Standard HF SLM + SFT/LoRA/QLoRA on Colab?** -> **Unsloth** (if exact model/kernel passes parity) or **TRL** (maximum control & inspectability); **Axolotl** when declarative YAML config is desired.
3. **On-policy teacher distillation (OPD / GKD)?** -> Small native PyTorch student+teacher scoring loop or pinned **TRL GKD**; validate logit memory on 1 sequence before adding an inference engine.
4. **Single-GPU Colab RLVR on an SLM?** -> **TRL** with native `generate` first, then `vllm_mode="colocate"` + sleep mode (or **Unsloth GRPO** for supported models). Keep native generation for non-standard architectures unsupported by vLLM.
5. **Multi-GPU RLVR or async agentic RL?** -> **veRL** (TIM/correction control), **OpenRLHF** (Ray hybrid PPO/GRPO), or **Prime-RL** (async environment rollouts). Validate 2 GPUs before scaling, adding staleness and quantization one variable at a time.

## Sources

- [TRL Docs](https://huggingface.co/docs/trl/) · [Unsloth](https://github.com/unslothai/unsloth) · [Axolotl](https://github.com/axolotl-ai-cloud/axolotl) · [TorchTitan](https://github.com/pytorch/torchtitan) · [veRL](https://github.com/volcengine/verl) · [OpenRLHF](https://github.com/OpenRLHF/OpenRLHF) · [Prime-RL](https://github.com/PrimeIntellect-ai/prime-rl) · [nanochat](https://github.com/karpathy/nanochat)
