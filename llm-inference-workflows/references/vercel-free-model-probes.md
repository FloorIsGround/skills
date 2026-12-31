# Vercel AI Gateway free-model experiments

## Discovery and admission

- Fetch `GET https://ai-gateway.vercel.sh/v1/models` without credentials first, then `/v1/models/{creator}/{model}/endpoints` for exact per-provider pricing. A catalog minimum of zero does not make every route free. Require the selected endpoint's token/request/other rates to be zero for a free-only experiment, pin it with `providerOptions.gateway.only`, and omit model fallback lists.
- For account-specific eligibility, call authenticated `/v1/models?include_availability=true` and inspect `model_eligibility`. Zero-priced models can still be `plan_restricted`. Treat a `403 RestrictedModelsError/no_providers_available` as an access gate, not a model capability failure. Do not attempt to bypass it with aliases or alternate regions.
- `403 customer_verification_required` can require a card on file even for free inference. Adding a card and buying credits are different steps: satisfying the former does not establish paid-tier model eligibility. Never add billing details or buy credits without authorization.
- Stop bulk work on admission failures. Preserve exact safe error types, request IDs, and rate-limit headers rather than repeatedly trying inference settings behind the same account gate.

## Reasoning controls

- Chat Completions accepts `reasoning_effort` as an alias of `reasoning.effort`; nested configuration wins. `reasoning.enabled=false` requests disabling, while `reasoning.exclude=true` only hides text. Catalog `reasoning_options` expresses advertised supported levels, not an experimentally verified mapping.
- Probe both trivial and objectively graded nontrivial prompts. A READY response with zero reasoning tokens does not establish disabled reasoning: the same accepted `none` setting can emit nonempty reasoning and positive reasoning-token counts on allocation, scheduling, graph and accounting tasks. An HTTP 200 only establishes acceptance.
- Save returned reasoning separately from final answers in experiment artifacts, compare reported reasoning tokens with visible character counts, and do not call reasoning disabled when either indicates reasoning was emitted. Do not claim zero hidden internal compute from missing visible reasoning.
- Use matched prompts and explicit output caps across none/low/off controls. Grade exact executable answers independently, and report small authored diagnostics as sanity checks rather than broad model quality.

## Rate limits and concurrency

- Official docs: `https://vercel.com/docs/ai-gateway/rate-limits` intentionally do not promise fixed per-model quotas. The runtime can return `X-Ratelimit-Limit-Requests`, `X-Ratelimit-Limit-Tokens`, remaining/reset fields and `Retry-After` in 429s. Keep the exact model/account/region scope in the conclusion. Do not infer a new account's limits from a prior test.
- Honor Retry-After before another request. A nominal 5-per-61-second local sliding-window gate can still hit a server limit near boundaries or with shared usage. Prefer headroom and smoothly spaced requests once the limit is known; retain actual 429s rather than silently replacing them with repaired success records.
- Distinguish request-level inference latency, local admission wait, complete actor/job time and sustained throughput. A quota-limited agent loop can be slow while each individual response is fast. C concurrent clients do not imply C simultaneously admitted inference requests.
- Establish one serial anchor, then a small clean-window burst within the observed budget. Register burst attempts in the same shared limiter used by follow-up tool requests. Keep automatic HTTP retries disabled for measurement, and submit bounded batches so a failed gate does not leave a long queued executor tail.
- Bound total physical attempts across quality tests, smoke tests, retries and simulation jobs. Resume only missing/rate-rejected diagnostic items; never replay committed simulation tools to refill a measurement cell.

## Existing-simulation isolation

- Prefer disposable authored worlds and a separately injected provider/accounting boundary over editing the production adapter, live assignments, shared budget or campaign ledger.
- Reuse the actual runner, role authority, schema validation, savepoints and domain tools; label any experiment-only provider injection and raised worker cap explicitly. A benchmark-process cap increase does not deploy concurrency support, and national batch coordination can remain sequential.
- Read back authoritative project/request/treasury/obligation state and physical attempts. Check pending versus approved status, integer cents, exact project linkage, unchanged spending and GDP, receipt order, no duplicates, provider identity, complete finish reasons and actual cost provenance.
- Keep credentials outside the repo in a mode-0600 temporary file and delete after all related jobs stop. Save catalog, protocol, request-level raw responses, scored items, stage summaries and an independently recomputed report without credentials.
