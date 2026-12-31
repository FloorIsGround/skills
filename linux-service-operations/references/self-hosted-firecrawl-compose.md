# Self-hosted Firecrawl Compose deployment notes

Condensed evidence from a successful July 2026 deployment. Re-check current upstream files before reuse; Firecrawl changes quickly.

## Preflight contract

- Confirm host capacity, Docker/Compose versions, target ports, root-disk image headroom, and bulk-data headroom.
- Probe SearXNG with `format=json`; an HTTP response alone is insufficient.
- Validate the configured OpenAI-compatible model with a real Chat Completions request and a separate `response_format.json_schema` request. A model can return HTTP 200 yet ignore structured-output constraints.
- Inspect current `docker-compose.yaml`, `SELF_HOST.md`, package metadata, service names, profiles, build-vs-image defaults, and health route. Do not trust a service count or endpoint copied into an older plan.

## July 2026 upstream shape

At commit `cf5045315ded40bf644bb7296c6d4c7cfedafe5a`:

- The default deployment had five required containers: API harness, Playwright, Redis, RabbitMQ, and NuQ PostgreSQL.
- API, queue workers, NuQ workers, and extract worker ran inside the API harness; there was no separate worker container.
- Experimental FoundationDB services existed in Compose and needed an explicit profile override to keep them out of the default deployment.
- Upstream Compose built several images from source by default. A local override selected published GHCR images to avoid an unnecessary Rust/Go/Node build.
- The readiness response was on `/`; `/health`, `/healthz`, and `/v1/health` returned 404.
- `/v1/extract` was deprecated in favor of `/v2/scrape` with a JSON format object.

## Persistence override

Bind only the stateful service paths to bulk storage rather than moving Docker's global data root:

- Redis `/data` with `--appendonly yes`
- RabbitMQ `/var/lib/rabbitmq`
- PostgreSQL `/var/lib/postgresql/data`

After startup, inspect effective mounts with `docker inspect` and measure state from inside containers when host ownership prevents traversal.

## PostgreSQL initialization pitfall

A custom `POSTGRES_DB=firecrawl` caused the NuQ image's `pg_cron` initialization to fail because `cron.database_name` was configured for `postgres`. The API then restart-looped on missing `nuq.queue_*` relations.

Safe recovery for a brand-new failed deployment:

1. Stop the Compose stack.
2. Change `POSTGRES_DB` to the database expected by the image (`postgres` in this version).
3. Preserve or rename the failed data directory rather than deleting unknown data.
4. Start again and verify both PostgreSQL readiness and an invariant such as `to_regclass('nuq.queue_scrape')`.

Do not generalize the literal database name without inspecting the current image/init scripts. The durable lesson is to align `POSTGRES_DB`, `pg_cron` configuration, and init SQL before declaring a custom database supported.

## OpenAI-compatible LLM compatibility

Firecrawl's Vercel AI SDK default OpenAI path used the Responses API. Some OpenAI-compatible providers exposed Chat Completions but not `/responses`, producing `Not Found` during schema generation. A tiny derived image changed the current compiled `generic-ai.js` block to use `.chat(modelName)` whenever `OPENAI_BASE_URL` is configured. The derived-image build intentionally asserts the exact upstream block and fails if it changes.

Structured-output probes found:

- `qwen3.5-9b` and `greg-1-mini` honored a simple strict JSON schema.
- `deepseek-v4-flash` and `deepseek-v4-pro` returned prose despite `response_format.json_schema`.
- `glm-4.7-flash` returned no usable structured content in that probe.

These are dated provider observations, not permanent model guarantees. Re-probe candidates and compare live pricing before selecting the cheapest capable model.

## json_schema is a hard constraint, not a preference

Firecrawl's `/v2/scrape` JSON-format extraction calls Vercel AI SDK `generateObject()` in `apps/api/src/lib/extract/fire-0/llmExtract-f0.ts`. `generateObject` + schema translates to `response_format: json_schema`. There is **no env/config flag** to downgrade to `json_object` — the only paths around it are patching the caller, picking a schema-capable model, or avoiding structured extraction.

Plain markdown scrapes (the typical Hermes `web_extract` path) never invoke the LLM — the configured model only fires for JSON-format scrapes, the deprecated `/v1/extract`, or agent/interact features. A deployment whose consumers only need markdown can configure a cheap schema-capable model and never actually call it.

## Running Firecrawl with no LLM at all

All three LLM env vars (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`) are `.optional()` in Firecrawl's zod config (`apps/api/src/config.ts`). The container boots and serves scrape/search normally with none of them set. The only LLM references outside the extraction path are `judgeChange.ts` (a monitoring service that uses Google Gemini, not your OpenAI config) and `llm-cost-f0.ts` (a cost calculator that reads `MODEL_NAME` for logging). Neither crashes on missing config.

**Hermes' `web_extract` never hits the LLM.** The `plugins/web/firecrawl/provider.py` extract path always requests `formats: ["markdown", "html"]` — never a JSON format. The entire LLM pipeline (`performLLMExtract`, `generateObject`, schema wrapping) sits unused for the core Hermes use case.

If the only consumer is Hermes `web_extract`, stripping the LLM config entirely is the correct move: no per-extraction cost, no model compatibility matrix to maintain, and one less secret in the `.env`. The MCP `firecrawl_extract` tool (which does use JSON format) will error if called — acceptable if unused.

A derived image like `firecrawl-local:chat-completions` that patches the API path is harmless when no LLM is configured — it only changes which endpoint `createOpenAI` targets, and `createOpenAI` with an undefined `apiKey` doesn't crash at startup (only on first model call, which never happens).

## Recommended LLM configuration

1. **Use no LLM when Hermes markdown/HTML extraction is the only consumer.** Remove unused model configuration and credentials; do not introduce inference costs for a path that never invokes a model.
2. **Use an approved OpenRouter or OpenAI-compatible account when a requested consumer genuinely needs LLM extraction.** Resolve current flash-tier candidates and verify the exact structured-output contract with a bounded probe. Do not choose routine `qwen3.5-9b` extraction merely because an older example used it.
3. **Treat legacy Chat-Completions-only compatibility patches as historical evidence.** Prefer a native schema-capable provider rather than maintaining a derived image patch unless a newly established requirement justifies it.
4. **Distinguish schema support from an API rewrite.** Choosing `json_object` does not satisfy a `generateObject`/`json_schema` caller. Prefer a verified schema-capable model; a change to `generateText` is a separately maintained fork whose behavior and upgrade assertions need verification.

## Search-backend blocking diagnosis

A single successful common query is not enough to validate self-hosted search. SearXNG engines suspend independently after CAPTCHA, HTTP 429, or access-denied responses, so an initial query can work and the next several can return zero results.

Use a small battery containing both common and niche/quoted queries, and inspect `unresponsive_engines` in every JSON response. Correlate with Firecrawl logs for `Using searxng search`, fallback-provider selection, anti-bot errors, and `Error in search function`. Firecrawl may still return HTTP 200 with `success: true` and an empty `data` array after SearXNG returns no results and the direct fallback is blocked; treat that as degraded search, not health.

Also compare the host/container public egress IP. Several SearXNG containers on different LAN hosts may still share one NAT egress and therefore one provider reputation/rate-limit bucket. Updating images can fix parser drift but does not by itself cure CAPTCHA or IP reputation blocking.

Probe candidate engines individually through the existing SearXNG instance before changing configuration. An engine disabled from the default aggregate may still work when selected explicitly through the `engines=` query parameter. If one is healthy, set Firecrawl's `SEARXNG_ENGINES` explicitly and rerun the same battery through both SearXNG and Firecrawl. Do not assume a second engine is a useful fallback until it passes the niche-query battery; some engines return results for one generic query and then immediately suspend.

Before updating a rolling SearXNG image, compare the running `/config` version and image digest with the registry, and verify that a canonical Compose file still exists. A container can survive after its Compose file is deleted; in that state, reconstruct and validate the Compose definition (mounts, secret handling, port, restart policy, and cache volume) before recreating it.

## No-LLM image upgrades and Compose merge semantics

For a self-hosted deployment that only needs search and markdown/HTML scraping, use the published API image directly and remove any Chat-Completions derived image. Pin the registry manifest digest when GHCR does not publish the Git release tag; for example, the Git tag `v2.11.184` existed while `ghcr.io/firecrawl/firecrawl:v2.11.184` returned `not found` and only `latest` was published.

When the upstream Compose declares `build:` and LLM environment keys, ordinary override values are insufficient:

- `build: null` can leave the inherited build active.
- `OPENAI_API_KEY: null` can leave an inherited environment entry present.

With modern Docker Compose, use `build: !reset null` and `KEY: !reset null`, then inspect `docker compose config --format json`. Verification must prove the API has no effective `build` block and that `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`, `MODEL_EMBEDDING_NAME`, and `OLLAMA_BASE_URL` are absent from both the effective Compose environment and `docker inspect` of the live container. Upstream interpolation may still emit warnings for missing variables before the override reset is applied; warnings alone do not mean the variables reached the container.

Do not use browser actions as the self-hosted Playwright smoke test. Actions require proprietary Fire Engine and correctly return `SCRAPE_ACTIONS_NOT_SUPPORTED` without it. A normal markdown/HTML scrape still routes through the Playwright microservice; use a unique marker URL and confirm it in both API and Playwright logs.

## Pinned upstream upgrades

- Compare the Git tags endpoint with published images; GitHub's `releases/latest` can lag automatically generated patch tags. A Git release tag need not exist as a GHCR tag. Resolve an immutable manifest digest, inspect the platform image configuration's `FIRECRAWL_BUILD_SHA`/`BUILD_SHA`, and confirm that revision is the intended Git tag before deployment.
- Treat API and Playwright publication clocks separately. A newer API and an older Playwright image can be compatible; verify the browser-service version, exact source-helper hash, compiled wiring and behavior rather than assigning the API's Git revision to an unstamped browser image.
- Compare the full old/new `apps/nuq-postgres/nuq.sql` directly. GitHub's compare API caps the changed-file list at 300 entries, so absence there does not prove an unchanged schema. Additive indexes do not inherently require replacing the existing PostgreSQL container; do not apply new maintenance cron jobs merely as an upgrade side effect.
- Stage the candidate API and browser with isolated Redis/RabbitMQ/PostgreSQL, a distinct Compose project and a loopback-only API port. Use the current dependency image IDs and private disposable data, never the production queues or bind mounts. Preserve production configuration privately, pin rollback image IDs, and assert original container/configuration identities before cutover.
- Run the SSRF regression tests offline by invoking Node directly: `docker run --rm --network none --entrypoint node <pinned-playwright-image> --import tsx --test --test-force-exit helpers/ssrf.spec.ts`. Invoking `pnpm test` as the runtime user may make Corepack download the package manager, even when the application dependencies are present, causing an avoidable offline failure.
- Verify the compiled DNS-pinning helper by calling `ssrfPrepareRequest` with an injected public resolver and exercising the returned `dnsLookup`. TypeScript compilation rewrites `pinnedLookup(addresses)` to forms such as `(0, exports.pinnedLookup)(addresses)`, so a literal source-text check can falsely report missing protection. Also prove the live API invokes that helper.
- Include the integrating MCP tool's real request shape. Newer search wrappers inject `domainTools` and `toolDetail`; an older server may reject them as unrecognized keys even if a plain search POST succeeds. Test direct API requests and the actual MCP tools separately, with unique scrape markers verified in browser-service logs.
- After staging passes and the restart is approved, replace only the API/browser images and use `docker compose up -d --no-deps --pull never api playwright-service`. Verify source/build identity, both scrape API versions, nonempty search, actual extraction/MCP clients, no-LLM configuration, private-target rejection and restart stability. Assert PostgreSQL/Redis/RabbitMQ container IDs/start times and the environment-file hash are unchanged. Preserve custom runtime/trust-store hardening, not just the application version.
- Check the browser microservice's result envelope when validating private-target rejection. It can return HTTP 200 with empty `content`, `pageStatusCode: 403` and a blocked-target `pageError`; outer status alone is not the navigation result. Assert the effective page status and absence of fetched content.
- Remove only the isolated test project's containers/networks/volumes after acceptance. Retain the old production images, private configuration backups and an executable rollback path; do not broadly prune Docker during an upgrade.

## Verification matrix

A deployment is not done until all layers pass:

1. `docker compose config --quiet` and effective service/image review.
2. All required containers running; health/restart counts inspected.
3. Readiness route returns the expected application payload.
4. Plain scrape returns page markdown.
5. Search returns results and logs prove SearXNG was selected.
6. JSON-format scrape returns a non-empty schema-conforming object.
7. Redis `PING`, RabbitMQ diagnostics, and a PostgreSQL schema invariant pass.
8. Bind mounts point at intended bulk paths and data grows there.
9. Full-stack restart cycle passes and restart policies are present.
10. Root and bulk filesystems retain headroom.
11. Integrating clients (Hermes built-in extraction and MCP) each perform a real read-only call.

A restart cycle plus `unless-stopped` proves configured restart behavior, not a physical reboot. Leave reboot verification explicit for a maintenance window rather than silently claiming it.