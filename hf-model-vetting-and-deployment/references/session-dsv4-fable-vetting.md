# Session: Vetting DeepSeek-v4-Fable (Chunjiang-Intelligence)

Date: June 24, 2026
Model: https://huggingface.co/Chunjiang-Intelligence/DeepSeek-v4-Fable

## Findings

**Not a standalone model — a fully merged LoRA.** The repo claims to be a LoRA but contains 47 safetensors shards totaling 298.4 GB. `merge_info.json` confirmed it was a merged model (base `deepseek-ai/DeepSeek-V4-Flash` + LoRA with `r=8, alpha=16, scaling=2.0`). The `adapter_config.json` shows the original LoRA params (rank 16, alpha 32, dropout 0.1, targeting q/k/v/o/up/down/gate projections).

**No custom Python code.** Zero `.py` files in the repo. No `modeling_*.py`, no `configuration_*.py`, no shell scripts, no binaries. The model uses the standard `DeepseekV4ForCausalLM` architecture from Transformers. **Weight-level risk: very low.**

**Custom tokenizer dependency.** The model requires `encoding_dsv4` (an external Python package) for message formatting — specifically `encode_messages()` and `parse_message_from_completion_text()`. This package was not found via pip search; may be a closed-source component.

**Behavioral risk: real and by design.** The README explicitly states:
- "autonomous agent engineered for offensive security research"
- "distilled variant of Claude-5-Fable"
- Trained on 80K CTF trajectories via GRPO (RL) for autonomous exploitation
- Can chain reconnaissance → exploitation → verification over 40 turns
- "Capable of autonomously chaining reconnaissance, exploitation, and verification steps"
- Explicit warning not to deploy unsupervised
- Biases/Risks section: "Misuse against unauthorized systems poses a significant risk of real-world harm"

**Training details:**
- Base: `deepseek-ai/DeepSeek-V4-Flash` (284B, MoE, 256 experts, 6 active/tok, 1M context)
- Phase 1: SFT for 3 epochs on 80K CTF trajectories (across web/pwn/rev/crypto categories)
- Phase 2: GRPO (Group Relative Policy Optimization) with programmatic sandbox rewards
- RL reward: flag acquisition + dense milestones + penalty for malformed actions
- Trainable parameters: 0.94B (0.33% of total) via LoRA
- Final evaluation: 58.7% overall solve rate on held-out CTF challenges

## Config Details

- `model_type`: `deepseek_v4`
- `hidden_size`: 4096, `num_hidden_layers`: 43, `num_attention_heads`: 64, `num_key_value_heads`: 1 (MQA)
- `head_dim`: 512, `q_lora_rank`: 1024, `o_lora_rank`: 1024 (Multi-head Latent Attention setup)
- MoE: 256 routed experts, 1 shared expert, 6 experts per token
- `moe_intermediate_size`: 2048
- RoPE: YaRN scaling, factor 16, original max 65536 → effective 1,048,576
- `torch_dtype`: bfloat16
- `quantization_config`: FP8 (e4m3), dynamic activation scaling, 128x128 weight blocks
- `vocab_size`: 129,280
- `transformers_version`: 4.57.1

## Deployment Sizing

- Total weights: ~298 GB at native FP8
- To serve on Vast.ai: 4x A100-80GB ($3-5/hr) or 2x H100-80GB ($2-4/hr)
- vLLM with `--tensor-parallel-size 4` and `--dtype auto` would handle FP8 mixed precision
- Download time at typical Vast speed: 15-60 min
- Disk needed: ~600 GB free
