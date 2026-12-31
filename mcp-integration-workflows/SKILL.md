---
name: mcp-integration-workflows
description: Use when connecting MCP or designing app integrations.
version: 1.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [mcp, tools, integrations, servers]
    related_skills: [security-and-source-acceptance-reviews, python-agent-tool-boundary-hardening]
---

# MCP Integration Workflows

## Overview

Umbrella for MCP server/client setup, usage, and application integration policy, including native Hermes MCP tools and the `mcporter` CLI for ad-hoc calls. Configure servers carefully, verify tool discovery, and test a harmless method before relying on an MCP integration in a task. For multi-user consumers, define and enforce invocation, data handling, action approval and disclosure separately using the application workflow below.

## When to Use

- Connect, authenticate, discover, filter, test, or troubleshoot an MCP server.
- Distinguish native MCP availability from configured or cached schemas.
- Design owner-managed MCP connections, custom-group tool grants, private results and trusted delivery in multi-user applications.
- Keep provider/team delegation and orchestration policy in a dedicated delegation workflow rather than embedding it in integration policy.

## Workflow

1. Identify the consuming runtime before checking transport: this Hermes session, a separate bot/service, another profile, or another host. Do not use this chat's callable MCP tools or saved session as evidence that the application is connected. For a systemd consumer, inspect `systemctl --user show <unit> -p ExecStart -p WorkingDirectory -p MainPID -p InvocationID`, the selected build and narrowly selected feature/store settings; correlate application logs by `_SYSTEMD_INVOCATION_ID` because the launcher and Python child can have different PIDs. Check both launch configuration and application-loaded settings without dumping credentials. Report implementation included, runtime enabled/provisioned, tools discovered, and backend-authenticated call verified as separate states. A session-present status explicitly lacking backend verification proves only saved local state. For a status question, stop after read-only diagnosis; do not enable flags, bootstrap stores, reuse another client's credentials, connect a real endpoint or retrieve private records merely to make the status green. Then identify transport: stdio, HTTP/StreamableHTTP, or SSE.
2. Verify the current package, exact executable/arguments, and runtime requirements before configuring it. Inspect only needed nonsecret configuration fields, not whole credential-bearing configs. Record executable presence and source-declared transport separately from a successful SDK launch; neither proves the entrypoint works or the backend accepts its saved session. For npm servers, inspect `name`, `bin`, and `engines` with `npm view`; compare the result with `node --version`.
3. Probe the server directly under a compatible runtime without replacing system defaults. An ephemeral runtime is suitable for discovery; for a durable multi-client installation, pin the package and compatible runtime behind a stable absolute launcher rather than resolving `@latest` or depending on a disposable package-runner cache.
4. Configure the active profile through supported connection tools, `hermes mcp add`, or `hermes config set`; do not hand-edit Hermes YAML or let an upstream setup command rewrite it. Keep secrets in the approved credential store. With `hermes mcp add`, put `--args` last and account for the interactive tool-selection prompt. Back up existing client settings privately, then compare parsed unrelated settings after registration because native writers can normalize defaults.
5. Test the connection: `hermes mcp test <name>`.
6. List configured servers: `hermes mcp list`, and confirm the expected operation exists rather than asserting an exact tool count that upstream will change.
7. Start a session — tools auto-discover on startup. For running sessions, use `/reload-mcp`.
8. Inspect the harmless operation's annotations and the consumer's approval policy before a model-backed smoke test. If the operation is gated, obtain the appropriate explicit approval or scoped trust decision; do not switch transport or weaken global permissions. Exercise a setup-owned synthetic fixture, assert its structured semantic result and source identity, and preserve the successful call evidence. Catalog discovery and an assistant's success sentence are not backend verification.
9. Record one acceptance row per requested consumer: configured, discovered, backend operation verified, or approval-blocked. Retain denied attempts separately from approved reruns. Stop testing a row once its required operation and result are verified; repeat only after a relevant configuration change or to resolve a concrete evidence gap. Report the working entrypoint, verified results, remaining reload/approval actions and material limits without replaying the setup.

## Cross-harness MCP integrations

- Separate package installation, client registration, workflow instructions, discovered tools and a successful backend operation. A shared executable does not imply shared analysis state or working access from every client.
- Bind trust to the reviewed server and effective tool subset, not to a claim that the whole package is read-only. Inspect actual annotations even for offline reads, keep server-initiated sampling disabled unless needed and approved, and distinguish host-side catalog filtering from an OS sandbox. Approval in one client does not grant another client runtime or debugging permission.
- Parse the operation result, not a whole transcript substring: a fixture value can also occur in a prompt, schema, catalog search or assistant summary. Match the exact tool invocation and its returned payload, then assert typed fields, coverage and error state. Recover truncated evidence before classifying a failed parser assertion as a backend failure.
- Verify standalone CLI access and orchestrated provider access independently. T3's own MCP tools do not prove third-party server forwarding; inspect the effective provider home, environment and session overrides, then test the exact requested surface. Use [the T3 reference](references/t3-code-mcp.md#third-party-mcp-tools-in-t3-provider-sessions) for the acceptance sequence.
- When several local clients need the same stateful toolkit, consider one pinned installation with independent stdio sessions before adding a shared HTTP service; this avoids unnecessary deployment and mutable-session coupling. Treat this as a design choice, not an already verified installation.
- For GhidraMCP/REA selection, target-specific prerequisites, setup previews and harmless analysis verification, load [reverse-engineering MCP integrations](references/reverse-engineering-mcp.md).

## Public-server review and publication

1. **Separate file distribution from endpoint exposure.** Inspect routes and release inputs independently: a read-only MCP without filesystem tools can still leak private notes through a repository, sdist, container context or static web root. Explain conditional findings as the exact condition, disclosure mechanism and affected information; do not inflate metadata exposure into a demonstrated credential leak or remote file-read exploit.
2. **Inventory before describing, then preserve and isolate.** Derive sensitive artifact names from the actual tree rather than guessing them. Keep private notes and migration receipts intact locally, hash-check preservation, and use an explicit code/public-fixture selection for isolated implementation and review. Do not import private data merely to make portable tests pass.
3. **Verify the artifact, not just ignore rules.** Require independent public-file allowlists for wheel, sdist, source export and container context as applicable. `.gitignore` is not a publication boundary. Inspect actual archive membership and bytes, compare packaged runtime hashes to frozen reviewed source, and test the clean package without private operator files.
4. **Keep claims and authority scoped.** Distinguish an inspector's synthetic self-tests from inspection of real release artifacts, and an isolated candidate from an integrated implementation. Choose anonymous versus restricted access explicitly; read-only annotations, SDK limits and a successful local test are not public-deployment approval.

For the ordered inventory, isolated-checkout, archive-inspection and deployment-boundary recipe, load [references/public-server-release-safety.md](references/public-server-release-safety.md).

## Multi-user application integration workflow

These are design and acceptance requirements, not evidence that an implementation already satisfies them.

1. **Generalize policy before implementing the first server.** Define shared connection, invocation, classification, action-approval and delivery contracts, then configure the first integration as an instance. Apply operator-approved defaults to MCPs generally rather than hard-coding a ticket-only privacy path. Record a known server's actual read-only capability separately; do not infer that all MCPs are read-only or that read access permits disclosure.
2. **Separate policy axes in storage and management UI.** Keep model access, per-user/custom-group integration and tool grants, upstream credential ownership, public/private data classification, side-effect approval and publication policy independent. Deny invocation without a grant even for public information. Treat unknown information as private and unknown effects as approval-required; upstream annotations such as `readOnlyHint` are hints, not enforcement. Show effective access and policy provenance rather than one ambiguous enabled/private toggle.
3. **Choose the simplest approved transport and make account ownership honest.** Accept stdio when an existing local adapter makes it simpler; do not add an HTTP bridge merely to preserve an earlier HTTP-first proposal. Keep HTTP/StreamableHTTP support and its endpoint policy intact. For a multi-user application, bind stdio connections to operator-provisioned named launch profiles outside source, not executable/argv/cwd/environment supplied by a model or ordinary UI user. Use direct argv without a shell, a controlled working directory, minimal explicit environment and existing approved secret/session references. Inspect the installed SDK's environment merging before asserting isolation; an empty supplied environment need not remove inherited defaults. Bound process I/O and lifetime, suppress private stderr, and verify cancellation cleanup with a real disposable SDK subprocess fixture. Enforce local caller grants without claiming upstream per-user isolation. Keep a credential-resolution seam for future verified per-user MCP OAuth; do not silently invent accounts, reuse unrelated sessions or let the model choose credentials. Implementation approval alone does not authorize connecting the real server or reading its data.
4. **Bind authority before tool discovery.** Derive the requester, conversation and permitted destination from verified handler context, never model arguments, quoted messages, display names or upstream content. For a growing catalog, use bounded deterministic keyword search over the requester's currently granted, reviewed tool metadata, then describe/load full schemas on demand and independently authorize calls. Do not eagerly return all schemas through the search wrapper. Keep loaded definitions request-scoped and track their policy/version dependencies through completion, publication and history persistence. Count and log actual underlying tool operations so wrappers cannot hide calls or bypass budgets. Supply trusted owner-authored usage guides on demand, with keywords, good/bad examples and scope/pagination/privacy caveats; guides teach use but cannot grant access or approve disclosure. Never promote retrieved content into trusted guidance. Recheck current grants, membership and scope after awaited work and before releasing results so revocation invalidates in-flight authority; hiding tools is not an access check.
5. **Separate invocation approval from disclosure consent.** Private access requires the configured human lookup approval; side-effecting or unknown-effect operations require explicit enablement and exact-action confirmation. Bind durable, expiring, single-use approval to the actor, conversation, namespaced tool, validated arguments and relevant policy version. Reject edited, replayed, expired or cross-user confirmations. Preserve uncertain side effects without blind automatic retry because reconnecting does not prove the original call failed.
6. **Isolate private results before model use.** Keep them out of public model context/history, progress, titles, sources, logs, caches and unrelated outbound tool arguments, not merely out of the final reply. A model instruction to keep a secret cannot undo earlier context exposure. Restrict private reasoning and tool chaining to the approved scope and delivery path.
7. **Use a trusted delivery controller.** Prefer an authenticated choice between DM to the approved requester and sharing in the original bound conversation when policy permits. Public disclosure needs consent for the exact final draft; a lookup grant or DM choice is not publication permission. Recheck authority at release. Do not expose an arbitrary model-selected DM recipient, guess a destination, fall back to public delivery when DM fails, or substitute another thread. Cancel safely when identity or scope is insufficient.
8. **Check the full destination audience, not only the requester.** For ticket or internal-ops integrations, use an owner-managed application group containing explicit user IDs for the owner and approved admins; a Discord Administrator bit or staff-like role name does not itself grant access. Resolve Discord identity from verified Discord context, never substitute a Telegram ID or invent missing admin IDs. Before any group/thread disclosure, prove that effective readers are within the approved audience, including parent-channel inheritance, @everyone, role/member overwrites and owner/administrator bypass. Public-thread readers include everyone able to view the parent, not merely joined members; private-thread checks also include Manage Threads access. Trust service accounts only by explicit configuration, not merely because they are bots. Treat the debug-log destination as a separate disclosure boundary. An incomplete member cache or permission-read failure cannot prove absence of unauthorized readers: retain DM/ephemeral delivery and omit unsafe share controls. Reject forged or stale share callbacks too, recheck current audience and grants immediately before release, and preserve exact-draft consent. State that separate Discord API operations do not provide an atomic visibility guarantee and cannot undo later permission changes or copies. Keep this as a generic integration disclosure gate, not a ticket-only implementation.
9. **Accept the composed lifecycle, not just HTTP happy paths.** Exercise a real SDK/transport fixture, disposable persistent stores across restart and the actual handler/model-client/fake-messaging composition. Cover unauthorized discovery and dispatch, prompt injection, revocation during awaits, approval replay/expiry, edited publication drafts, blocked DM, cross-user/thread access and all public output channels. Keep tests offline unless live access was explicitly authorized; report fixture success separately from unperformed live connection and delivery gates. For scalable People/group controls and cached Discord identity presentation, also load `frontend-design`.

## Multi-user boundary checks

- **Honor an explicit trusted-debug-sink exception without weakening answer privacy.** When the operator explicitly enables readable, unredacted tool names/arguments/results/errors (including MCP discovery and human-confirmed private execution) in a designated non-public request log, treat that as authorization for this separate log destination, not for public answers, model context/history, arbitrary channels, raw HTTP credential headers or relaxed tool grants. Use an operator-only opt-in with prior suppression as the default; do not silently preserve blanket `details omitted` or secret-pattern masking for opted-in raw tool payloads. Preserve complete returned tool text through bounded parts/attachments instead of extra log-only clipping, distinguish pending approval from actual execution, and correlate callbacks after the original request finishes. State separately that tool output limits still apply and that the owner's visibility assertion does not make all server channels approved.

- **Deploy the management UI against the consumer's actual policy stores.** After explicit activation approval, share the bot's validated model catalog, authority, control store, integration store and operator launch profiles; a demo UI or a second independent store does not manage the running bot. Preserve existing model access separately from owner-only MCP grants. Keep new session/owner-key material outside source in private files, expose no credential values in tool output/chat, bind loopback unless wider exposure is approved, and verify real authenticated owner readback plus unauthenticated denial, Host checks and served asset hashes. Report local session presence separately from backend authentication and defer private-data delivery tests to approved real requests. Validate legacy principal formats before constructing Discord-scoped actors; preserve invalid source entries unchanged and report them rather than normalizing identifiers to make a probe pass.

- **Treat native stdio launch authority as operator-only.** Reference named owner-private launch profiles rather than letting models or management UI supply commands, cwd, environment or credential paths. Use direct argv, explicit session HOME, minimal environment, discarded/private stderr, bounded streams and cancellation/process-tree cleanup. Inspect the installed SDK: MCP 1.30's stock stdio client merges default environment even with env={} and has an unbounded newline reader, so a restricted environment argument alone does not establish isolation. Exercise real SDK protocol pipes plus cancellation/oversize cleanup, not just mocked sessions; a custom bounded transport can retain ClientSession without inheriting the stock spawn/reader behavior.
- **Verify the sending bot and membership prerequisites in positive audience fixtures.** A real guild contains the sending bot as a reader. If service-bot trust is explicitly configured, include its verified Discord ID in operator setup and realistic fixtures; do not silently exempt every bot. Complete-audience proof may require Server Members Intent in both the Developer Portal and runtime plus authoritative membership/ACL evidence. Missing prerequisites must deny sharing without disabling owner DM/ephemeral delivery. Never claim an always-deny fixture demonstrates usable safe sharing.

- **Test intended endpoint classes, not only fixture bypasses.** For owner-managed self-hosted MCP, do not silently substitute public-HTTPS-only support for local HTTP/private endpoints. Keep ordinary web-fetch SSRF rules unchanged; require separately provisioned exact endpoint/address permission for private routes and explicit plaintext-HTTP consent before sending credentials. Verify absent permission, wrong port/path/address, DNS rebinding and redirect denial without contacting real LAN services.
- **Authorize at the actual SDK call boundary.** A polling task can miss revocation between awaited initialize/list-tools preflight and tools/call. Recheck after preflight and immediately before the SDK transport dispatch; retain definition/policy dependencies through final model completion, history persistence and publication.
- **Classify model-visible metadata too.** Private schema enums, property names, tool descriptions and owner guidance can disclose data before invocation. Require exact-version review of the actual offered model definition; changed definitions/guidance invalidate that consent. Tool-use approval alone does not approve metadata disclosure.
- **Exercise actual client logging and delayed commits.** Suppress private payloads in Discord HTTP/webhook as well as MCP client logs, not only application logs. Revalidate the original HTTP owner/session after awaited discovery and before policy writes; returning 401 after committing is not fail-closed logout behavior.

## Hermes MCP Architecture

MCP servers are read from `~/.hermes/config.yaml` under the `mcp_servers:` key at startup via `discover_mcp_tools()` in `tools/mcp_tool.py`. Each server runs as a long-lived asyncio Task on a dedicated background event loop. Tool calls are dispatched onto this loop via `run_coroutine_threadsafe()`.

- **Transport auto-detect:** presence of `url:` → HTTP/StreamableHTTP; presence of `command:` → stdio; `transport: sse` → explicit SSE
- **Tool naming:** registered as `mcp__{server}__{tool}` to avoid collisions
- **Reconnection:** automatic exponential backoff (up to 5 retries); parked servers retry every 300s
- **Side channel config:**
  - `connect_timeout` — initial connection timeout per server (default 60s)
  - `keepalive_interval` — liveness ping cadence for HTTP/SSE (default 180s, min 5s)
  - `tools.include` / `tools.exclude` — whitelist/blacklist tool filtering
  - `supports_parallel_tool_calls: true` — opt-in concurrent dispatch
- **Web extraction backends** (Firecrawl, SearXNG, Tavily, etc.) are configured under `web:` in config.yaml — they are NOT MCP servers but built-in web tools. See `references/hermes-web-backend-and-mcp-config.md` for the full syntax, env vars, and source file:line audit.

## mcporter — CLI for Ad-Hoc MCP Calls

`mcporter` discovers, calls, and manages MCP servers directly from the terminal. It auto-discovers servers configured by other MCP clients (Claude Desktop, Cursor, etc.) on the machine.

**Ad-hoc execution:** `npx mcporter list` avoids a global install, but first inspect `npm view mcporter engines --json` and compare it with `node --version`. If the host runtime is older, run mcporter under a compatible ephemeral Node package (for example `npx -y -p node@24 -p mcporter mcporter list`). Or install globally with `npm install -g mcporter` when the system Node already satisfies the package requirement.

### Quick Start

```bash
# List configured servers
mcporter list

# List tools with schema details
mcporter list <server> --schema

# Call a tool (key=value syntax)
mcporter call linear.list_issues team=ENG limit=5

# Call with JSON payload
mcporter call <server.tool> --args '{"limit": 5}'

# Machine-readable output (recommended)
mcporter call <server.tool> key=value --output json
```

### Ad-Hoc Servers (No Config Needed)

```bash
# Connect to any MCP server by URL
mcporter list --http-url https://some-mcp-server.com --name my_server

# Run a stdio server on the fly
mcporter list --stdio "npx -y @modelcontextprotocol/server-filesystem" --name fs

# Call ad-hoc server directly
mcporter call --stdio "bun run ./server.ts" scrape url=https://example.com
```

### Auth and Config

```bash
mcporter auth <server | url> [--reset]   # OAuth login
mcporter config list                     # Show config
mcporter config add/remove <server>      # Manage servers
mcporter daemon start/stop/restart       # Persistent connections
```

### Code Generation

```bash
mcporter generate-cli --server <name>        # Generate CLI wrapper
mcporter emit-ts <server> --mode types       # TypeScript types
mcporter emit-ts <server> --mode client      # TypeScript client
```

### Tips

- Use `--output json` for structured output that's easier to parse.
- Ad-hoc servers work without config — useful for one-off calls.
- OAuth auth may require interactive browser flow: `terminal(command="mcporter auth <server>", pty=true)`.

## Common Pitfalls

1. **Confusing web extraction backends with MCP servers** — Firecrawl as a built-in `web.extract_backend` is configured under `web:` and points to the Firecrawl REST API through `FIRECRAWL_API_URL`. The Firecrawl MCP integration is separate: launch the `firecrawl-mcp` stdio package (or use Firecrawl's documented hosted MCP endpoint). Do **not** pass the plain Firecrawl REST URL such as `http://localhost:3002` to `hermes mcp add --url`; that URL is not an MCP transport endpoint. See `references/self-hosted-firecrawl.md`.
2. Editing another Hermes profile by accident.
3. Assuming a server is registered before tool discovery confirms it.
4. Testing with a destructive method first.
5. Losing environment variables when launching stdio servers. Inspect the server-specific endpoint override as well as the inherited environment: a Firecrawl MCP `env.FIRECRAWL_API_URL` pointing at loopback can override a correct LAN URL in `.env`. Diagnose with the exact MCP call and a separate direct-backend probe; a successful REST scrape does not establish that MCP works. Do not change unrelated endpoint configuration during an update-only verification.
6. Not accounting for session TTL on HTTP MCP servers — if `keepalive_interval` is higher than the server's idle session TTL, tool calls land on dead sessions and pay the full reconnect penalty.
7. Forgetting that self-hosted Firecrawl (`FIRECRAWL_API_URL`) makes the API key optional on the server side — check `USE_DB_AUTHENTICATION` on your Firecrawl instance.
8. Assuming an MCP list return is one JSON array in `content[0].text` — FastMCP can emit one text content block per list item. Prefer the declared `structuredContent` shape when present; otherwise parse all text blocks and preserve every item. A failing smoke parser does not itself establish a server failure.
9. Confusing adapter health with OpenAI connectivity — verify tunnel daemon readiness and a real call from the consuming OpenAI surface separately. Installed unit templates or active local MCP servers do not establish an active tunnel.
10. Treating callable MCP tools as dot wake events — inventory tools and subscription/event capabilities separately. A supported installed plugin does not prove that custom incoming events, Discord messages, or task completion wake a dot. Verify the actual consuming account and each proposed trigger end to end before claiming support.
11. Preparing a connection handoff by changing the deployment — use read-only systemd/config inspection and authenticated initialize/tools-list/read calls; never create credentials, expand permissions, submit agent work, or enable daemons merely to document readiness. Preserve exact live input schemas and annotation hints, add stricter runtime bounds separately, timestamp sanitized results, and mark missing cloud IDs/workspace associations explicitly instead of inferring them from local provider auth.
12. Equating saved-session continuation with live messaging ownership — verify the owning-process contract before adding session_id to an adapter. Transcript turn leases serialize writers but do not delegate authority or attach to the messaging agent. Keep adapter-owned task gates separate from explicit per-principal session grants; follow verified compression edges only, never /new/reset/branch/delegate children or the latest route occupant.
13. Retrying gateway plugin injection as if its Boolean return were a durable receipt — treat ctx.inject_message acceptance as asynchronous scheduling until owner-side admission is durably acknowledged. Preserve ambiguous outcomes without automatic redispatch, keep human approval responders untouched, and obtain approval before enabling plugin gateway injection or changing the service.
14. Resuming goals through generic slash input — check the current goal implementation before delegating resume. A default budget reset or cleared wait barrier can bypass the owner's limits. Require budget-preserving, version-checked resume and refuse exhausted, parked, approval-blocked or clarification-blocked goals.
15. Hiding handoff correlation IDs — return task_id, gateway, run_id and exact upstream session_id consistently on submit/replay/status/control; use null until reported rather than inventing or trimming IDs. Validate run/status/session before updating the ledger. An identifier does not grant authority. Verify deployment hashes: the development checkout may be uncommitted while production is a non-Git copy on another host.
16. Separate inventory repair from history and live-owner control. Trace the production adapter's effective per-operation backend before restarting a dashboard or restoring a core patch; a registered MCP tool can survive after its custom backend route disappears. Do not rename `/api/dot/sessions` to `/api/sessions` without checking hidden/archive/physical-child coverage, pagination and data projection. Keep any inventory-only origin override fixed in operator configuration, preserve effective principal/gateway grants, and regression-test that task/history/control/receipt origins do not move. For live Telegram controls, verify canonical owner admission, exact target/turn fencing and independently authenticated bot attribution; ordinary messages must not bypass pause, approvals, clarifications or goal limits. Re-evaluate installed extension/control APIs before declaring core edits necessary. See [references/hermes-live-session-control.md](references/hermes-live-session-control.md) for the route-diagnosis sequence, read-only inventory recipe and full-control proof obligations.

## Provider-specific setup

- REA reverse-engineering toolkit, compatible Ghidra/JDK and TShark selection, cross-harness verification: [references/rea-integration.md](references/rea-integration.md).
- OpenAI-hosted access to private MCP, runtime permissions, and security boundaries: [references/openai-secure-mcp-tunnel.md](references/openai-secure-mcp-tunnel.md).

## Local T3 Code Inventory

For OAuth setup, read-only smoke testing, script-only calls through the installed Hermes runtime, and runtime reload boundaries, load [references/t3-code-mcp.md](references/t3-code-mcp.md).

- Distinguish tools callable in the current Hermes session from T3's cached provider tool schemas. A provider's `userdata/providers/.../brain/.../mcp/t3-code/*.json` can contain a catalog, but it is not a live authenticated `tools/list` response.
- Probe a discovered HTTP MCP endpoint with `initialize` before claiming connectivity. An `invalid_mcp_credential` HTTP 401 establishes that the endpoint exists, not that Hermes is authorized. Do not mint credentials or connect a write-capable principal merely to inventory tools.
- Use `uv run --no-project` for standalone inspection scripts. Running `uv run --directory` against a live application's source checkout can recreate its `.venv` and sync dependencies even for a read-only Python command.

## FastMCP local query servers

- Use typed object return annotations such as `dict[str, object]` and explicit `structured_output=True` when structured MCP results are required. A bare `dict` annotation can produce text-only results with structuredContent=None even though the call succeeds. Verify outputSchema and a real tools/call response, not only discovery.
- Keep SQLite connection ownership consistent with handler execution. For short local reads, async tool handlers can keep a main-loop-owned connection on its creating thread; do not assume sync handlers always run on that thread. Exercise the real stdio client/server before embedding.

## Verification Checklist

- [ ] Correct profile/config edited.
- [ ] Current package name, binary, and runtime requirement verified.
- [ ] Server process/transport reachable.
- [ ] Tools discovered and the expected operation is present.
- [ ] Harmless real call succeeds against the ultimate backend, not only MCP discovery.
- [ ] A new/reloaded Hermes session exposes the intended tools.
