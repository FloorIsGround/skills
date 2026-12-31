# Self-hosted Firecrawl MCP integration

Verified against self-hosted Firecrawl in July 2026. Treat package versions and upstream service layout as dated evidence: re-check npm metadata and the current Compose file before deploying.

## Discovery preflight

1. Confirm the current package and binary instead of trusting an old plan:
   - `npm view firecrawl-mcp name version bin engines --json`
   - The historical name `firecrawl-mcp-server` was absent from npm during this deployment.
2. Compare the package `engines.node` constraint with `node --version`.
3. Probe the stdio server directly before registering it with Hermes. If the host Node is too old, use an ephemeral compatible runtime rather than replacing the system Node:
   - `FIRECRAWL_API_URL=http://127.0.0.1:3002 npx -y -p node@22 -p firecrawl-mcp firecrawl-mcp`
   - A healthy stdio MCP stays running quietly; stop the probe after confirming it does not exit.

## Hermes registration

For an unauthenticated self-hosted API:

```bash
printf 'y\n' | hermes mcp add firecrawl \
  --command npx \
  --connect-timeout 180 \
  --env FIRECRAWL_API_URL=http://127.0.0.1:3002 \
  --args -y -p node@22 -p firecrawl-mcp firecrawl-mcp
```

`--args` must be last. The piped `y` accepts the tool-selection prompt non-interactively; omit it in an interactive terminal if selective enablement is desired.

Verify discovery:

```bash
hermes mcp list
hermes mcp test firecrawl
```

A successful July 2026 deployment discovered 26 tools. Do not turn that count into a permanent assertion; verify that the expected operation (for example `firecrawl_scrape`) exists.

## Harmless real call

Discovery alone is insufficient. Exercise one read-only scrape with `mcporter` or a fresh Hermes session. When both `mcporter` and the server require newer Node versions, use ephemeral runtimes for both:

```bash
npx -y -p node@24 -p mcporter mcporter call \
  --stdio 'npx -y -p node@22 -p firecrawl-mcp firecrawl-mcp' \
  --env FIRECRAWL_API_URL=http://127.0.0.1:3002 \
  --name firecrawl firecrawl_scrape \
  --args '{"url":"https://example.com","formats":["markdown"]}' \
  --timeout 120000 --output json
```

Success means returned page content and metadata, not merely a connected process.

## Built-in Hermes extraction path

The MCP server is separate from Hermes' built-in `web_extract` backend. To retain SearXNG for search while using Firecrawl for extraction:

```yaml
web:
  backend: searxng
  extract_backend: firecrawl
```

Set `FIRECRAWL_API_URL=http://127.0.0.1:3002` in the active profile's `.env`, preserving existing secrets and mode `600`. Start a new session after MCP/tool configuration changes so prompt caching and tool discovery remain stable.

## Pitfalls

- An MCP package may install successfully under an unsupported Node version and then close immediately. Check `engines` before debugging transport framing.
- Package names and binary names drift independently; inspect both `name` and `bin`.
- `hermes mcp test` proves transport and discovery, not that the remote Firecrawl API actually accepts a scrape.
- A self-hosted Firecrawl URL does not need `FIRECRAWL_API_KEY` when DB authentication is disabled; do not invent a dummy key.
- Use `127.0.0.1` for a local-only dependency unless the MCP process runs in another network namespace.