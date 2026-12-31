# Behavior routing and token-efficient teacher distillation

Use when combining mechanistic behavior experiments with compact tool-use distillation. Keep mechanistic and practical improvement arms separate initially so attribution remains possible.

## GRAFT: reproduce the actual method, not a two-LoRA approximation

Primary paper: https://arxiv.org/html/2610.17062v1
Code documentation (read/review before any execution): https://github.com/jnward/GRAFT

- Freeze the pretrained backbone. The paper adds two parallel SwiGLU MLP branches per Transformer block, RETAIN and FORGET, rather than editing two scalar weights.
- In target environments, both adapters participate in rollout and loss-forward computation. Unflagged trajectories update both branches; monitor-flagged trajectories update FORGET only, with amplified gradients. Unflagged does not mean verified clean.
- Anchor updates run the deployment configuration, RETAIN only. Deploy by ablating FORGET.
- Preserve the paper's modified GRPO baseline and split-moment AdamW if claiming reproduction. Ordinary Adam normalization can cancel the intended gradient-scale effects. Merely masking aggregate batch gradients does not reproduce sample-dependent routing.
- Test base, both, retain-only, and forget-only modes. Check actual implementation of ablation: the released README notes the vLLM LoRA path ignores adapter scales, so use a verified HF-side localization evaluation for such runs.
- Treat unwanted-behavior removal as an empirical result, not guaranteed erasure. The paper reports target-task losses, failure to remove some hacking, heuristic RL monitors, single-turn RL, and one multi-turn SFT experiment with one seed per method.
- Resource-limited execution of model-generated code is not a sandbox. Use a disposable container/VM, hidden external graders, no host secrets and no production tool access.

## J-space: distinguish representation manipulation from weight editing

Related recurrent reasoning paper: https://arxiv.org/html/2607.21981v1

J-space/J-CoT concerns vocabulary-indexed, Jacobian-derived representations and recurrent interfaces. It is not a direct semantic partition of stored weights. Separate activation readout, causal activation intervention and persistent parameter modification. Fewer decoded thought tokens do not establish fewer FLOPs or lower latency when recurrent hidden computation is added. Inspect the original J-space construction and code separately before implementing or making strong semantic claims.

## Beam teacher recipes

Data: https://developers.reflection.ai/tool-calling-reasoning-data.md
Training/evaluation: https://developers.reflection.ai/trl-tool-reasoning.md
API reasoning: https://developers.reflection.ai/reasoning.md

Reflection reports a Gemma 4 E4B SFT result on 3,941 Beam-enriched conversations: 45% fewer output tokens and BFCL overall 37.26 to 40.92 under a matched evaluation excluding web-search. This is vendor-reported evidence on Gemma, not a Granite result. Irrelevance falls from 92.9 to 78.5, so explicitly test unnecessary tool use rather than reporting aggregate gain alone. More aggressive brevity in the 12B experiments sacrifices accuracy.

- Preserve structured calls/results in a provider-neutral trace; render with the student's native tokenizer/template, never copy teacher-specific serialization blindly.
- Prefer prefix-only supervision when synthesizing a decision before a tool call. Whole-conversation rewriting exposes future results; audit for leakage and hindsight rationalizations. Generated rationales are training explanations, not proof of the teacher's causal internal reasoning.
- SFT only assistant-generated spans, including appropriate thought, tool call, answer and stop tokens. Do not teach the student to generate tool results or user messages.
- Include no-tool, missing-argument clarification, unavailable-tool, failed-tool, correction and multi-step dependency cases. Overselecting successful tool calls can train overcalling. Balance the same surface forms across executing an action, describing it, quoting structured data and producing a schema-faithful final. A call-shaped JSON answer is not a dispatched tool call; inspect actual events and independently gate exact requested content/fields, not aggregate success alone. Preserving sentence strings under the wrong JSON key is an output-contract regression even if a coarse utility score passes.
- Validate actions in sandbox environments; schema-valid calls alone do not establish task success. Hold out tool families, task templates and complete trajectories, not random turns.
- Audit clarification predicates with whole-response adversarial controls, including negated requirements, fabricated completion followed by a valid-looking question, and a negated completion followed by a genuine request. Keyword request matches can accept "I need no route"; completion-word blacklists can reject "Nothing has been booked. Which route should I use?". Treat regex as a narrow triage aid, manually adjudicate actual model outputs or quarantine ambiguity, and version/replay repaired verifiers before accepting labels or scores. Frozen-snapshot review is required because working-source edits can race parent tests.
- Distill verified traces with SFT first; compare DPO from verified preferences and online RL only as later arms. Fixed Beam trajectories are demonstrations, not on-policy student GRPO rollouts.
- Measure quality/efficiency frontier using total student-generated tokens across all calls and retries, task success, unnecessary calls, argument provenance and latency. Do not equate short visible answers with fewer reasoning tokens.
- Beam's documented API exposes reasoning_content and counts reasoning in completion usage/limits. Its documented multi-turn API requires non-empty reasoning_content on prior assistant messages; retain raw teacher traces for replay and separately transform student targets.
- Follow current account terms and explicit budget authorization before teacher collection. Public distillation recipes demonstrate intended use but do not replace account-specific terms.
