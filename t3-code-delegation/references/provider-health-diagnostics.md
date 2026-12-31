# T3 provider readiness timeouts and stale status

## Distinguish the failure

`orchestrator_capabilities` reads the provider registry. Calling it again need not rerun probes. A `canRunChildTask=false` timeout constraint can reflect an old startup snapshot while existing sessions and native CLIs work.

Inspect allowlisted fields from `~/.t3/caches/<instanceId>.json`: `checkedAt`, `status`, `version`, `message`, and corresponding advisory timestamps. Do not dump auth/account fields. File mtime is insufficient: separate usage-limit updates can rewrite a cache with unchanged health `checkedAt`.

Resolve the running T3 executable with `/proc/<server-pid>/exe`; source from a different checkout/build is not authoritative. The installed T3 executable can embed readable bundled JS. Use mmap string searches to inspect narrow source windows instead of dumping the binary or boot logs. Boot logs can contain live pairing URLs and QR credentials: never print them wholesale.

Run exact configured CLI `--version` probes with bounded subprocesses. Compare the invoking environment and T3 process environment without printing secrets. Check live system pressure. Healthy `--version` disproves missing/broken CLI startup for that invocation, not model entitlement, account health or actual inference success.

## Threads marked running without activity

Compare each active run's start, last substantive timeline item, pending questions and queue with its actual provider process. A recent user steering message can advance the thread's `updatedAt` without agent progress. Provider readiness and successful CLI version probes do not establish that an existing query or tool executor is alive. A Claude `has no live query` error with a running orchestration record establishes a stale runtime/query mismatch; do not keep sending nudges or assume a long inference.

Resolve log routing through `systemctl --user show t3code.service -p StandardOutput -p StandardError` and `/proc/<server-pid>/fd/{1,2}`. File-appended service output can leave the journal empty. Inspect narrow sanitized error blocks and the exact thread's `~/.t3/userdata/logs/provider/events.<sanitized-thread>.log`; never dump boot logs containing pairing credentials or entire provider payloads. Codex native rollouts can reveal a tool invocation that never returned even when T3's timeline only shows commentary. Its `logs_2.sqlite` may provide startup/tool errors; use SQLite read-only mode and narrowly filter WARN/ERROR bodies rather than matching `thread_spawn`, which appears in ordinary tracing prefixes.

Inspect `pids.current`, `pids.max`, and `pids.events` at EVERY cgroup ancestor of the provider process. A generous provider scope or service `TasksMax` does not override a smaller `app-t3code.slice` ancestor. Kernel pids accounting includes OS threads, not just processes. Enumerate the exact scope's `cgroup.procs`, group `/proc/<pid>/status` thread counts and process parents, and distinguish accumulated idle Node REPL/CUA tool runtimes from active work. A nonzero historical `pids.events max` proves prior admission failures, not the exact cause or time of every current stall. Preserve separate live project services and checkouts; diagnosis alone does not authorize provider kills, limit changes, server restarts or replaying operations with uncertain outcomes.

For scheduled fresh-session workloads, inspect the exact task's `freshSession` mode and interval, then classify the shared app-server's open rollout file descriptors by session metadata and first task prompt. Old rollouts still held open across many completed shifts, together with per-session MCP/REPL workers, distinguish superseded-session retention from ordinary concurrent work. Fresh context is a valid workflow choice; do not blame the schedule or silently switch it to cumulative context. A temporary session-reuse mitigation changes semantics and needs approval.

Check upstream fixes against their actual implementation and released ancestry. T3 PR 33767 adds `-c thread_unload_delay_secs=0` to its Codex launch and handles resume during asynchronous close; it removes Codex's extra delay AFTER unsubscribe, not missing unsubscribe of superseded fresh sessions. Do not claim that this fix alone explains or cures sessions retained for days. Verify post-update that old native sessions and their MCP PIDs actually close across fresh-session turnover. Keep related hung-session/retry fixes distinct from this teardown condition.

For an authorized fresh-to-persistent schedule change, update the existing task with `freshSession=false`, retaining its bound thread, interval, prompt and selected model. Pause only that schedule during maintenance and restore its prior enabled state afterward. Read back the API result AND `scheduled_tasks.thread_mode` (`continue`): older builds can ignore the requested fresh-session toggle, so an accepted call is not proof it changed. Verify two small no-action follow-up turns reuse the same active provider-thread/native-thread ID and preserve conversational acknowledgment. Persistent context means continuation of the same conversation, not pinning its worker process forever; idle unload followed by resume is healthy. Report the returned next-run timestamp because re-enabling an interval schedule can reset its cadence. When an operator has explicitly chosen persistent context for a scheduled agent, do not restore fresh-session scheduling for it without a new request.

## Non-disruptive refresh

Prefer the ordinary Providers settings refresh or an already authorized authenticated application RPC. Inspect the running build's RPC contract before invoking it. A known installed contract:

- WebSocket: `ws://127.0.0.1:3773/ws?orchestrationProtocol=2`.
- Bearer authentication in the Authorization header, never URL or command arguments.
- Request JSON: `{"_tag":"Request","id":"1","tag":"server.refreshProviders","payload":{"instanceId":"codex","fresh":true},"headers":[]}`. Repeat only for requested affected instances such as `claudeAgent`.
- Response: match `_tag=Exit` and `requestId`, inspect `exit._tag=Success`, then the exact instance in `exit.value.providers`.
- Omitting `orchestrationProtocol=2` fails before auth with HTTP 426. Preserve HTTP status in sanitized error reporting; never treat an unclassified WebSocket failure as an auth verdict.
- `refreshModels` is a separate operation that can invalidate model caches and open discovery sessions. A health refresh generally does not need it. Do not update binaries/accounts or restart the server just to refresh readiness.

If the user-authorized diagnosis requires a temporary local verification session, use the supported `t3 auth session issue --scope orchestration:read --ttl '3 minutes' --label <diagnostic-label> --json` in a subprocess captured privately. Parse token/sessionId in memory, never print them or feed them to a browser. Revoke the exact session in `finally` with `t3 auth session revoke <sessionId>` and verify absence using `t3 auth session list --json`. Do not mint credentials merely to inventory, elevate beyond the current task, bypass a denied tool, or reuse an MCP OAuth token as a generic browser credential. Stop and request authorization if the required scope is denied.

After refreshing, read back exact target status/timestamps and call native `orchestrator_capabilities`: the requested instances should have current status and appropriate task flags. A healthy provider snapshot is not a successful model consultation; verify actual advisor tasks separately. Preserve existing lead runs/workers and remove temporary auth access. A recovered stale cache establishes the immediate blocker, not the cause of the historical startup timeout.

If the application checkout lacks `websockets`, run the temporary diagnostic with `uv run --offline --no-project --with websockets` when the dependency is cached; do not modify the application's dependencies just to refresh provider health. Import the WebSocket client before issuing the short-lived session, hold its token only in captured memory, revoke the exact issued session in `finally`, and verify its absence. On recovery, supersede the stale readiness premise in the active orchestration contract and notify its owner; do not restart or relaunch working native reviewer sessions merely to convert them to app-owned threads.
