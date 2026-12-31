---
name: llm-training-workflows
description: "Post-train SLMs and LLMs, distill, or edit weights."
license: MIT
metadata:
  author: FloorIsGround
  version: "2.0.0"
  hermes:
    category: mlops
    tags: [mlops, slm, post-training, sft, peft, distillation, dpo, rlvr, grpo, dapo, weight-editing]
    related_skills: [dataset-ingestion-and-conversion, distributed-training, rl-environment-training, colab-training-operations, llm-pretraining, training-experiment-methodology]
---

# LLM & SLM Post-Training, Distillation, RLVR & Weight Editing

Adapt existing SLM/LLM checkpoints (0.5B-8B+ on Colab or multi-GPU) via SFT, PEFT (LoRA/DoRA/rsLoRA/QLoRA), off-policy or on-policy teacher distillation, preference optimization (DPO/SimPO/KTO), verifiable-outcome RL (GRPO/Dr. GRPO/DAPO/GSPO/CISPO), or direct weight-space editing. Use `llm-pretraining` for from-scratch/continued pretraining and architecture design, `distributed-training` for step parity/sharding, and `rl-environment-training` for multi-step simulator or tool-environment trajectory semantics.

## When to Use

- Choosing between Full FT vs. LoRA/DoRA/rsLoRA/QLoRA for a 0.5B-8B SLM on Colab.
- Running offline trace SFT or **on-policy teacher distillation (OPD / GKD)** to transfer reasoning/tool capability into a small model.
- Running preference optimization (DPO/SimPO/IPO/KTO) or verifiable RL (GRPO/Dr. GRPO/DAPO/GSPO/CISPO) with anti-entropy-collapse and anti-length-hacking safeguards.
- Diagnosing and correcting **Training-Inference Mismatch (TIM)** across vLLM/SGLang rollout engines and trainers (TIS/MIS/IcePop, Score Centering).
- Selecting a training stack for the target algorithm, model support, and accelerator.
- Performing direct checkpoint weight editing without gradient training.

## Procedure

### 1. Define behavioral contract, inference modes, and evidence admission
- Optimize verified task completion and reasoning-token economy — never blanket answer brevity. Preserve useful explanations, code, and requested detail; keep answer verbosity separate from reasoning effort.
- Declare all supported inference modes (e.g., native thinking on/off, tool calling) up front. Never promote an adapter globally from pooled gains if a required mode or unseen task family regresses. If building an explicitly no-thinking specialist, label that restricted support honestly.
- Keep private traces local; separate screened candidates from training-approved supervision (`references/decision-assisted-trace-curation.md`).

### 2. Choose the adaptation method from supervision & SLM budget
Consult `references/adaptation-and-distillation.md` and `references/framework-router-2026.md`:
- **SFT (Full FT vs. PEFT):** Use verified demonstrations for native format, tool grammar, and reasoning cold start. At 0.5B-3B, compare **Full FT** (`lr ~1e-5-3e-5`, 1-2 passes) against **all-linear BF16 LoRA** (`r=16, alpha=32, lr ~1e-4`) on identical masks and token exposure when domain shift is broad or new modules/vocab were added. Use **QLoRA** (NF4 + BF16 compute) when VRAM binds.
- **On-Policy Distillation (OPD / GKD):** When a stronger same-tokenizer teacher is available, sample student prefixes and score teacher top-k/full distributions (reverse KL / GKD) to fix the student's own errors and warm-start RLVR — often higher leverage for SLMs than pure offline trace SFT.
- **Preference optimization (DPO / SimPO / IPO / KTO):** Use for style, tone, refusal, or same-prefix preferences; monitor both chosen and rejected logprobs (watch simultaneous drop & length bias; ablate NLL anchor or SimPO).
- **RLVR (GRPO / Dr. GRPO / DAPO / GSPO / CISPO):** Use when executable verifiers provide reliable outcome signal and sampled groups have mixed rewards (`references/rlvr-objectives.md`).
- **Direct weight-space editing:** When no training is requested, exclude backward passes/optimizers and follow `references/weight-space-programming.md` (pristine-base + removal controls, base-hash-bound reapplication, fresh-process reload without hooks).

### 3. Clear data & step preflights before spending compute
- Run `dataset-ingestion-and-conversion/scripts/preflight_data.py` (`audit_chat` + `audit_packing`) to confirm native chat template, within-turn `reasoning_content` retention, older-turn elision, emitted EOS supervision, and observation masking.
- Run `distributed-training/scripts/preflight_step.py` for single-batch overfit, token-mean parity, and fresh-process resume before launching full Colab/cluster runs.
- Print trainable parameter counts, target modules, adapter initialization digest, and prepared-base parity.

### 4. Guard RLVR against verifier hacks, entropy collapse, and TIM
Consult `references/rlvr-objectives.md` and `references/sampler-trainer-mismatch.md`:
- **Fuzz verifiers first:** Test positive controls and adversarial negatives (fabricated completion, malformed/duplicate JSON keys, guessed IDs, stale authorization, truncation/unfinished output) before sampling rollouts.
- **Choose the update deliberately:** Prefer **Dr. GRPO** (removes length bias & noisy group-SD division) or **DAPO** (token-level mean, asymmetric Clip-Higher e.g. `0.20/0.28`, dynamic sampling of mixed groups, soft overlong buffer), or **GSPO/CISPO** when verified on a numeric ratio fixture.
- **Log 3 logprobs per action (`b` sampler, `o` trainer at behavior weights, `c` current learner):** Track engine delta `o-b`, lag delta `c-o`, ESS, ratio tails outside `[0.8, 1.2]`, policy entropy, clip fractions, and `pass@1` vs. `pass@k` (rising `pass@1` with falling `pass@k` signals diversity collapse).
- **Align before correcting:** Match native template/dtype/adapter sync first; add detached TIS/MIS (`IcePop`) or Score Centering when persistent sampler drift appears. For single-GPU Colab RLVR, start with native `generate` or pinned TRL+vLLM `colocate` + sleep mode (`vllm_gpu_memory_utilization ~0.25-0.35`).

### 5. Verify the saved policy, not just training loss
- Reload the saved checkpoint/adapter onto a **fresh base model** (testing adapter enabled vs. disabled, and re-evaluating merged/requantized exports separately — adapter reload does not prove merged-export equivalence).
- Run the **3-check RL/post-training checkpoint gate:** (1) held-out dev eval unseen by the reward/grader, (2) independent audit of high-reward outputs for reward hacks, (3) output distribution diff (length, EOS/truncation, entropy, repetition, `pass@1` vs. `pass@k`) vs. previous checkpoint. Keep the sealed final split under `training-experiment-methodology`.

## Pitfalls

- **Treating oracle/rollout runs as RL learning:** A passing reward harness proves environment readiness, not policy improvement; require finite optimizer deltas and fresh-checkpoint gains.
- **Dropping native within-turn reasoning during tool SFT/RL:** Inspect the model's actual chat template and assert within-turn `reasoning_content` retention vs. older-turn elision.
- **Evaluating generation-capped answers as verbosity wins:** Separate EOS-terminated answers from truncated/unclosed-reasoning runs and count reasoning, tool args, and final text independently.
- **Blindly trusting patched/quantized framework defaults:** Pin exact Unsloth/TRL/vLLM versions and verify native logprob and adapter-sync parity before scaling.
- **Assuming merged/GGUF exports match the LoRA eval:** Always re-test actual multi-turn tool dispatch and stopping after merge and quantization.

## Verification Checklist

- [ ] Behavioral contract, inference modes, and supervision admission frozen.
- [ ] Decoded batch/mask preflight (`preflight_data.py`) and step parity (`preflight_step.py`) passed.
- [ ] Trainable params, target modules, adapter init digest, and framework versions recorded.
- [ ] For RLVR: verifier fuzzed, within-prompt reward variance checked, 3-logprob TIM + entropy + `pass@k` logged.
- [ ] Saved policy reloaded on a fresh base (and merged/quantized export tested if shipping) on held-out tasks.

## References

- [adaptation and distillation](references/adaptation-and-distillation.md) — Full FT vs. LoRA/rsLoRA/DoRA/LoRA+/QLoRA for SLMs, 5-stage distillation ladder (offline trace SFT -> OPD/GKD -> RLVR warm start), and saved-policy checks.
- [rlvr objectives](references/rlvr-objectives.md) — GRPO / Dr. GRPO / DAPO / GSPO / CISPO formulas, bounded SLM RLVR recipe, anti-entropy-collapse and anti-length-hacking controls, and checkpoint gate.
- [sampler trainer mismatch](references/sampler-trainer-mismatch.md) — 3-logprob TIM decomposition, ESS/KL diagnostics, TIS/MIS/IcePop, Score Centering, and single-GPU TRL+vLLM/Unsloth/veRL colocation.
- [framework router 2026](references/framework-router-2026.md) — Unsloth, TRL, Axolotl, TorchTitan/FSDP2, veRL, OpenRLHF, Prime-RL, and minimal PyTorch selection matrix and decision tree.
- [Basic GRPO template](templates/basic_grpo_training.py) is an illustrative TRL starting point. Check its configuration against the installed TRL version and validate the reward on fixtures before use.
- [behavior routing and teacher distillation](references/behavior-routing-and-teacher-distillation.md), [decision assisted trace curation](references/decision-assisted-trace-curation.md), [weight space programming](references/weight-space-programming.md) — Specialized distillation, trace curation, and direct weight-editing references.
- [Agent RL environment labs](references/agent-rl-environment-labs.md) covers replayable tool tasks and rollout evaluation.
- [Privacy Filter fine-tuning](references/openai-privacy-filter-custom-finetuning.md) covers custom span labels and deterministic validation.
