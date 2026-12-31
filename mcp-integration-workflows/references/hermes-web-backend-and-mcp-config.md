# Hermes Agent: Web Backend & MCP Config Reference

Generated from a read-only audit of the Hermes Agent source tree at
`<path-to-hermes-agent>` (commit via `.git/HEAD`)
and the official docs at `https://hermes-agent.nousresearch.com/docs/`.

## 1. Firecrawl Web Extraction Backend

### Config Keys (`~/.hermes/config.yaml` under `web:`)

| Key | Purpose |
|---|---|
| `web.backend: "firecrawl"` | Shared backend for both search & extract |
| `web.extract_backend: "firecrawl"` | Per-capability override for extract (higher priority than `backend`) |
| `web.search_backend: "firecrawl"` | Per-capability override for search |
| `web.use_gateway: false` | Prefer managed gateway when both direct + gateway credentials exist |

### Env Vars (`~/.hermes/.env`)

| Variable | Purpose |
|---|---|
| `FIRECRAWL_API_KEY=sk-...` | Direct cloud auth (firecrawl.dev) |
| `FIRECRAWL_API_URL=http://localhost:3002` | Self-hosted Firecrawl (key optional when USE_DB_AUTHENTICATION=false on the server) |
| `FIRECRAWL_GATEWAY_URL=...` | Nous Tool Gateway (subscribers only) |
| `TOOL_GATEWAY_DOMAIN=...` | Alternate gateway env (for managed gateway path) |
| `TOOL_GATEWAY_SCHEME=...` | Alternate gateway env |
| `TOOL_GATEWAY_USER_TOKEN=...` | Alternate gateway env |

### Source File:Line References

| File | Line(s) | What |
|---|---|---|
| `tools/web_tools.py` | 223–270 | `_get_backend()` — auto-detect cascade (line 245: `FIRECRAWL_API_KEY` or `FIRECRAWL_API_URL` probe) |
| `tools/web_tools.py` | 287–295 | `_get_extract_backend()` — reads `web.extract_backend` |
| `tools/web_tools.py` | 298–308 | `_get_capability_backend()` — shared per-capability resolution |
| `tools/web_tools.py` | 332–333 | `_is_backend_available("firecrawl")` — delegates to `check_firecrawl_api_key()` |
| `tools/web_tools.py` | 369–401 | API key requirements list: `FIRECRAWL_API_KEY`, `FIRECRAWL_API_URL`, `FIRECRAWL_GATEWAY_URL` |
| `tools/web_tools.py` | 420–447 | `DEFAULT_EXTRACT_CHAR_LIMIT` (15000), `_get_extract_char_limit()`, `MAX_STORED_TEXT_CHARS` (2M) |
| `tools/web_tools.py` | 500+ | `_store_full_text()` — caches full extracted text to `~/.hermes/cache/web/` |
| `plugins/web/firecrawl/provider.py` | 123–139 | `_get_direct_firecrawl_config()` — reads `FIRECRAWL_API_KEY` + `FIRECRAWL_API_URL` |
| `plugins/web/firecrawl/provider.py` | 170–176 | `check_firecrawl_api_key()` — `_has_direct_firecrawl_config() or _is_tool_gateway_ready()` |
| `plugins/web/firecrawl/provider.py` | 212–265 | `_get_firecrawl_client()` — SDK construction; prefers direct unless `web.use_gateway` forces gateway |
| `plugins/web/firecrawl/provider.py` | 370–617 | `FirecrawlWebSearchProvider` — `search()` (sync) and `extract()` (async per-URL, 60s timeout) |
| `plugins/web/firecrawl/plugin.yaml` | 1–7 | Plugin manifest: `kind: backend`, `provides_web_providers: [firecrawl]` |

### Backend Priority (Auto-Detect)

When no explicit backend is set, Hermes picks the first available one in this order (from `tools/web_tools.py:241–250`):

1. `tavily` — if `TAVILY_API_KEY` is set
2. `exa` — if `EXA_API_KEY` is set
3. `parallel` — if `PARALLEL_API_KEY` is set
4. `firecrawl` — if `FIRECRAWL_API_KEY` or `FIRECRAWL_API_URL` is set
5. `firecrawl` — if Tool Gateway is ready (Nous subscriber)
6. `searxng` — if `SEARXNG_URL` is set
7. `brave-free` — if `BRAVE_SEARCH_API_KEY` is set
8. `ddgs` — if `ddgs` Python package is importable

### Verification

```bash
# Activate Hermes venv and run the module directly
source ~/.hermes/hermes-agent/.venv/bin/activate
python -m tools.web_tools
```
Expected: `✅ Web backend: firecrawl` (or whatever is active).

Or via `hermes tools` wizard which shows the detected backend.

## 2. MCP Server Registration

### Config Location

MCP servers are configured under the `mcp_servers:` key in `~/.hermes/config.yaml`.

### Config Syntax

**HTTP/Streamable HTTP server:**
```yaml
mcp_servers:
  my-server:
    url: "https://my-mcp-server.example.com/mcp"
    headers:
      Authorization: "Bearer ${MY_API_TOKEN}"
    timeout: 180
    connect_timeout: 60
    keepalive_interval: 10
    skip_preflight: false        # bypass content-type probe
    auth: oauth                  # OAuth 2.1 PKCE flow
```

**SSE transport (non-StreamableHTTP):**
```yaml
mcp_servers:
  my-sse-server:
    url: "http://localhost:8000/sse"
    transport: sse
    timeout: 180
```

**Stdio transport:**
```yaml
mcp_servers:
  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]
    env:
      KEY: "value"
    timeout: 120
    connect_timeout: 60
    keepalive_interval: 10
    supports_parallel_tool_calls: true
    # Recycling (stdio reconnect):
    idle_timeout_seconds: 3600
    max_lifetime_seconds: 86400
```

**Tool include/exclude filtering:**
```yaml
mcp_servers:
  my-server:
    url: "..."
    tools:
      include: ["tool1", "tool2"]   # whitelist only these
      # exclude: ["tool3"]          # or blacklist
```

**Sampling (server-initiated LLM requests):**
```yaml
mcp_servers:
  my-server:
    url: "..."
    sampling:
      enabled: true
      model: "gemini-3-flash"
      max_tokens_cap: 4096
      timeout: 30
      max_rpm: 10
      allowed_models: []
      max_tool_rounds: 5
      log_level: "info"
```

**Security/recycling options:**
```yaml
mcp_servers:
  my-server:
    url: "..."
    connect_timeout: 10           # max to establish initial connection
    keepalive_interval: 5         # liveness ping (min 5s)
    enabled: false                # disable without removing config
    supports_parallel_tool_calls: true  # tools may run concurrently
```

### CLI Commands

| Command | Purpose |
|---|---|
| `hermes mcp` | Open the catalog picker (default) |
| `hermes mcp catalog` | List Nous-approved MCPs |
| `hermes mcp install <name>` | Install a catalog MCP |
| `hermes mcp serve` | Run Hermes itself as an MCP server |
| `hermes mcp add <name> --url <endpoint>` | Add a custom HTTP MCP server |
| `hermes mcp add <name> --command <cmd> --args <args>` | Add a stdio MCP server |
| `hermes mcp add <name> --preset <preset>` | Add from a known preset |
| `hermes mcp add <name> --command <cmd> --env KEY=VAL` | Add stdio with env vars |
| `hermes mcp add <name> --url <endpoint> --auth oauth` | Add an OAuth-protected HTTP server |
| `hermes mcp remove <name>` | Remove a server |
| `hermes mcp list` | List configured servers and their status |
| `hermes mcp test <name>` | Test connection, show transport/auth, list tools |
| `hermes mcp configure <name>` | Toggle which tools are enabled |
| `hermes mcp login <name>` | Force re-authentication (OAuth) |
| `hermes mcp reauth <name>` | Re-authenticate (same as login for one server) |
| `hermes mcp reauth --all` | Re-authenticate all OAuth servers |
| `/reload-mcp` | In-session slash command to reload MCP servers |

### Source File:Line References

| File | Line(s) | What |
|---|---|---|
| `tools/mcp_tool.py` | 1–90 | Full example config in module docstring |
| `tools/mcp_tool.py` | 3909–3944 | `_load_mcp_config()` — reads `mcp_servers` from config, `${ENV_VAR}` interpolation |
| `tools/mcp_tool.py` | 5051–5075 | `_discover_and_register_server()` — connect single server + register tools |
| `tools/mcp_tool.py` | 5082–5199 | `register_mcp_servers()` — connect multiple servers in parallel |
| `tools/mcp_tool.py` | 5202–5249 | `discover_mcp_tools()` — entry point called at startup |
| `tools/mcp_tool.py` | 4941–5048 | `_register_server_tools()` — tool filtering (include/exclude), registry registration |
| `hermes_cli/mcp_config.py` | 412–460 | `cmd_mcp_add()` — add server via CLI (--url, --command, --preset, etc.) |
| `hermes_cli/mcp_config.py` | 718–777 | `cmd_mcp_test()` — test connection + list tools |
| `hermes_cli/mcp_config.py` | 1042–1101 | `mcp_command()` — dispatcher with full subcommand map |
| `hermes_cli/mcp_catalog.py` | 530–579 | Catalog install: preset resolution, tool probing, tool selection |
| `hermes_cli/mcp_startup.py` | 27–70 | `start_background_mcp_discovery()` — background discovery at CLI startup |

### Verification

```bash
# 1. Add a test server
hermes mcp add my-server --url "http://localhost:3002"

# 2. Test the connection
hermes mcp test my-server
# Expected: Connected (xxms), Tools discovered: N

# 3. List all configured servers
hermes mcp list

# 4. In-session, verify tools are registered
#   Start a session and check tool availability
```

### Key Design Details

- **Tool name pattern:** `mcp__{server}__{tool}` — prefixed with server name to avoid collisions
- **Toolset alias:** `mcp-{server}` — the toolset name registered in the registry
- **Parallel tool calls:** Per-server opt-in via `supports_parallel_tool_calls: true`
- **Reconnection:** Automatic with exponential backoff (up to 5 retries); parked servers retry every 300s
- **Keepalive:** Default 180s for HTTP/SSE; configurable per-server, minimum 5s. For servers with short session TTLs (e.g. Unreal Engine ~15s), set low (e.g. 10s)
- **Recycling (stdio):** `idle_timeout_seconds` and `max_lifetime_seconds` tear down and reconnect after inactivity or age
- **Security filter:** Only PATH, HOME, USER, LANG, XDG_* vars pass to stdio subprocesses by default; user-specified `env:` keys override
- **Credential stripping:** Tokens, keys, and `Bearer` patterns redacted from error messages returned to LLM
- **OAuth:** PKCE flow, managed via `mcp_oauth_manager.py`; token persistence on disk + in-process cache
- **No `firecrawl-mcp` in Hermes catalog:** Firecrawl's MCP server is not a Nous-curated catalog entry — it's added via `hermes mcp add` pointing at a self-hosted Firecrawl instance URL
