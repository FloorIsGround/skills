# Tokenized Batch, Chat-Template & Packing Preflight

Reference for `dataset-ingestion-and-conversion`. Run `scripts/preflight_data.py` through your **production** tokenizer, chat template, packer, and collator before spending GPU time.

## 1. Chat-Template & Label-Mask Audit (`audit_chat`)
Construct a synthetic fixture containing system, user, tool-observation, assistant tool-call, final answer, and padding spans (safe to log):
- Independently derive `expected_ids`, boolean `target` mask, and boolean `stops` mask from the golden render. Extract the documented token-ID field explicitly (guarding against `BatchEncoding` vs. flat-ID template return shapes), assert the native generation-prefix IDs equal the beginning of the supervised render before deriving masks, and reject any truncation that clips an assistant target. Test within-turn reasoning retention and older-turn elision with explicit markers.
- **EOS / EOT supervision:** Every model-emitted stop token must have `labels != -100`. When `tokenizer.pad_token_id == tokenizer.eos_token_id`, assert padding positions are masked (`-100`, `attention_mask == 0`) while real end-of-turn stop tokens remain supervised (`labels == eos_id`, `attention_mask == 1`).
- **Role isolation:** System, user, non-target assistant prefixes, tool observations, and padding must have `labels == -100` (zero loss contribution).
- **Single-shift check:** Verify `labels[live] == input_ids[live]` (not pre-shifted twice) and verify the production model's scalar loss matches explicit FP32 `F.cross_entropy(logits[:, :-1], labels[:, 1:], ignore_index=-100)` using distinct adjacent tokens so off-by-one errors immediately fail.
- Always print decoded `input_ids` and decoded `input_ids[labels != -100]` side-by-side and inspect visually.

## 2. Packed-Document Isolation Audit (`audit_packing`)
When packing multiple documents into one sequence (`cu_seqlens` varlen FlashAttention or 4D block-diagonal masks):
- Build a two-segment sequence `[left, right]` masking segment 0 and the boundary token (`labels[:, :a+1] = -100`).
- Assert local `position_ids` for segment 1 exactly match standalone `right` (catches uniform relative-position offsets).
- Assert packed `logits[:, a:]` and `loss` match standalone `right` within tight tolerance.
- Replace `left` with >=2 distinct sequences of equal length and assert `logits[:, a:]` and `loss` remain invariant while `logits[:, :a]` genuinely changes.
- **Non-attention mixers:** For depthwise convs, Mamba/SSM, DeltaNet, or RWKV layers, this same perturbation test catches forgotten per-document state resets!
- Run a negative control (drop block boundaries) to confirm your test actually catches leakage.

## 3. Deterministic Dataloader & Resume Contract
Persist shard revision, sampler epoch/permutation, rank/worker assignment, exact sample cursor, RNG state, and any streaming shuffle/pack buffer. Verify that resuming from a saved cursor produces identical sample IDs, `position_ids`, masks, and batch hashes across multiple consecutive batches compared against an uninterrupted run (see `distributed-training/scripts/preflight_step.py` for spawned-process resume parity).

## Sources

- [Hugging Face Chat Templating](https://huggingface.co/docs/transformers/chat_templating)
- [Hugging Face Padding-Free Packing](https://huggingface.co/docs/transformers/padding_free)
- [PyTorch StatefulDataLoader](https://pytorch.org/data/main/stateful_dataloader_tutorial.html)
