# Archived source: mlops/llm-binary-classification-throughput

---
name: llm-binary-classification-throughput
description: Optimize LLM-based binary classification workloads by reframing them as batched next-token logit scoring instead of short-text generation, especially when prompt processing and TTFT dominate.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [llm, classification, throughput, batching, prefill, logits, qwen, llama.cpp]
---

# LLM Binary Classification Throughput

Use this when a user is doing binary/multi-class classification with a generative LLM and reports low throughput, high TTFT, prompt-processing bottlenecks, or poor batching/concurrency.

## Core idea

For classification, do **not** default to "generate yes/no".

Instead, prefer:
1. One forward pass over the prompt
2. Read the next-token logits at the classification position
3. Compare only the candidate label token IDs
4. Choose the highest-scoring label

This reframes the workload from decode-heavy generation to prefill-only scoring.

## When this is the right approach

Apply this if most of the following are true:
- Output is a small fixed label set (binary or a few classes)
- User says time is mostly spent on prompt processing or TTFT
- User only needs a label, not a natural-language explanation
- Current setup generates 1-3 tokens like yes/no/true/false
- Grammar enforcement is desired only to constrain labels
- Batch throughput matters more than chat UX

## Why this helps

Short-label classification often wastes time in:
- sampler / generation machinery
- stop-sequence handling
- grammar/constrained-decoding overhead
- extra decode steps after a long prompt prefill

By switching to next-token scoring:
- grammar enforcement often becomes unnecessary
- TTFT as a separate concern mostly disappears
- batching becomes easier to reason about
- runtime comparison becomes about prompt evaluation and logits access

## Recommended label design

Always prefer labels that are **single tokenizer tokens**.

Suggested labels:
- `A` / `B`
- `0` / `1`
- `Y` / `N`

Avoid assuming `yes` / `no` are single tokens. Verify with the target tokenizer first.

## Prompt pattern

Use a short fixed template ending in a label slot, e.g.:

```text
Classify the following input.
Return exactly one label.
Labels:
A = negative
B = positive

Input:
{example}

Label:
```

Then score the next-token logits for `A` and `B` only.

## Optimization order

Do these before considering CUDA/kernel work:

1. Reframe to next-token logit scoring
2. Shorten the prompt
3. Use fixed prompt templates
4. Batch by similar sequence lengths
5. Trim context aggressively
6. Choose runtime based on logits access and buildability

## Runtime selection guidance

If the user's environment blocks the usual batching stack (for example CUDA version mismatch with vLLM wheels), prefer a source-buildable runtime that allows direct logits inspection.

Heuristic:
- Prioritize logits access over chat features.
- If grammar enforcement was only needed to force yes/no output, note that logit scoring removes most of that need.
- If a desktop chat app is saturating early, move toward a programmatic runtime/service.

## Important diagnosis rule

If the user says:
- most time is prompt processing
- TTFT dominates
- answer is only yes/no

then conclude:
- This is primarily a prefill optimization problem, not a decode optimization problem.
- Decode megakernels are likely the wrong first target.

## When NOT to recommend megakernel work first

Do not recommend starting with model-specific CUDA megakernels if:
- The task is batch classification rather than autoregressive generation
- Decode length is about 1 token
- Bottleneck is prompt ingest/prefill
- User is new to low-level GPU engineering

Advise system-level optimization first.

## Better low-level project, if they still want one

If the user insists on a low-level optimization project, suggest a more aligned target:
- batched prefill-only classification
- fixed prompt prefix
- last-token logits only
- two-class output only
- no sampler / no free-form decode

This is a better match than porting a decode megakernel for local classification workloads.

## Response pattern

When advising users in this situation:
1. Acknowledge the current tooling limitation
2. Reframe the problem as prefill-dominated classification
3. Recommend next-token logit scoring with single-token labels
4. Suggest batching, length bucketing, and prefix reuse before kernel work
5. Mention custom kernels only as a later, workload-aligned project

## Pitfalls

- Assuming `yes` and `no` are single tokens without checking
- Keeping long instruction prefixes that dominate prefill cost
- Using generation APIs when only logits are needed
- Optimizing decode for workloads that barely decode
- Treating desktop chat apps as ideal benchmarking targets for classification throughput
