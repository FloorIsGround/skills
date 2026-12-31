# Auditing and reproducing direct weight-space edits

## Evidence workflow

- Read the exact first prompt, tool contracts, executable edit code, final manifest and held-out evaluation separately. A headline about reading raw weights can describe tool-free tiny networks while its LLM experiment uses activations, data and extensive iterative evaluation.
- Treat a forward-pass budget as an API contract, not a count of individual examples or token-level model executions. Record batch limits, generation lengths, diagnostic versus confirmation use, wall time and retries.
- Inspect the supplied scaffolding before attributing discovery to the editor. Prompts can explicitly suggest repetition repair, prescribe causal localization and dose-response, and provide statistical validation instructions.
- Reconstruct a published edit from its pinned base revision and verify the evaluated tensor hashes. Distinguish float32 submission hashes from bfloat16 deployment hashes, touched positions from bitwise changed entries, and a sparse exact diff from a discovered low-rank formula.
- Separate mechanistic evidence from general capability claims. Include random-direction controls, layer isolation, dose-response, native-template correctness, held-out generation, regressions and a strong simpler baseline such as thinking disabled. Repairing truncation does not demonstrate new mathematical knowledge.
- Inspect the actual released harness files, not just the root README: a generic sandbox may implement a different experiment, while the target experiment's driver/server remains absent. Reading logs and rebuilding a diff are not reproducing discovery or independently validating scores.

## Testing an edit on a new backbone

- Inspect the pinned model code and exact checkpoint tensor shapes. Map the edited coordinate through projections, residuals, normalization and any attention or recurrent state before transferring the intervention.
- Freeze the desired behavior and retention tasks before selecting a checkpoint. Include matched negative, dose-response, unrelated-task, and random-direction controls.
- Validate a no-edit path against the original checkpoint. Replay saved activations to check the proposed mechanism, then independently require native generation on held-out task families.
- Compare pristine, edited, and removal or reversal arms. Bind the patch to the exact base revision and a tensor digest, and verify the exported checkpoint in a fresh process without hooks.
- Keep training-based adaptation and architecture changes separate from direct weight edits. Report saved-tensor results, checkpoint reload, and behavioral validation as distinct evidence.

## Reference case: Qwen3.5-0.8B, Experiment 8

Primary sources:
- Blog: https://rikiyat.github.io/blog/weight-space-programming/
- Setup: https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/README.md
- Exact initial prompt: https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/runs/p50c/turns/t001/prompt.txt
- Executed code/output: https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/runs/p50c/tool_calls.jsonl
- Final report: https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/runs/p50c/work_notes/final_report.md
- Diff and manifest: https://github.com/RikiyaT/lm_understand-logs/tree/main/exp8_math/runs/p50c/edit
- Rebuild: https://github.com/RikiyaT/lm_understand-logs/blob/main/exp8_math/code/apply_edit.py
- Published checkpoint: https://huggingface.co/RikiyaT/Qwen3.5-0.8B-weight-space-programming
- Separate thinking-on/off replication: https://huggingface.co/JonathanColetti/Qwen3.5-0.8B-Astra-WeightEdit

The documented editor is gpt-6-astra through Codex with max effort, built-in tools disabled, a persistent CPU Python kernel and a separate forward-pass service. The initial prompt provides architecture details and explicitly mentions repetition repair. Available practice sets: GSM8K train 7,469; MATH train 7,275; AIME 714. No autograd, backward passes, optimizer or iterative fitting to a loss; no internet or running the target model directly in the kernel. Final norm, embeddings/output head and whole-tensor scalar changes are disallowed.

The strongest run allows 50 successful forward requests, each up to 512 generation samples (both models: 256 per model) or 1,024 teacher-forced texts subject to token limits. It records 158 turns, 80 Python runs, 20.3 hours including 4.7 outage hours. Do not describe this as 50 examples or one-shot weight reading.

The published trace contrasts four matched productive/repetitive contexts. Residual-state mean differences yield separate normalized directions u at residual outputs 16 and 20, corresponding to zero-indexed layers 15 and 19. MLP writer scores combine the activation contrast with u @ W0; the top 64 are chosen per layer. Specifically, the executed `runs/p50c/tool_calls.jsonl` at GitHub commit `4d09ba6d6a7e891dd8063974dfe81b3d78e3494f`, JSONL line 62, ranks the signed product `(u @ W0) * mean(MLP_act_repetitive - MLP_act_productive)` descending. Do not substitute largest absolute output projection or quiet-unit magnitude. The original probe selects the subset; separate contexts measure rank/overlap transfer rather than silently reselecting it. The final formula is:

`W_new = W0 - 6 * outer(u, mask64 * (u @ W0))`

Only `model.language_model.layers.{15,19}.mlp.down_proj.weight` changes; each tensor is [1024,3584]. The formula touches 131,072 positions; after bf16 rounding 130,188 entries actually differ. Alpha=6 is stronger than unit projection removal, so describe it as counteracting the direction, not merely orthogonalizing. Normalized directions and masks are checkpoint-specific.

Rebuild base revision: `2fc06364715b967f1860aea9cf38778875588b17`. `apply_edit.py` imports sibling `st_numpy.py`, takes base safetensors, edit directory and output, and checks base and reconstructed bf16 tensor hashes. Do not execute fetched code blindly; inspect first.

The authors report MATH-500 7.9→48.1, GSM8K 13.8→67.1, IFEval 21.0→62.3 under fixed thinking-enabled sampling. A separate uploader reports MATH-500 7.4→50.2 with thinking on, versus unedited thinking-off 45.8 and edited thinking-off 43.6. These are source-reported results unless rerun locally. Use them to distinguish loop repair from unconstrained capability gain. The Gemma 3 270M follow-up did not establish a math improvement.

The exact math agent harness/forward server and intermediate activation dumps are not included according to the experiment README. The root `harness/sandbox.py` inspected in the release is a Go-writing sandbox, not a complete runnable replacement for the math experiment. The edit can be reapplied without the original discovery process.
