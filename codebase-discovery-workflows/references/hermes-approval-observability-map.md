# Hermes Agent — Approval Lifecycle & Plugin Observability Surface Map

**Commit:** 4281151ae (Jul 2026, 71 behind origin/main)
**Generated:** Read-only; no files modified during discovery.
**Covers:** Terminal, file, MCP, plugin tools; delegation/cron; plugin hook payloads/order; gateway+desktop events; session/log stores.

---

## A. Architecture Overview (ASCII Flow)

```
  LLM emits tool call
       │
       ▼
  model_tools.handle_function_call()
    └── resolve_pre_tool_block()           ← pre_tool_call hook (plugin approve/block)
          │
          ├── Block?        → post_tool_call(status="blocked") → return error to agent
          │
          ├── Approve?      → request_tool_approval()          ← PLUGIN → HUMAN GATE
          │                     └── _run_approval_gate()
          │                           │
          │                           ├── CLI callback?    → prompt_dangerous_approval()
          │                           ├── Gateway session? → _await_gateway_decision()
          │                           │                        → submit_pending → notify user
          │                           │                        → poll w/ heartbeat (gateway_timeout)
          │                           │                        → _fire_approval_hook(pre)
          │                           │                        → user responds (/approve|/deny)
          │                           │                        → _fire_approval_hook(post)
          │                           ├── Cron session?    → cron_mode check (deny|approve)
          │                           └── Script/other?    → auto-approve (or fail-closed)
          │
          └── Observers only → continues to tool dispatch
                                  │
                                  ▼
  tool_executor.py → terminal_tool.py / file_tools.py / etc.
       │
       ├── Terminal command:
       │     check_all_command_guards(command, env_type)
       │       ├── Hardline patterns?    → BLOCK (no bypass)
       │       ├── Sudo stdin guard?     → BLOCK (no bypass)
       │       ├── User deny rule?       → BLOCK (no bypass)
       │       ├── YOLO active?          → ALLOW
       │       ├── Permanent allowlist?  → ALLOW
       │       ├── CLI?                  → prompt_dangerous_approval()
       │       ├── Gateway?              → _await_gateway_decision()
       │       ├── Cron?                 → cron_mode (deny→block|approve→allow)
       │       └── Script/other          → auto-approve
       │
       ├── Execute code:
       │     check_execute_code_guard(code, env_type)
       │       └── Same layered pipeline, pattern-keyed as "execute_code"
       │
       └── post_tool_call hook (observers)
       
Memory/skill write:
  evaluate_gate(subsystem)
    ├── Gate off (default)             → allow
    ├── Gate on + memory + CLI         → inline callback prompt
    ├── Gate on + memory + gateway     → stage to <HERMES_HOME>/pending/memory/
    └── Gate on + skills (any origin)  → stage to <HERMES_HOME>/pending/skills/
```

## B. Guard Layers (in execution order)

| Layer | File:Line | Bypassable? | Detected by |
|-------|-----------|-------------|-------------|
| Hardline patterns | `tools/approval.py:366-399` | No (below yolo) | regex: `rm -rf /`, `mkfs`, `dd of=/dev/sd`, fork bomb, `kill -1`, shutdown/reboot |
| Sudo stdin guard | `tools/approval.py:433-448` | No (below yolo) | regex: `echo ... \| sudo -S` |
| User deny rules | `tools/approval.py:466-496` | No (below yolo) | `approvals.deny` patterns in config.yaml |
| YOLO bypass | `tools/approval.py:34,1517,2588` | Process `HERMES_YOLO_MODE` frozen at import / session `/yolo` | `_YOLO_MODE_FROZEN = env var at import time` — prevents mid-session injection via skills |
| Permanent allowlist | `tools/approval.py:1576-1648,1630` | Config-persisted `approvals.permit` | Positive list in config.yaml |
| Session allowlist | `tools/approval.py:1511,1562` | In-memory, cleared on session end /new/reset | `_session_allowlist` per `pattern_key` |
| Smart approval | `tools/approval.py:1921-1997` | Requires `auxiliary.approval` config | Auxiliary LLM classifies risk |
| CLI prompt | `tools/approval.py:1663-1760` | `input()` thread with timeout | Per-thread callback via `terminal_tool.set_approval_callback()` |
| Gateway queue | `tools/approval.py:2419-2534` | `_await_gateway_decision()` poll loop | `submit_pending()` → `gateway/run.py:_pending_approvals` |
| Cron mode | `tools/approval.py:1862,2602-2630` | `approvals.cron_mode: approve` | `_get_cron_approval_mode()` returns "deny" or "approve" |

## C. All Entry Points for Approval

| Entry Point | File:Line | Caller(s) | Returns |
|-------------|-----------|-----------|---------|
| `check_dangerous_command()` | `tools/approval.py:2231` | `terminal_tool.py` → `check_all_command_guards()` | `{"approved": bool, "message": str\|None}` |
| `check_all_command_guards()` | `tools/approval.py:2537` | `terminal_tool.py:285` | Same shape; tirith + dangerous-command merged |
| `check_execute_code_guard()` | `tools/approval.py:2953` | `code_execution_tool.py` | Same shape; pattern-key = "execute_code" |
| `request_tool_approval()` | `tools/approval.py:2301` | `plugins.py:resolve_pre_tool_block()` → plugin `"approve"` directive | Same shape; pattern-key = `plugin_rule:<tool>:<hash>` |
| `request_elicitation_consent()` | `tools/approval.py:3158` | `mcp_tool.py:MCPElicitHandler.__call__()` | MCP `ElicitResult(action=...)` |
| `evaluate_gate()` | `tools/write_approval.py:253` | Memory/skill write calls | `GateDecision(allow\|blocked\|stage)` |

## D. Contextvar Thread Safety

| ContextVar | File:Line | Purpose |
|------------|-----------|---------|
| `_approval_session_key` | `tools/approval.py:40` | Gateway session identity |
| `_approval_turn_id` | `tools/approval.py:44` | Turn correlation for plugin hooks |
| `_approval_tool_call_id` | `tools/approval.py:48` | Tool call correlation for plugin hooks |
| `_hermes_interactive_ctx` | `tools/approval.py:62` | Interactive CLI detection per thread |

Session key resolution (line 154-166): ① contextvar → ② `gateway.session_context` → ③ `os.environ`.

## E. Plugin Hook Inventory (VALID_HOOKS)

Canonical registry: `hermes_cli/plugins.py:135-213`.

### E1. Tool Lifecycle Hooks

| Hook | Direction | File:Line | Payload Highlights |
|------|-----------|-----------|-------------------|
| `pre_tool_call` | Plugin→Agent (can veto/escalate) | `plugins.py:136` | `tool_name, args, task_id, session_id, tool_call_id, turn_id, api_request_id, middleware_trace` |
| `post_tool_call` | Agent→Plugin (observer) | `plugins.py:137` | Same as pre + `result, duration_ms, status, error_type, error_message` |
| `transform_tool_result` | Plugin→Agent (transform) | `plugins.py:139` | Return dict with `result` + optional `output_format` |
| `transform_terminal_output` | Plugin→Agent (transform) | `plugins.py:138` | Return transformed terminal text |

**pre_tool_call directive contract** (`plugins.py:2155-2173`):
- `{"action": "block", "message": "..."}` → vetoes the tool call
- `{"action": "approve", "message": "...", "rule_key": "..."}` → escalates to human gate via `request_tool_approval()`
- First valid directive wins; invalid/observer returns are silently ignored

### E2. LLM Lifecycle Hooks

| Hook | Direction | File:Line | Payload Highlights |
|------|-----------|-----------|-------------------|
| `pre_llm_call` | Plugin→Agent (can inject context) | `plugins.py:144` | `session_id, user_message, turn_id, provider, model` |
| `post_llm_call` | Agent→Plugin (observer) | `plugins.py:145` | Same as pre + `response, usage, duration_ms` |
| `pre_api_request` | Agent→Plugin (observer) | `plugins.py:157` | `provider, model, request{turn_id, api_request_id}, body` |
| `post_api_request` | Agent→Plugin (observer) | `plugins.py:158` | Same as pre + `response, usage, finish_reason` |
| `api_request_error` | Agent→Plugin (observer) | `plugins.py:159` | Same as pre + `error, traceback` |

`pre_llm_call` context injection (line 1898-1908): callback returns `{"context": "..."}` or plain string → appended to current user message. Never persisted. Never modifies system prompt (preserves prompt cache prefix).

### E3. Session Lifecycle Hooks

| Hook | File:Line | Fired by | Payload |
|------|-----------|----------|---------|
| `on_session_start` | `plugins.py:160` | `agent/conversation_loop.py:368` | `session_id, platform, profile_name, agent_type` |
| `on_session_end` | `plugins.py:161` | `agent/turn_finalizer.py:519` | Same as start + `interrupted, message_count, total_tokens` |
| `on_session_finalize` | `plugins.py:162` | `gateway/run.py:5950` (on idle expiry / reset / shutdown) | `session_id, platform, interrupted, message_count` |
| `on_session_reset` | `plugins.py:163` | `gateway/run.py:7681` (on `/new`) | Same as finalize |

### E4. Verification & Gateway Dispatch Hooks

| Hook | File:Line | Payload | Return Contract |
|------|-----------|---------|-----------------|
| `pre_verify` | `plugins.py:156` | `tool_name, args, result` | `{"action": "continue", "message": "..."}` to keep agent going (bounded by `agent.max_verify_nudges`) |
| `pre_gateway_dispatch` | `plugins.py:173` | `event: MessageEvent, gateway: GatewayRunner, session_store` | `{"action": "skip", "reason": "..."}` | `{"action": "rewrite", "text": "..."}` | `{"action": "allow"}` | `None` |

### E5. Approval Lifecycle Hooks

| Hook | File:Line | Fired By | Payload |
|------|-----------|----------|---------|
| `pre_approval_request` | `plugins.py:186` | `tools/approval.py:2453` (gateway path) / `2899` (CLI path) | `command, description, pattern_key, pattern_keys, session_key, surface` |
| `post_approval_response` | `plugins.py:187` | `tools/approval.py:2525` (gateway path) / `2911` (CLI path) | Same as pre + `choice: "once"|"session"|"always"|"deny"|"timeout"` |

Observer-only hooks — return values are ignored. Plugins cannot veto or pre-answer an approval from these hooks.

### E6. Kanban Task Lifecycle Hooks

| Hook | File:Line | Fired By | Payload |
|------|-----------|----------|---------|
| `kanban_task_claimed` | `plugins.py:210` | Dispatcher process (`hermes_cli/kanban_db.py:154-160`) | `task_id, board, assignee, run_id, profile_name` |
| `kanban_task_completed` | `plugins.py:211` | Worker process | Same + `summary` |
| `kanban_task_blocked` | `plugins.py:212` | Worker process | Same + `reason` |

### E7. Subagent Lifecycle Hooks

| Hook | File:Line | Fires at | Payload |
|------|-----------|----------|---------|
| `subagent_start` | `plugins.py:164` | `tools/delegate_tool.py:1410` (child spawn) | `subagent_id, parent_id, depth, goal, model, started_at` |
| `subagent_stop` | `plugins.py:165` | `tools/delegate_tool.py:2746` (child termination) | Same as start + `result, duration, token_usage, cost` |

## F. Plugin Hook Firing Points (invoke_hook call sites)

| Call Site | File:Line | Hook(s) | Context |
|-----------|-----------|---------|---------|
| Agent turn start | `agent/conversation_loop.py:368` | `on_session_start` | Per-turn session start |
| Agent turn end | `agent/turn_finalizer.py:519` | `on_session_end` | Per-turn session end |
| Turn finalizer post-tool | `agent/turn_finalizer.py:393` | `post_tool_call` (transform) | After tool result is available |
| Turn finalizer pre-context | `agent/turn_finalizer.py:371` | `transform_tool_result` | Before context injection |
| Pre-LLM call | `agent/turn_context.py:481-482` | `pre_llm_call` | Before LLM API call |
| Tool dispatch | `model_tools.py:1176-1194` | `pre_tool_call` | Before every tool execution |
| Post-tool dispatch | `model_tools.py:1005-1020` | `post_tool_call` | After tool result |
| Terminal output | `tools/terminal_tool.py:2690` | `post_tool_call` (transform) | After terminal command result |
| Gateway session finalize | `gateway/run.py:5950` | `on_session_finalize` | On idle expiry / reset |
| Gateway session reset | `gateway/run.py:7681` | `on_session_reset` | On `/new` |
| Gateway pre-dispatch | `gateway/run.py:8914` | `pre_gateway_dispatch` | Per inbound user message |
| Gateway kanban | `gateway/run.py:5948-5951` (via slash_commands) | kanban hooks | Per kanban task state transition |
| CLI session start | `cli.py:1167` | `on_session_start` | CLI turn start |
| CLI session end | `cli.py:6941` | `on_session_end` | CLI turn end |
| Subagent start | `tools/delegate_tool.py:1410` | `subagent_start` | Child agent spawn |
| Subagent stop | `tools/delegate_tool.py:2746` | `subagent_stop` | Child agent termination |
| Approval gateway request | `tools/approval.py:2453` | `pre_approval_request` | Before gateway approval notify |
| Approval gateway response | `tools/approval.py:2525` | `post_approval_response` | After gateway approval resolution |
| Approval CLI request | `tools/approval.py:2899` | `pre_approval_request` | Before CLI approval prompt |
| Approval CLI response | `tools/approval.py:2911` | `post_approval_response` | After CLI approval choice |
| TUI gateway lifecycle | `tui_gateway/server.py:412` | `on_session_start/end/finalize` | TUI session lifecycle |
| API server tool progress | `gateway/run.py:17508` | (tool logger) | SSE tool progress events (not plugin hooks) |

## G. Hook-Triggered Approval Channel

When a plugin's `pre_tool_call` returns `{"action": "approve", ...}`, the tool
call is intercepted and sent to `request_tool_approval()`:

```
plugins._get_pre_tool_call_directive_details()
  └── invoke_hook("pre_tool_call", ...)
       └── callback returns {"action": "approve", "message": "...", "rule_key": "..."}
            └── resolve_pre_tool_block()
                 └── request_tool_approval(tool_name, reason)
                      └── _run_approval_gate(pattern_key=f"plugin_rule:{tool}:{hash}")
```

Allowlist grain: `rule_key` controls how fine-grained the `[a]lways` permission is:
- Explicit `rule_key` → exact that key
- Default → `tool_name:sha256(reason)[:12]` so different reasons on the same tool get independent entries

## H. Gateway `_pending_approvals` Lifecycle

```
runner._pending_approvals: Dict[session_key, dict]
  → submit_pending(session_key, approval_data)     — enqueues
  → approve_session(session_key, choice)            — resolves via /approve
  → _await_gateway_decision()                       — blocks agent thread
  → _clear_session_boundary_security_state(key)     — on /new /reset
  → session expiry finalizer pops key               — on idle timeout
  → shutdown: .clear()                              — on gateway stop
```

## I. Shipped Observability Plugins

### I1. NeMo Relay (`plugins/observability/nemo_relay/`)

Hooks into 15+ lifecycle points. Key event names emitted via `nemo_relay.scope.event()`:

| Event Name | File:Line | Trigger |
|------------|-----------|---------|
| `hermes.session.end` | `nemo_relay/__init__.py:433` | Session end + ATIF export |
| `hermes.turn.start` | `nemo_relay/__init__.py:451` | Pre LLM call |
| `hermes.turn.end` | `nemo_relay/__init__.py:457` | Post LLM call |
| `hermes.approval.request` | `nemo_relay/__init__.py:579` | Pre approval request |
| `hermes.approval.response` | `nemo_relay/__init__.py:585` | Post approval response |
| `hermes.subagent.start` | `nemo_relay/__init__.py:263` | Subagent spawn |
| `hermes.subagent.stop` | `nemo_relay/__init__.py:273` | Subagent stop |
| `hermes.api.response.unmatched` | `nemo_relay/__init__.py:496` | Post API request with no matching span |
| `hermes.api.error` | `nemo_relay/__init__.py:519` | API request error with no matching span |
| `hermes.tool.response.unmatched` | `nemo_relay/__init__.py:564` | Post tool call with no matching span |

Also supports **managed execution** — if enabled via `adaptive_enabled`:
- `llm_execution` middleware — intercepts LLM calls for managed dispatch
- `tool_execution` middleware — intercepts tool calls for managed dispatch

### I2. Langfuse (`plugins/observability/langfuse/`)

Hooks into 6 lifecycle points (line 1128-1137):
- `pre_api_request` / `post_api_request` — per-API-call generation traces
- `pre_llm_call` / `post_llm_call` — turn-level spans
- `pre_tool_call` / `post_tool_call` — tool spans

Trace state capped at 256 concurrent turns via LRU eviction (line 65).
Credentials validated with prefix-based guard (`pk-lf-`, `sk-lf-`) to prevent silent trace drops (line 77-80).

## J. Write Approval (Memory/Skills)

- **Config:** `memory.write_approval` / `skills.write_approval` booleans (default off) — `tools/write_approval.py:67-89`
- **Decision matrix:** `evaluate_gate()` at `tools/write_approval.py:253-312`
  - Gate off → allow
  - Gate on + memory + CLI → inline approve/deny callback
  - All other paths → stage to `<HERMES_HOME>/pending/{memory,skills}/<id>.json`
- **Background-origin detection:** `write_approval.py:207-223` — reads `skill_provenance` ContextVar
- **Skill gist (no LLM):** `write_approval.py:388-416` — heuristic one-line summary
- **Skill diff:** `write_approval.py:429-493` — unified diff against current on-disk content
- **Does NOT fire plugin hooks** — write_approval is a separate gate outside the plugin hook system

## K. Session & Log Stores

| Store | File | Location | Format |
|-------|------|----------|--------|
| SessionStore (synchronous) | `gateway/run.py:2851` | JSON files | `sessions/` dir |
| AsyncSessionStore | `gateway/run.py:2860` | Wraps SessionStore | Same |
| SessionDB (SQLite) | `gateway/run.py:3041-3051` via `hermes_state.py` | SQLite (FTS5) | `state.db` |
| Session auto-prune | `gateway/run.py:3059-3069` | `sessions.auto_prune` config | Retention: 90 days default |
| Gateway log | `~/.hermes/logs/gateway.log` | File | Text |
| Agent log | `~/.hermes/logs/agent.log` | File | Text |
| Error log | `~/.hermes/logs/errors.log` | File | Text |
| Cron output | `~/.hermes/cron/output/<job_id>/` | Per-run markdown files | File per run |
| Pending approvals | `<HERMES_HOME>/pending/{memory,skills}/` | JSON files | Survives restarts |

## L. Gateway Stream Events (`gateway/stream_events.py`)

| Event | Type | Field:Line | Content |
|-------|------|------------|---------|
| `MessageChunk` | Frozen dataclass | `stream_events.py:44` | `text: str` — streaming delta |
| `MessageStop` | Frozen dataclass | `stream_events.py:56` | `final: bool` — segment complete |
| `Commentary` | Frozen dataclass | `stream_events.py:72` | `text: str` — completed interim message |
| `ToolCallActive` | Frozen dataclass | `stream_events.py:85` | Tool execution started |
| `ToolCallResult` | Frozen dataclass | `stream_events.py:105` | Tool execution finished |
| `ToolChrome` | Frozen dataclass | (further in file) | Visual-only chrome text (may be dropped by platform) |

## M. Known Blind Spots

1. **MCP elicitation bypasses plugin hooks** — `request_elicitation_consent()` → `_run_approval_gate()` but never `_fire_approval_hook()`
2. **Write approval bypasses plugin hooks** — `evaluate_gate()` in `write_approval.py` never fires pre/post_approval hooks
3. **Slash-confirm bypasses plugin hooks** — `slash_confirm.py` is standalone; no plugin hooks exist for slash confirmations
4. **Computer-use has no dedicated observability** — reuses generic tool hooks only; no screen-capture or click events exposed
5. **Cron lifecycle has no plugin hooks** — no VALID_HOOKS entry for cron scheduling or execution
6. **No approval hooks for permanent allowlist writes** — `approve_permanent()` at `tools/approval.py:1576` writes config.yaml directly
7. **Tool execution middleware** (`invoke_middleware("tool_execution")`) — registered by NeMo Relay but NOT consumed by standard `model_tools.handle_function_call()`; only consumed by NeMo's managed execution path

## N. Cron Lifecycle

- **Gateway lifecycle guard:** `cron/lifecycle_guard.py:1-141` — blocks cron prompts targeting gateway lifecycle commands
- **Cron approval:** `tools/approval.py:2602-2630` — `approvals.cron_mode: deny` (default) blocks dangerous commands; `approve` allows
- **Cron session detection:** `tools/approval.py:193-194` — `HERMES_CRON_SESSION` env var; cron is explicitly excluded from `_is_gateway_approval_context()` to avoid blocking with no listener
- **Cron has no plugin hooks** — scheduler (`cron/scheduler.py`) never calls `invoke_hook()`
