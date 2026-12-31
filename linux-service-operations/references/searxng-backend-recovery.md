# SearXNG backend recovery and safe rolling update

Use this reference when SearXNG still answers HTTP requests but aggregate searches return no results, or a consumer such as Firecrawl reports success with an empty result set.

## Failure signature

A process-level health check is insufficient. The validated failure pattern was:

- `/` and `/config` returned HTTP 200;
- `/search?format=json` returned `results: []` with `unresponsive_engines` showing CAPTCHA, HTTP 429, timeout, or access denied;
- Firecrawl tried SearXNG, received no useful results, fell back to direct DuckDuckGo, and that fallback was also blocked;
- Firecrawl could still return HTTP 200 with `success: true` and an empty data array.

Treat this as degraded search, not healthy operation.

## Diagnosis sequence

1. **Find the backend actually used by the consumer.** Inspect only endpoint-related environment variables and network attachments. Do not assume a nearby SearXNG container is the active one; duplicate instances may exist.
2. **Record live versions and deployment ownership.** Query `/config` for the running SearXNG version, inspect image/tag/digest and restart count, and identify Compose labels/config paths. Enumerate all containers, including search bundled into another project, rather than checking only a container named `searxng`. Check consumer variables including `SEARXNG_ENDPOINT`, `SEARXNG_URL`, and `SEARXNG_INSTANCE`. A running client with a configured endpoint and Compose dependency proves a configured dependency, not recent search activity; absent access logs do not prove the backend is unused.
3. **Check whether the declared Compose file still exists.** A container can keep running after its Compose file is deleted. Reconstruct the deployment before attempting an update.
4. **Compare public egress.** Containers on different LAN hosts may share one NAT address and therefore the same provider reputation and rate-limit bucket.
5. **Run a battery, not one query.** Include a common query, quoted niche query, topical query, release query, and site-qualified query. Record result count, returned engines, and `unresponsive_engines` for every response.
6. **Probe candidate engines individually.** Use the exact failing queries with `engines=<name>`. A backend that works once on a generic query but then suspends is not a useful fallback.
7. **Correlate consumer logs.** For Firecrawl, count `Using searxng search`, direct fallback selection, anti-bot errors, and `Error in search function` over the same test window.

## Safe update workflow

### 1. Back up and preflight

Before downtime:

- save `docker inspect <container>` to a timestamped file;
- copy the settings file without printing its secret-bearing content;
- record mounts, ports, network, restart policy, sidecars, architecture, Docker/Compose versions, and disk headroom;
- compare the running image with a dated current registry tag;
- render and validate the proposed Compose file with `docker compose config --quiet`;
- pull the new image before stopping the old container.

The SearXNG settings file contains `server.secret_key`; use mode `0600`. Never rebuild the file from redacted tool output. Make targeted edits that preserve all unknown lines.

### 2. Restore a canonical Compose project

If the Compose definition is missing, recreate all services that belong to the project, including MCP sidecars. Omitting a still-running sidecar leaves it as an orphan and makes a future `--remove-orphans` hazardous.

Prefer a dated SearXNG image tag over mutable `latest`. Preserve:

- settings bind mount;
- stable cache volume;
- published port and bind address;
- restart policy;
- project network and service DNS name;
- sidecar endpoint variables and ports.

### 3. Prove the new image with a canary

Before replacing production, start the new image as a temporary canary:

- attach it to the intended Docker network;
- bind it to a loopback-only alternate host port;
- mount the candidate settings read-only;
- wait on an actual HTTP readiness probe with a bounded loop;
- verify `/config` reports the intended version and engine overrides;
- run at least one formerly failing niche query.

Remove the canary after it passes. This catches invalid settings and image regressions without production downtime.

### 4. Keep rollback atomic

For an existing valid Compose deployment, prefer a narrowly guarded image-only edit and `docker compose -f <production-file> up -d --no-deps --pull never <search-service>` after pulling and validating the exact dated image digest. Validate candidate files with `--project-directory <production-dir>` so relocated candidate YAML does not change relative mount resolution. Preserve exact original Compose/settings bytes and the old local image, and roll back only the search service if readiness, version or previously working search behavior regresses. Snapshot protected container IDs, image IDs, start timestamps and restart counts before the change, then compare afterward. Verify that existing named and anonymous configuration volumes survived recreation.

Give canaries independent writable configuration and cache storage copied from the current instance; do not share production cache/database files. Reapply the production settings mount's read-only behavior, use `--restart no`, and remove canary-owned anonymous volumes with `docker rm -f -v`. A provider error already present in the baseline is a separately reported residual issue, not proof that the image update failed.

For a container not currently managed by the restored Compose file:

1. stop the old container;
2. rename it to a timestamped rollback name;
3. run `docker compose up -d <service>`;
4. on any readiness/version/search failure, remove the new container, rename the old one back, and start it;
5. keep the rollback container until the complete verification battery passes.

After success, remove the stopped rollback container but retain the old image and timestamped metadata/settings backups.

## Engine recovery pattern

Do not assume an image update cures provider blocking. Parser updates may help, but CAPTCHA and IP reputation often remain.

A validated recovery used this shape after live engine probes:

```yaml
use_default_settings: true

engines:
  - name: bing
    disabled: false
  - name: google cse
    timeout: 10.0
  - name: brave
    disabled: true
  - name: duckduckgo
    disabled: true
  - name: startpage
    disabled: true
```

These engine choices are **examples, not permanent defaults**. Re-probe from the current egress before reuse. The durable method is:

- enable at least one backend that passes all niche queries;
- increase timeout only for a backend that works but is slow;
- disable repeatedly blocked defaults to prevent latency and noisy suspensions;
- restart SearXNG and confirm the effective settings through `/config`.

## Final verification gate

Do not declare recovery complete until all of these pass:

1. Compose validates and lists every intended service without orphan warnings.
2. SearXNG and sidecars are running with restart count zero.
3. `/config` reports the pinned version and intended effective engine settings.
4. The five-query direct SearXNG battery returns useful results with no unexpected unresponsive engines.
5. The same battery through the integrating consumer returns non-empty results.
6. Consumer logs for the test window show SearXNG use, no direct blocked fallback, no anti-bot error, and no search-controller error.
7. The MCP/sidecar container can resolve and fetch SearXNG over the project network.
8. Settings permissions, backups, disk headroom, mounts, and restart policy are rechecked.

## Firecrawl boundary

Plain Firecrawl search and markdown scraping do not require LLM credentials. If those are the only required functions, keep a Firecrawl update separate from SearXNG recovery and deploy it without LLM configuration. Do not let an optional model-compatibility patch block urgent search-backend maintenance.