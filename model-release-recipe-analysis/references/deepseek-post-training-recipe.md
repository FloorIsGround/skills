# DeepSeek Post-Training Recipe — Knowledge Bank (verified 2026-08)

Lineage: V3 (arXiv:2412.19437) → R1 (arXiv:2501.12948) → V3.1 (hybrid think/non-think,
agent-focused post-training) → V3.2-Exp (DSA sparse attention) → V4 (arXiv:2606.19348)
→ V4-Flash-0731 (2026-07-31, post-training-only re-release).

## V4 documented pipeline (tech report §5)

- **Two-stage paradigm**:
  - (A) Domain specialists — per-domain **SFT on high-quality data, then GRPO RL**
    (domains: mathematics, coding, agent, instruction-following). Three
    **reasoning-effort specialists** (Non-think / Think High / Think Max) trained under
    divergent RL configs (different length penalties and context windows), unified via
    `<think></think>` response formats + a max-effort system-prompt injection.
  - (B) Consolidation via **On-Policy Distillation (OPD)** — multi-teacher (10+),
    reverse-KL, **full-vocabulary logit distillation** (not token-level), student samples
    its own trajectories. Replaced V3.2's mixed-RL stage; motivated as avoiding
    weight-merging quality loss and multi-stage RL forgetting.
- **Generative Reward Model (GRM)**: no scalar reward models for hard-to-verify tasks;
  the **actor doubles as the judge, and RL is applied to the GRM itself**; rubric-guided
  RL data; "minimal set of diverse human annotations".
- **Tool schema**: `|DSML|` token + XML-based tool calls (fewer escaping failures than
  JSON). **Interleaved thinking**: reasoning traces retained across tool rounds AND user
  turns in tool-calling scenarios (1M context makes it affordable); discarded across user
  turns in general chat.
- **Quick Instruction**: special tokens (`<|action|>`, `<|query|>`, `<|authority|>`,
  `<|domain|>`, `<|title|>`, ...) replace auxiliary small models (web-search trigger,
  query gen, intent, domain classification) by reusing the existing KV cache — cuts TTFT.
- **FP4 QAT during post-training**: MXFP4 on (a) MoE expert weights, (b) CSA indexer QK
  path. FP4→FP8 dequant is lossless (FP8 E4M3 exponent range absorbs FP4 sub-block
  scales), so QAT reuses the FP8 training stack unchanged; **RL rollout/inference runs on
  native FP4** so sampling matches deployment. Index scores FP32→BF16 (2× top-k speedup,
  99.7% recall).
- **Infra**: token-granular write-ahead-log rollout service (preemptible, fault-tolerant;
  regenerating interrupted rollouts introduces **length bias**); RL/OPD on million-token
  sequences; **DSec** sandbox platform (hundreds of thousands of concurrent sandboxes:
  function-call pool, containers/EROFS, Firecracker microVMs, QEMU fullVMs; globally
  ordered trajectory logs with deterministic replay and preemption-safe resumption).

## V4 pre-training facts (context)

- 32T (Flash) / 33T (Pro) tokens; context curriculum 4K→16K→64K→**1M native**; dense
  attention for first ~1T tokens then CSA sparsity (indexer warm-up stage); agentic data
  in mid-training; sample-level attention masking; Muon optimizer (AdamW for
  embeddings/head/norms).
- MoE: 1 shared + 256 (Flash) / 384 (Pro) routed experts, 6 activated; hash routing in
  first 3 layers; sqrt(softplus) routing affinity; aux-loss-free balancing + sequence-wise
  balance loss; MTP depth 1; SwiGLU clamping + "Anticipatory Routing" for stability.
- Flash: 284B total / 13B active, 43 layers, d=4096, CSA top-k 512, HCA compression 128.

## V4-Flash-0731 delta (official changelog + model card)

- Changelog verbatim: "keeps the same model architecture and size as DeepSeek-V4-Flash-
  Preview, and was only re-post-trained." 304B total (≈284B core + DSpark module).
- **Agentic-only jumps** (all beat V4-Pro-Preview): Terminal Bench 2.1 61.8→82.7,
  Cybergym 38.7→76.7, DeepSWE 7.3→54.4, NL2Repo 39.4→54.2, Toolathlon-Verified 49.7→70.3,
  Agents' Last Exam 15.8→25.2, AutomationBench 10.8→25.1, DSBench-FullStack 37.0→68.7.
- New test-time surface: `reasoning_effort` low/high/**max**; native Responses-API +
  Codex adaptation; recommended temp 1.0 / top_p 0.95 for agentic, top_p 1.0 otherwise;
  **384K max output** at high/max effort.
- Most plausible delta composition: large agentic GRPO pass with GRM rewards + fresh
  agentic SFT + OPD re-consolidation with better agent teachers + FP4 QAT re-run, wrapped
  in the test-time stack. Continued pretraining explicitly excluded by changelog.

## DSpark (arXiv:2607.05147)

Speculative-decoding module attached to the same checkpoint ("not a new model").
Semi-autoregressive drafter (parallel backbone + lightweight sequential module) +
confidence-scheduled verification (adaptive per-request verification length). 60–85%
per-user speedup vs the MTP-1 production baseline. Inference-side only: enables more
thinking within a latency budget; does not change capability itself.

## V3.2-Exp facts (DeepSeek_V3_2.pdf)

- DSA introduced via continued training from V3.1-Terminus (128K base): dense indexer
  warm-up (2.1B tokens, KL to attention distribution), then sparse training (943.7B
  tokens, top-k 2048, lr 7.3e-6).
- Post-training: **specialist distillation** (specialists per domain: math, competitive
  programming, general logical reasoning, agentic coding, agentic search, writing, QA —
  each large-scale RL; specialists generate data for the final checkpoint; gap closed by
  subsequent RL), then **mixed RL with GRPO** merging reasoning + agent + alignment in one
  stage; rule-based outcome reward + length penalty + language consistency reward for
  reasoning/agent; GRM with per-prompt rubrics for general tasks.
- V3.1 (2025-08): single model supporting both thinking and non-thinking modes; agent
  post-training (SWE-bench Verified 66.0, Terminal-bench 31.3).
- R1 (2025-01): RL on base model w/ GRPO (DeepSeekMath, arXiv:2402.03300) → cold-start
  SFT on rejection-sampled R1 outputs → GRPO with rule-based verifiers → RL for
  helpfulness/harmlessness.

## Sources

- arxiv.org/abs/2606.19348 (V4 tech report; post-training §5)
- arxiv.org/abs/2607.05147 (DSpark)
- raw.githubusercontent.com/deepseek-ai/DeepSeek-V3.2-Exp/main/DeepSeek_V3_2.pdf
- api-docs.deepseek.com/updates (2026-07-31 entry; 2026-04-24 V4 launch; 2025-12-01 V3.2;
  2025-09-29 V3.2-Exp; 2025-09-22 Terminus; 2025-08-21 V3.1)
- huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731 (and -Flash, -Flash-DSpark)
- arxiv.org/abs/2501.12948 (R1), arxiv.org/abs/2412.19437 (V3), arxiv.org/abs/2402.03300 (GRPO)
