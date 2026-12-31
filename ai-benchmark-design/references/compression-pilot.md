# Compression model pilots

## 1. Freeze scope and source

Save the exact production summarization prompt and SHA-256 before comparing models. Record original conversation size, serialized/sampled prompt size, retained-tail size, and final context size separately: a large context reduction does not mean the summarizer read the whole transcript.

Keep benchmark modules import-safe. Put execution and artifact writes behind a main guard; importing an earlier runner merely to reuse its helpers must not overwrite its contract or results. Give each added candidate its own output directory, preserving earlier evidence.

Hold application configuration fixed. Exercise the actual compression integration separately from a direct model API trial.

## 2. Resolve model and endpoint stats

For OpenRouter, inspect both:

- `GET https://openrouter.ai/api/v1/models` for canonical model identity, capabilities, supported reasoning, and catalog context.
- `GET https://openrouter.ai/api/v1/models/{author}/{model}/endpoints` for actual endpoint context, output limits, pricing, caching, and scheduled price overrides.

Use the exact verified model ID with `:floor` when lowest-priced eligible routing is intended. Keep `provider: {sort: price, data_collection: deny}` on each request. Record the response's selected provider rather than assuming catalog order determines routing. Treat returned identity as provider-reported, not independent model authentication.

Snapshot promotional discounts and time-dependent rates. Do not generalize a cheapest endpoint's latency or quantization to every host of that model.

## 3. Run the bounded pilot

Freeze prompt bytes, reasoning settings, temperature, output allowance, trial count, privacy controls, retry policy, and deadline before running. For a quick initial comparison, run three trials per candidate on the same real prompt; describe this as a repeated single-transcript pilot, not a representative benchmark.

Use the application's actual runtime for integration checks. Capture raw responses, response IDs, provider, finish reason, token usage, reported cost, wall time, and summary text after each request.

Fail fast on API-key spending limits or permanent auth/quota errors. Do not raise limits, switch credentials, or treat rejection latency and empty output as model-quality measurements. Preserve error responses separately; score only completed inferences, and keep missing cost metadata unknown rather than zero. Re-run in a new attempt directory after access is restored so failures remain auditable.

Verify that integration requests use the intended model and route. Capture prompts in an isolated test with network access disabled and verify that a failure cannot send the prompt to a fallback provider.

Read billing and termination fields from the actual response schema or raw HTTP metadata. Mark unavailable values as unknown.

Use a real wall-clock deadline when deadline adherence is measured. HTTP read timeout is an inactivity timeout: keepalive bytes may keep a nonstreaming request alive longer. Streaming changes delivery, not the model's context capacity.

## 4. Score retention and factual continuity separately

Freeze required identifiers and semantic checks against the input before examining outputs. Score:

- Exact identifier retention, including route suffixes and complete paths.
- Required heading compliance, using full heading lines rather than substring matching: `## Goal` also occurs inside `### Goal`.
- Current versus superseded state: host/model associations, corrected permissions, pending restarts, and latest task.
- Action status and authority: removed credentials are not necessarily rotated; proposed work is not completed work; assistant advice is not a user instruction.
- Scope boundaries: deferred repositories, historical references, and prohibited edits stay deferred.

If a scorer changes after viewing outputs, disclose the repair and rescore every candidate. Record formatting failures and runtime rejections separately.

For consistency, compare the retained fact sets and error types across runs, not only equal hit counts. Consistently omitting the same identifiers is stable behavior, not higher accuracy. Label qualitative source checks as spot checks unless every material claim was audited.

Report summary length alongside retention. More output provides more opportunities to retain identifiers and can inflate apparent quality. Follow up with matched-length tests or downstream continuation questions before claiming a model is intrinsically more faithful. A shared requested token target is only an output-budget control until measured lengths match; models may exceed it substantially. Never hard-truncate a handoff to manufacture matching lengths. Score actual integration responses separately from direct-HTTP trials: production defaults can change length, retention, and template adherence even for identical prompt bytes. Iterative summarizers may copy the old checkpoint's layout instead of the newly required headings, so check exact section lines on raw integration output too.

## 5. Account for actual and downstream cost

Report observed cache-adjusted charges separately from an uncached estimate using each response's token counts and its endpoint's rates. Repeated identical prompts can produce cache hits on one model but not another; real compactions can also share prefixes, so do not assume they are always uncached.

Include output-token length in the recommendation: the main agent repeatedly pays to read the summary. For an estimated N later turns, model the extra summary tokens multiplied by the applicable main-model input/cache rate and N, explicitly labeling cache assumptions. A cheap but verbose summary can cost more overall.

If reported input tokens vary for identical bytes on the same model, record the discrepancy without inventing a tokenizer explanation. Provider accounting or routing requires separate evidence.

## 6. Test overflow at the correct layer

1. Run the installed local prompt bounder on large synthetic non-sensitive text and measure input/output size plus retained positions and elision markers. Label this a preprocessing probe, not a model-quality trial.
2. Inspect the entire constructed request budget, including prior summaries, instructions, memory additions, and output allowance. Character caps are not tokenizer-aware fit guarantees.
3. If useful, send one deliberately oversized synthetic request directly to the provider with truncation disabled. Preserve the rejection code and reported token counts. An expected context-limit error is the result, not a failure to fix by shrinking the test.
4. Trace auxiliary-summary failure handling separately from main-agent overflow recovery. Check actual fallback routing, cooldown, abort-on-failure configuration, and static-fallback behavior before promising recovery or unchanged context.

Sampling and head/tail truncation are lossy preprocessing, not chunk-and-merge summarization. Elision markers and deterministic anchors aid retrieval but do not ensure every omitted fact survives. A larger-window summarizer does not automatically see more history if both models receive the same bounded prompt.

## 7. Finish with a decision-sized report

Lead with measured consistency versus correctness, then list per-model latency, observed and uncached cost, retained identifiers, formatting, and output length. Give a conditional recommendation tied to the user's latency-versus-continuity tradeoff. State sample limitations and whether production config changed. Do not repeat completed results when a delayed background completion notification arrives.
