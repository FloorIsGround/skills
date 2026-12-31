# Hosted endpoint pricing and workload routing

Use this reference when selecting serving endpoints for an exact model or evaluating a cache-aware routing policy. It is a discovery and comparison workflow, not a stored price catalog or a claim that a live inference adapter has been verified.

## 1. Capture intent before probing

Record the exact requested snapshot, preferred providers by workload, permitted fallback behavior, required tools/schema features, privacy requirements, and approved spending scope. Preserve a preference even if another endpoint looks cheaper; present the measured tradeoff rather than silently overriding it.

Keep project-specific model IDs, country rosters, prices, and budgets in the project's design/configuration record, not as permanent defaults in this skill.

## 2. Retrieve public metadata without credentials

Resolve the catalog ID from `https://openrouter.ai/api/v1/models` or the exact model page. Then query:

`https://openrouter.ai/api/v1/models/{author}/{slug}/endpoints`

Use `uv run --no-project python` with stdlib `urllib.request` and `json` for a lightweight probe. Read `data.endpoints`, filter by the selected `provider_name`, and retain:

- Model ID and retrieval time.
- Provider name and endpoint `tag`, keeping them distinct from user-facing display names and tested request selectors.
- Prompt, completion, cache-read, and any cache-write prices, price overrides, tier, and discount metadata.
- Context/output limits, `supported_parameters`, detailed `supports_tool_choice`, and caching declarations.

Save the full anonymous response under task-local scratch space; print only the reduced selected endpoints. Preserve missing fields as missing. Do not assume all tool-choice modes are supported because `tools` appears in a list. An endpoint tag in metadata must still be checked against the routing API's accepted selector semantics.

Public catalog retrieval demonstrates availability in metadata only. It does not consume or establish inference allowance, successful authentication, account privacy compatibility, real cache hits, or generation success.

## 3. Compare like-for-like requests

Let `U` be uncached input tokens, `C` cache-read input tokens, `W` separately billed cache-write tokens, and `O` billable completion tokens. For rates expressed per token:

`estimated_cost = U * p_input + C * p_cache_read + W * p_cache_write + O * p_output + separately_billed_charges`

Apply cache-write terms only according to the provider's actual accounting; writes may overlap prompt counts or be billed as a surcharge. Preserve raw usage before normalization. Reasoning tokens may already be included in completion tokens, so do not add them again without confirming the billing semantics.

Use `Decimal` on string rates. If presenting USD per million tokens, multiply each retrieved per-token rate by `Decimal(1000000)` in code. Include the retrieval time and source with any reported prices; do not bake changing prices into this reference.

Compare both cold and plausible warm requests. A provider with cheaper cache reads can still cost more overall because of output prices, cold prefixes, or extra retries. Solve the break-even condition in code from the complete price vectors, rather than announcing a universal cache-hit threshold.

Do not combine a model page's minimum input price with another endpoint's output/cache rates. Verify whether a listed price already reflects a discount before applying it. Separate account purchase/top-up fees from endpoint token charges, and verify current terms rather than adding a memorized surcharge.

Report disclosed quantization as one comparison field, not proof of a universal accuracy ordering. Test the actual model, quantization, task, and tool protocol before asserting quality differences.

## 4. Design explicit route profiles

Consult current primary documentation:

- Provider controls: `https://openrouter.ai/docs/guides/routing/provider-selection`
- Caching and affinity: `https://openrouter.ai/docs/guides/best-practices/prompt-caching`

Decide independently:

1. Which providers/endpoints are allowed.
2. Their explicit order or sort policy.
3. Whether provider fallback is permitted.
4. Which capabilities are mandatory for this task.
5. Which logical conversation receives a stable affinity/session identifier.

Check interaction between explicit ordering and automatic affinity; do not assume both are independently active. An allowed-provider list is not a successful pinning test. Confirm the actual serving provider when live execution is authorized.

Keep a selected route stable within a repeated tool loop unless a recorded fallback policy says otherwise. Classify workload shape, not role names: an envoy or extraction worker may have substantial repeated context, while a national briefing can be a cold request. Put a stable authorized prefix before changing observations; never add irrelevant tokens or merge actors' private contexts to manufacture cache hits.

Good: record a primary warm-context route and a separate cold-summary route, verify both against current capabilities, then measure their complete costs.

Bad: choose whichever endpoint advertises the cheapest cache reads, forward unsupported request options, or let fallback use any available provider without an explicit policy.

## 5. Gate paid tests and isolate credential scope

Record whether an allowance covers a single run, a day, or all initial experiments. When scope is ambiguous, use the conservative shared cap and state the interpretation. Do not silently renew it across child agents, process restarts, or retries.

Before dispatch, reserve a conservative cold-cache estimate plus a bounded completion allowance when the adapter can enforce one. Persist settled spend and outstanding reservations. Include concurrent requests, retry attempts, and supporting summary/research/extraction calls. Keep unresolved or missing charge outcomes visible rather than treating them as free.

An application-side cap is not necessarily a strict provider-side monetary limit: rates can change, requests may remain in flight, and some adapters cannot impose an output-token bound. State the guarantee accurately and stop new dispatch when the remaining safe allowance is insufficient.

If the user explicitly authorizes an existing application's API key, resolve it only in the backend process that needs it. Do not display/copy it into docs, source, frontend bundles, or logs; do not change the original application's provider or key settings. Keep project attempt attribution separate from unrelated traffic on the shared key. An API-key exception does not grant access to unrelated OAuth credentials.

### Review output changes across the full envelope

Before raising a completion allowance:

1. Check the selected endpoint's supported output/context limits and the caller's intended role workload. Keep a per-job immutable limit; do not retroactively change an existing job when editing its assignment. Keep historical snapshots lacking the new field on their documented legacy interpretation.
2. Recompute the cold-input-plus-output reservation from the exact snapshotted limit and enforce the existing shared and per-request monetary ceilings. Increasing output capacity is not permission to renew an allowance or switch providers.
3. Inspect request bytes, accumulated protocol history, final prose, tool arguments/results, provider body size, HTTP read/write bounds and total job lifetime. A larger token cap can otherwise be defeated by an older character ceiling or timeout. Keep limits explicit and finite; fail transparently instead of silently trimming authoritative history.
4. Test `length` plus null content, blank normal stop, valid final prose, complete tool calls, malformed/partial JSON, and inconsistent finish metadata through the actual adapter result shape. Check native finish metadata too; truncation can be reported there. Never execute a partial batch or use a placeholder final statement to turn an incomplete activation into success.
5. Verify settled charges and unknown holds survive an unusable response. Record the incomplete outcome and safe finish enums, not private reasoning. Do not automatically retry a paid turn to manufacture a final answer.

Examples of user-requested 8k/16k allowances belong in project configuration, not universal defaults for every model. Keep fixture protocol inference separate from strict live-provider completion classification.

## 6. Verify the execution path separately

A bounded live smoke test should verify actual provider identity, required tool modes, schema handling, terminal completion, usage fields, and error/fallback reporting. It consumes allowance and must not be disguised as a read-only catalog lookup.

For telemetry, distinguish logical operation, physical attempt, parent operation, country/role or equivalent owner, interaction/session, provider/model, retry/fallback, latency, reported token subsets, estimated usage, and cost provenance. Aggregate children once; do not add parent rollups to the same physical-attempt total. Show unknown values explicitly. ChatGPT plan use needs its own allowance/status presentation, not an invented per-token cash bill.

For runtime implementation, use the model-loop hardening and concurrency workflows in `software-development-workflows`. For direct ChatGPT plan authorization, use `chatgpt-plan-oauth-diagnostics` and its current primary documentation checks.
