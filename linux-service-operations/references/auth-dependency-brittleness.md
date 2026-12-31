# Auth dependency & boot-cascade brittleness audit

A read-only technique for finding cross-service boot-cascade risks from a shared auth provider. Use when auditing a fleet of services where one central service (auth, gateway, discovery) gates whether other services can start or serve traffic.

## When to use

- Services share a common auth/identity provider.
- You are trying to understand why a host reboot produces a long convergence tail or transient 503s.
- The auth provider is itself one of the services on the same host or LAN.

## Operating principles

1. **Distinguish auth provider from auth consumers.** The provider is the system other services call. Consumers may be layered (consumer-of-consumer).
2. **Never read or print .env secret values.** Inspect only variable names, patterns in `.env.example`, and how the variables are used in source code.
3. **Check the integration guide.** If the auth project ships a skill.md or integration doc, it likely specifies timeout, retry, and startup-ordering requirements that consumers must follow. The audit compares implementation against those requirements.
4. **Distinguish boot-time from request-time failure.** A missing AbortSignal on the request-time auth call damages reliability differently from a startup-gating scope-registration call, and both differ from a missing systemd ordering dependency.
5. **Cascade on reboot:** given the ordering evidence for each service, simulate what happens when all services start concurrently after a host power-off.

## Audit workflow

### 1. Identify the auth provider

- Scan service dirs for the auth service itself (commonly named `auth-service`, `central-auth`, or similar).
- Read its `.env.example` for port, host, and URL shape.
- Read its deploy/ systemd units.

### 2. Identify all consumers

Grep across all service directories for the auth service's URL variable name, e.g.:

```bash
# Variable name
rg -r '' 'CENTRAL_AUTH_URL' <services-dir>/

# Literal hostname if documented
rg -ri 'auth-api' <services-dir>/

# Auth endpoints
rg -r '' '/auth/verify' <services-dir>/
rg -r '' 'scopes/register' <services-dir>/

# Scope registration patterns
rg -r '' 'registerScope|register_scope|scopeRegist' <services-dir>/
```

Also grep for generic auth patterns that might reference the auth provider indirectly:

```bash
rg -r '' 'AUTH_URL|AUTH_HOST|auth_url|auth_host' <services-dir>/
```

Skip results in `.git/`, `node_modules/`, `__pycache__/`, and credential/cache `.env` files.

### 3. For each consumer, inspect:

#### 3a. Auth HTTP call timeouts

Look for `fetch(...)` or `httpx.Client()` or `requests.post()` calls that target the auth provider's verify endpoint. Check whether the call has:

- **AbortSignal** (JS/TS) — `new AbortController()`, `signal: controller.signal` paired with a `setTimeout` cancellation.
- **timeout=** (Python httpx/requests) — a numeric timeout parameter.
- **timeout** or **read_timeout** in the HTTP client constructor.

If missing, the auth call can hang indefinitely, pinning a request worker / asyncio task / uvicorn worker.

#### 3b. Startup gating

Find where the consumer calls `scopes/register` (or similar startup registration). Classify as:

- **Blocking startup** — registration is in a framework `onReady`, `lifespan`, or `startup` event, or in `main()` before `listen()`. The server will not accept traffic until the call succeeds. If the auth provider is also rebooting, this creates a deadlock window.
- **Background convergence** — registration runs in a separate task/thread with retry+backoff, never blocks `listen()`. This is the resilient pattern.

Read the auth project's integration guide for its recommended pattern (usually background convergence with exponential backoff). Compare.

#### 3c. URL hairpin

Inspect where `CENTRAL_AUTH_URL` (or equivalent) is used. Check whether it points to:

- A public HTTPS hostname (e.g. `https://auth-api.example.com`) — creates TLS + DNS + hairpin overhead.
- An internal LAN URL (e.g. `http://localhost:3100` or `http://auth.internal:8080`) — faster, fewer failure modes.
- The integration guide likely recommends internal URLs. Compare.

Note: the value is in the runtime `.env`, not in `.env.example`. The `.env.example` may not have the variable at all (it was added later), which is itself a finding — the env var is undocumented.

#### 3d. Systemd ordering — consumer side

Look for a consumer's systemd unit file and first identify whether it runs in the **system** or **user** manager. Dependency graphs do not cross managers normally: a user unit cannot express a reliable ordinary `Requires=`/`After=` relationship on a system unit. Across that boundary, application-level readiness checks and retries are the primary recovery mechanism.

When provider and consumer share the same manager, check:

- **After=network-online.target** — useful ordering, but not proof that DNS, a reverse proxy, or Auth itself is ready.
- **After=auth-api.service** (or equivalent) — orders startup but still does not wait for application readiness unless the provider uses a readiness-aware unit type or notification mechanism.
- **Wants= vs Requires=** — `Wants` is soft; `Requires` is hard. Choose based on whether the consumer can provide degraded service.
- If the consumer has **no systemd unit in the repo at all**, it may not be supervised — notable but not a brittleness finding per se.

### 4. For the auth provider itself

Inspect its systemd unit:

- **After=network-online.target** — does it have it? If only `After=network.target`, the auth provider itself may start before DNS/routing is ready.
- **After=postgresql.service** (or db) — if it needs a database, does it declare the dependency?
- **Restart policy** — `on-failure` with low `RestartSec` can compound the cascade.

### 5. Cascade analysis

Given the evidence, simulate concurrent boot:

1. System boots, `network.target` reached.
2. `auth-api.service` starts (if After=network.target only). It needs to run DB migrations, connect to Postgres, start listening.
3. `example-consumer` starts concurrently (no After=auth-api.service). It binds port, fires `onReady` → calls `scopes/register` against auth service that may not be ready yet.
4. If scope registration fails (no retry, no background convergence), the consumer process exits with an error.
5. Restart policy fires → consumer tries again → same failure → repeat until auth is healthy.
6. Once auth is healthy, consumer scope registration succeeds → consumes auth's startup time + its own restart delay before it becomes useful.

Document what actually converges vs what deadlocks.

## Common findings and severity

| Finding | Severity | Description |
|---------|----------|-------------|
| Missing AbortSignal/timeout on auth verify | 🔴 Critical | Every authed request can hang indefinitely, pinning a worker thread. Ignores the integration guide's explicit requirement. |
| Startup blocks on scope registration | 🔴 Critical | Service never accepts traffic until auth responds. Creates a deadlock window on coordinated restart. |
| Public URL instead of internal LAN | 🟡 High | TLS + DNS + hairpin overhead; more failure modes; violates integration guide recommendation. |
| Auth provider uses `network.target` not `network-online.target` | 🟡 High | Auth service itself may start before DNS/routing settles, causing cascading failures in consumers. |
| Consumer has no `After=auth.service` dependency | 🟡 Medium | Concurrent start race on reboot — usually harmless once retry converges, but delays time-to-green. |
| Auth env var missing from `.env.example` | 🟢 Low | Poor discoverability; operationally minor. |

## Pitfalls

- **Do not assume `.env.example` is current.** The auth URL variable may have been added to code but never documented in the example.
- **Do not call AbortSignal missing "close enough" just because there's a try/catch that returns 503.** The try/catch handles the *response*, but without a timeout the request hangs before it ever gets a response.
- **Do not confuse Fastify `onReady` semantics.** Fastify binds the port before running `onReady` hooks, but *delays accepting connections* until all hooks resolve. The port is open but the server is not serving. From an external health-check perspective, this is indistinguishable from a startup hang.
- **Distinguish the auth provider's own integration docs from what consumers actually implement.** The gap *is the finding*.
- **Some centralized auth `/auth/verify` endpoints always return HTTP 200** — check the `authorized` boolean, never the status code. Where this is an explicit design choice, consumers must not treat a response code check as authorization.
