# Centralized authentication boot resilience

Use this pattern when several services depend on one authentication/authorization service and the host fleet may restart together after an outage.

## Failure pattern

A consumer can enter a restart storm even with `After=network-online.target`:

1. the network interface receives an address;
2. the Auth process, database, DNS, reverse proxy, or public route is still unavailable;
3. the consumer performs mandatory scope registration in a startup hook;
4. an unbounded request exceeds the framework's hook timeout;
5. systemd repeatedly restarts the consumer until its start limit is exhausted.

`network-online.target` does not prove application-level readiness. A running Auth process also does not prove its database or migrations are ready.

## Recommended contract

### Authentication service

- Expose unauthenticated `GET /health` for process liveness.
- Expose unauthenticated `GET /ready` that performs a lightweight dependency check, especially a database query.
- Bound the readiness dependency check itself. A `SELECT 1` without a connection/query deadline can turn `/ready` into a hanging endpoint during the exact database outage it is meant to report.
- Return a stable non-secret `503` response while dependencies are unavailable.
- Order its systemd unit after the actual database service and `network-online.target` when they share a host.
- Keep restart limits so a persistent defect cannot spin forever.

### Consumer services

- Put an explicit deadline on every Auth request, including response-body parsing. Keep timeout cleanup in `finally` so success, non-2xx bodies, malformed JSON, and aborts all share the same deadline.
- Fail closed on request-time credential verification failures and return a stable `503` to callers.
- Preserve Auth's deny contract: denied responses often contain only `{ authorized: false, reason }`. Check the deny branch before requiring resolved client/organization identity; validate identity fields only for authorized responses.
- Treat idempotent scope registration as control-plane reconciliation, not a reason to crash-loop the whole service.
- Run registration in a cancellable background retry loop with exponential backoff and jitter. Production convergence should not silently stop after a small finite default; retry indefinitely with a cap on delay, or schedule periodic reconciliation after an exhausted burst.
- Keep liveness available while registration is pending; report not-ready until registration succeeds.
- Do not let readiness become permanently green merely because registration once succeeded. If the service cannot serve protected requests without live Auth, make readiness perform a short bounded Auth `/ready` probe (or maintain equivalent continuously refreshed dependency state) so a later Auth outage changes consumer readiness to `503`.
- Cancel retry timers and in-flight requests during graceful shutdown, retain the background task handle, and await it. For injected/test HTTP clients that may ignore `AbortSignal`, race the request against an abort promise so shutdown cannot hang.
- Keep retry sleep abort listeners leak-free: remove listeners both on timer completion and cancellation, and handle abort rejection without producing an unhandled task rejection.
- Use loopback or an internal/LAN hostname for same-host/LAN traffic; avoid hairpinning through public DNS and reverse proxies during boot.

### Tests that catch semantic regressions

Include deterministic coverage for:

- an explicit deny response with no client identity remains `403`, not dependency `503`;
- non-2xx, unreachable, timeout, malformed JSON/shape, and slow response-body cases fail closed;
- registration success changes readiness to 200, later Auth loss changes it back to 503, and recovery returns it to 200 without changing the consumer PID or restart counter;
- closing the framework cancels and settles a pending registration task, including when an injected HTTP client ignores its signal;
- readiness/liveness tests inject dependency checkers and set required environment before dynamic imports when route modules initialize database clients at module load.

## Systemd boundary

System and user service managers are separate dependency graphs. A user unit cannot reliably express a normal `Requires=` relationship on a system unit. Prefer application-level readiness and retry logic across that boundary. Systemd ordering remains useful when both units are managed by the same manager.

Keep deploy/source unit files and live installed units in parity. Back up live units before replacement, run `systemd-analyze verify`, install and reload the correct manager, then read back effective properties. If privilege escalation fails, report the source-file improvement separately from live deployment; never claim the hardening is active.

## Review and documentation validation

- In TypeScript, `process.env.NAME!` is only a compile-time non-null assertion; it does not throw at import time. Missing configuration may still produce a bad request URL later, so read/validate it lazily and return a controlled dependency `503`, but do not misdiagnose the assertion itself as a boot crash.
- Secret-redacting file tools may display valid code such as bearer-header templates or secret variable names as `***`. Do not patch from a redacted rendering. Validate known-safe invariants programmatically and syntax-check fenced TypeScript examples before declaring documentation corrupted.

## Monitoring and verification

A watchdog should test readiness, not only `systemctl is-active`. Suppress duplicate alerts and emit only transitions.

Verify the real lifecycle:

1. start Auth and the consumer normally;
2. confirm both liveness and readiness are healthy;
3. stop Auth while leaving the consumer running;
4. confirm consumer liveness remains `200` and readiness becomes `503`;
5. start Auth again;
6. confirm the consumer becomes ready without being restarted;
7. inspect restart counters and temporary browser/runtime storage if applicable.

This controlled outage test is stronger evidence than mocked retry tests alone.