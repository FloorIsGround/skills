# SLM Post-Training Adaptation & Distillation Ladder

Reference for `llm-training-workflows`. Focused on 0.5B-8B SLMs on single-GPU Colab (L4/A100/H100/G4) and small multi-GPU clusters. Numerical presets are starting pilot seeds.

## 1. Full FT vs. PEFT Method Selection (0.5B-8B)

| Method | When to Prefer & Starting Pilot Settings |
| --- | --- |
| **Full Fine-Tuning** | 0.5B-3B when domain/reasoning shift is broad, training data is substantial, new layers/vocab were added, or all-linear LoRA plateaus. AdamW peak `1e-5-3e-5` on instruct checkpoints (`5e-5` on continued pretraining/new layers), 1-2 epochs, 3-5% warmup, 8-32K supervised tokens/update. Watch catastrophic forgetting on a broad retention slice. |
| **BF16 LoRA** | Narrow behavior/style/tool adaptation, small datasets, multi-adapter serving, or strong preservation requirements. Start `r=16, alpha=32`, dropout `0-0.05`, peak `1e-4`, targeting all linear projections (`q/k/v/o/up/gate/down`, or validated equivalents for non-standard/hybrid blocks). Use `r=8/16` narrow, `r=32/64` broad. |
| **rsLoRA / DoRA / LoRA+** | **rsLoRA:** scales by `alpha / sqrt(r)` (useful at `r=32/64`; match initial effective scale, e.g., `alpha=16` at `r=64`). **DoRA:** splits magnitude + direction (test at `r=8/16` when low rank binds; check extra VRAM & merge path). **LoRA+:** higher LR on `B` than `A` (pilot `A=5e-5`, `B/A=4x` or `8x`). Always run an ordinary-LoRA control. |
| **QLoRA (NF4)** | When 16-bit base VRAM binds (e.g., 7-8B on L4/A100-40GB). NF4 double-quant + BF16 compute, all-linear `r=16/32`, peak `1e-4`. Re-evaluate merged + requantized export separately — adapter reload over NF4 does not prove GGUF/merged parity. |

**Fair Full-FT vs. LoRA comparison (1B-3B):** Hold data, native template, loss masks, token exposure, and decoding constant; give both proportionate LR grids (e.g., Full `1e-5/3e-5` vs. LoRA `5e-5/1e-4/2e-4`), and measure both target-family gain and general-capability retention. On the exact target interpreter and wheel, run a real CUDA/low-bit forward+backward at intended precision, inspect per-dtype live storage after PEFT preparation (catching upcast OOMs), and smoke the longest complete training and validation batches through save/reload with optimizer resident; match prepared casts across arms or label unprepared recovery as a distinct regime.

## 2. Five-Stage Distillation Ladder (Force Multiplier for SLMs)

1. **Offline Trace SFT (cold start):** Sample 2-4 verified teacher solutions per prompt, verify answers/execution, keep distinct valid approaches + a concise variant, render in the student's native template, hold out entire problem/tool families, and supervise assistant tokens + EOS only. Build every action target strictly from the **causal prefix available at dispatch** — after stripping reasoning or pruning history, audit every argument and downstream dependency for retained evidence, keep supplied-history imitation distinct from sandbox-verified trajectories, and loss-mask context that must remain visible. Cheap and reusable, but never exposes the student to recovering from its own erroneous prefixes.
2. **Online Teacher Scoring (GKD / OPD):** Sample completions from the **current student** on training prompts, then score teacher next-token logprobs on those exact student prefixes (including mistakes).
   - Token-level reverse KL at fixed sampled prefix: `sum_v p_s(v) * [log p_s(v) - log p_T(v)]` (forward KL swaps `p_s`/`p_T`; MiniLLM sequence reverse KL additionally accounts for prefix visitation).
   - Requires **aligned tokenizers** between teacher and student; for mismatched vocabularies, stick to verified trace SFT or a separately validated cross-tokenizer objective.
3. **Memory-Limited Top-k Scoring:** A full-vocab BF16 logit tensor at `2048 x 128K` is ~0.5 GB per sequence per model. Run the frozen teacher under `torch.inference_mode()`, chunk sequences/logits with FP32 `logsumexp`, or distill top-k logits (`k=32` vs. `k=128`, comparing teacher-top vs. union + sampled token). Check captured probability mass and verify ranking/gradient agreement against full-vocab KL on a small audit slice.
4. **First Single-GPU Colab Pilot (A100/H100 40-80 GB):** 0.5B-3B student (LoRA/full) + frozen 3B-8B BF16 teacher (~6-16 GB weights). Prompt <=512, completion <=512, microbatch 1-2, grad accum 8-16, temp `0.7-1.0`, `top_p=1.0`. Alternate `student rollout -> frozen teacher score (no graph) -> student update -> resample`. Start `50% offline / 50% on-policy` tokens, shifting higher on-policy if dev improves. Compare against offline trace SFT at matched student tokens while reporting teacher FLOPs and wall time.
5. **OPD -> RLVR Warm Start:** Dense token-level teacher supervision often rescues zero-success prompts into the mixed-success regime needed by GRPO/DAPO. Test `trace-SFT -> RLVR` vs. `trace-SFT -> OPD -> RLVR` at matched RL budget, tracking `pass@1`, `pass@k` (watch premature diversity collapse!), and total teacher+RL compute.

## 3. Preference Optimization & Saved-Policy Gate

- **DPO / SimPO / IPO / KTO:** Use DPO for same-prefix pairs (`beta` pilot grid `0.1-0.5`), SimPO/IPO to curb length bias and simultaneous chosen/rejected probability collapse (or ablate an NLL/SFT anchor), KTO for unpaired desirable/undesirable labels, and iterative online DPO when offline pairs drift stale.
- **Saved-policy checks:** Reload onto a fresh base; test adapter enabled vs. disabled; verify native within-turn `reasoning_content` retention and older-turn elision; evaluate actual sandbox-dispatched tool actions (not prose alone). Per supported native mode, replay original generated token IDs through the pinned native grammar — including **one legal prose-prefix call, one partial opener+EOS, and one correct answer truncated at the token cap** — scoring syntax, dispatch, verified outcome, and finish reason separately (and re-running the sentinel after reload). Include dev-time closed-loop action, no-tool, recovery, and exact-field content probes with an independent per-mode retention floor before promoting from lower NLL or supplied-history accuracy.

## Sources

- [LoRA Without Regret (Thinking Machines, 2025)](https://thinkingmachines.ai/blog/lora/) · [LoRA+ (2402.12354)](https://arxiv.org/abs/2402.12354) · [rsLoRA (2312.03732)](https://arxiv.org/abs/2312.03732) · [DoRA (2402.09353)](https://arxiv.org/abs/2402.09353) · [QLoRA (2305.14314)](https://arxiv.org/abs/2305.14314)
- [GKD: On-Policy Distillation (2306.13649)](https://arxiv.org/abs/2306.13649) · [MiniLLM (2306.08543)](https://arxiv.org/abs/2306.08543) · [DeepSeek-R1 (2501.12948)](https://arxiv.org/abs/2501.12948)
- [DPO (2305.18290)](https://arxiv.org/abs/2305.18290) · [SimPO (2405.14734)](https://arxiv.org/abs/2405.14734) · [KTO (2402.01306)](https://arxiv.org/abs/2402.01306)
