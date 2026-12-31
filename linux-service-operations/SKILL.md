---
name: linux-service-operations
description: Use when operating Linux services and LAN dashboards.
version: 1.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [linux, systemd, services, dashboards, operations]
    related_skills: [practical-shipping, storage-audit, linux-desktop-setup]
---

# Linux Service Operations

## When to use

Use this skill when the user asks to:

- inventory or audit services running on a Linux host;
- map ports to systemd units, containers, or processes;
- diagnose failed units, timer jobs, restart loops, or boot behavior;
- standardize a mixed fleet of user units, system units, and Docker Compose stacks;
- create a canonical service registry, health dashboard, or operational plan;
- review network exposure, health checks, resource limits, or systemd hardening;
- audit a Proxmox/Linux host fleet for resource activity, storage headroom, and thermals;
- evaluate or deploy fleet package-update management and software dependency/SBOM tracking.

This skill is for the **service fleet as a class**, not one particular application. For storage-heavy root-cause work, also load `storage-audit`. For a specific application's implementation bug, also load the relevant software-development skill.

## Operating principles

1. **Audit before changing anything.** Inventory and probe read-only first. Do not restart, disable, move, or rewrite units during an audit unless explicitly requested.
2. **Separate application services from host infrastructure.** Present custom apps, timer workers, containers, and standard OS daemons in distinct sections.
3. **Inspect both system and user managers.** A host may have more production workloads under `systemctl --user` than under system systemd.
4. **Treat containers as supervised services.** Docker restart policies can bring Compose projects back at boot even when no dedicated Compose systemd unit exists.
5. **Map listeners to owners and intent.** A listening port alone is not an application inventory.
6. **Verify health at multiple levels.** `active` means a process is running; it does not prove the application is useful. A TCP-connect health check proves listener liveness, not protocol initialization, tool dispatch or upstream access; label its scope and exercise a real application operation separately. Conversely, HTTP 404 at `/` proves the server responded and is not by itself unhealthy.
7. **State privilege limitations precisely.** If sudo is unavailable, distinguish observed facts from items requiring elevated runtime inspection.
8. **Produce evidence and an actionable delivery.** Keep sanitized, registry-shaped evidence and a prioritized remediation plan. For fleet audits, deliver the findings directly in chat, grouped by Proxmox node and its active guests, then standalone machines; do not require opening a Markdown file or web dashboard. Lead each group with current failures and meaningful risks, followed by verified healthy services and access limitations. Keep artifacts supplementary and avoid repeating earlier group reports in the final closeout.
9. **Treat recurring automation as a separate side effect.** Authorization to remediate a service does not automatically authorize creating a cron job, timer, or recurring alert. Before creating one, explicitly disclose the schedule, monitored conditions, delivery destination, and whether it invokes an LLM/inference or is a deterministic script. Obtain approval unless the user explicitly requested recurring monitoring. Prefer script-only watchdogs for deterministic checks, and route alerts to the user's designated operations/home channel rather than personal DMs unless requested.
10. **Treat deployment plans as hypotheses against live upstream.** Before applying a Compose plan, inspect the current service graph, profiles, build-vs-image behavior, environment propagation, health routes, package/runtime requirements, and initialization scripts. Render and validate effective configuration, then preflight the final runtime image and exact entrypoint under the intended UID/GID, working directory, read-only filesystem, mounts, environment and resource limits. Passing tests as root in a builder stage does not prove the final non-root artifact can import or start. Keep automatic restarts disabled during this bounded startup check; enable the persistent supervisor only after it passes. Prove a real backend operation before adding proxy traffic or DNS.
11. **Bind Docker builds to the intended local base.** A bare `FROM sha256:<image-ID>` can be interpreted by BuildKit as a registry repository rather than the existing local image. Inspect the exact accepted local ID, apply a task-owned local tag only after checking any existing tag, verify its ID, and build from that tag with pulling disabled. Preserve failed build evidence and independently check the resulting installed runtime members; do not switch to an unverified registry image to make the build pass. When checking credential isolation, compare actual secret bytes against environment values without printing them; a generic name test such as `KEY=` can falsely flag inherited public `GPG_KEY` metadata.
12. **Use a dedicated database fallback when sudo is unavailable.** If the application needs PostgreSQL, the host account cannot provision roles in the system cluster, and Docker access is available, use a dedicated loopback-published PostgreSQL container with a persistent named volume, generated credentials in a mode-0600 env file outside the repository, and a restart policy. Never repurpose an unrelated application's database container. Wait for `pg_isready`, apply migrations, run a real database integration test, and record the volume/backup obligation before enabling the application service.

## Repair an actively used service: prepare, accept, then promote

1. **Freeze the current boundary.** When the operator requests a prepared fix while production is in use, keep live source, configuration and services read-only; implement in an isolated, manifested checkout. Do not turn an investigation or a missing route into permission to restart the application.
2. **Record what must survive.** Capture affected and protected units with `systemctl --user show <unit> -p MainPID -p ExecMainStartTimestamp -p NRestarts -p InvocationID`, deployed source hashes and narrowly selected effective configuration. Separate the consumer, backend and UI so an adapter repair does not restart an unrelated gateway/dashboard.
3. **Accept a frozen candidate.** Follow `practical-shipping` and the delegation workflow: reconcile terminal writers/reviewers, inspect the final delta, independently exercise the affected operation and verify the deployable artifact against its source manifest. Keep preparation evidence distinct from production proof.
4. **Apply later authorization without reopening it.** If the operator subsequently permits cutover once ready, replace the preparation-only restriction in the durable contract/tracker, steer any active lead and verify acknowledgment. Keep technical acceptance and rollback gates, but do not ask again for already-granted timing permission. Treat a clarification about one component's numeric limits as applying to those fields, not as cancellation of a separately authorized rollout. Track proxy and backend permissions independently; preserve the backend for a genuinely proxy-only request, but resume an already-authorized backend rollout once its prerequisite is verified. Dispatch the deployment phase after acceptance rather than leaving an approved repair parked behind a stale brief.
5. **Stage before switching.** Verify current topology and runtime, preserve exact rollback bytes, then stage only the accepted source/config allowlist. Establish replacement backend readiness before moving consumer traffic. Inspect graceful-shutdown behavior and stop timeouts before restarting the affected service; preserve ledgers and uncertain in-flight actions rather than replaying them. Leave protected units running.
6. **Read back the actual deployment.** Verify the running container's immutable image digest against the accepted artifact, exact remote runtime-member hashes, unrelated configuration equality, intended authenticated or anonymous consumer behavior, denial cases and protected PID/start/restart invariants. Report running, updated and burst-compatible as separate findings: a healthy old container is not an updated backend, and sequential success is not burst acceptance. Report an unexercised cloud/client surface separately from local SDK success. Roll back only task-owned changes if the production acceptance check fails.

## Browser-automation vulnerability assessments

For Playwright, browser MCP, and Firecrawl CVE checks, use `references/browser-automation-cve-triage.md`: it separates package advisories from application-wrapper bugs, resolves live container/source drift, and verifies authentication without running a production exploit.

## Fresh kernel vulnerability disclosures

For newly public CVE/ZDI reports, use `references/kernel-disclosure-triage.md`: resolve exact reports and newer maintainer replies, distinguish available updates from verified fixes, map kernel/service/namespace prerequisites, and keep fleet probes read-only. It also covers lore Anubis mirror fallbacks and KSMBD/Samba, NVMe target/device, and host/guest distinctions.

## Fleet patching and software dependency tracking

1. Separate hypervisor updates, guest OS packages, application libraries, and deployed container images before selecting tools; these are different inventories and update mechanisms. Treat OWASP Dependency-Track as SBOM-based component/risk tracking, not a package-update executor, and distinguish software-library dependencies from service-to-service dependencies.
2. Verify each advertised integration against released documentation and implementation. Distinguish hosting a tool in Proxmox, enrolling LXCs through `pct`, discovering QEMU guests, and coordinating cluster maintenance; none proves the others. Compare the stable release with the default branch before promising a feature.
3. Keep Proxmox host patching in a separate approval group. Check the tool's exact APT transaction against current Proxmox guidance (`apt full-upgrade`, not an ordinary `apt upgrade`); gate maintenance on quorum, capacity, recovery evidence, and reboot authorization rather than enabling blanket fleet updates.
4. Pilot an approved transaction on one noncritical guest and verify post-update application health before expanding. Pilot SBOM collection separately and verify actual library coverage and deployed-version identity; a hypervisor scan does not cover guest applications.
5. **Keep guests on their original hosts during maintenance.** By default, retain both VM and LXC placement, including witness containers; migration is not an upgrade requirement. When downtime is acceptable, prefer one orderly reboot per host and restoration of the original running/stopped roster. Require separate explicit approval for temporary or retained migration rather than introducing it to pursue zero downtime.
6. **Reuse adequate existing recovery copies before making new ones.** Check off-node backup coverage, age, integrity evidence and recovery limitations first. Prefer single adequate backups over redundant full archives or unrequested restore drills. Create only the missing recovery material needed for the agreed risk scope; distinguish recorded validation, a fresh checksum, archive validation and a tested restore.

For trust-store incidents and certificate-authority distrust, load `references/trust-store-security-audits.md`: it covers independent OS/runtime/container/JVM/installer trust paths, fingerprint and rejection tests, custom Caddy binary provenance, and safe maintenance gates.

Use the fleet patching and SBOM selection procedure in `references/service-audit-playbook.md` for candidate tools, upstream inspection commands, and coverage checks. Research establishes candidates, not deployment success. For a deployed PatchMon + Trivy + Dependency-Track pilot, load `references/fleet-security-pilot.md` for v5 configuration, inventory-only containment, APT failure handling, scanner storage/UID pitfalls, verified SBOM imports, and distinct acceptance gates.

For explicitly approved new Proxmox cloud-image guests, load `references/proxmox-cloud-guest-provisioning.md`: it covers image digest pinning, host-key attestation, cloud-init package/readiness failures, Docker API compatibility, DHCP discovery and protected-host verification.

For authorized disconnect-safe Proxmox node patching/reboots, load `references/proxmox-rolling-maintenance.md` for worker gates, authoritative guest-state checks, one-time kernel testing, console recovery and final acceptance. For major-version assessments, load `references/proxmox-major-upgrade-readiness.md` to separate lifecycle support, real Ceph data use, bootloader migration prerequisites and informational checks from destructive cleanup or upgrade authorization.

## LAN-only homelab dashboards

1. **Freeze the product and exposure scope before implementation.** For a home dashboard, keep todos/calendar and lighting alongside an automatically populated homelab inventory and a thorough, searchable service directory. Treat LAN-only as an enforced network boundary: use the intended LAN bind and source restrictions, check existing proxy/tunnel paths, and create no public route or port forward. A LAN bind alone does not prevent exposure through another proxy.
2. **Build an explicit VM/IP/service/port map.** Use the Proxmox API for node/VM/LXC identity, placement, status and storage; combine Docker metadata, system/user systemd inventories and sanitized reverse-proxy routes for guest applications. Make the dashboard navigable as node -> VM/LXC -> IP address -> service -> listening address/port and TCP/UDP protocol -> usable URL where applicable, with standalone hosts alongside the virtualized fleet. Distinguish host-published ports from container-internal ports, loopback-only listeners from LAN listeners, and proxy URLs from upstream endpoints. Retain curated names, notes and preferred links rather than expecting Proxmox or a port number to identify every service. Include stopped guests without starting them; label retained addresses as last-known and keep active-service health distinct from inventory membership. Prioritize user processes, custom application units and containers in the default service view; retain OS units and raw technical evidence behind explicit filters rather than presenting every daemon as an application.
3. **Resolve version and permission dependencies before freezing the adapter.** Inspect installed versions, current official release/lifecycle guidance and the exact endpoint ACLs. Respect an upgrade-first request, but keep hypervisor remediation, guest downtime and reboots separately authorized from dashboard deployment. Do not make an upgrade a universal prerequisite when the required read-only API already works.
4. **Make automatic updates honest.** Collect deterministically with bounded timeouts and explicit refresh intervals; keep collection timestamps, provenance and stale/unavailable states. Verify browser polling, backend refresh and producer publication separately by observing destination timestamps advance; a configured timer alone does not prove periodic updates. Preserve original evidence times when a refresh fails, distinguish mixed current/last-known coverage from wholly stale data, and bound retained history so ephemeral port/process churn cannot exhaust snapshot limits. Distinguish allocated disk capacity, host storage consumption and guest filesystem free space; distinguish configured, observed and last-known IP addresses. Never replace missing measurements with zero or turn every open port into a confirmed application link. Keep monitoring credentials server-side with minimum endpoint-specific privileges.
5. **Preserve productivity sources when adding controls.** Inspect the real todo API and calendar/course-linking convention before wiring completion; source identifiers may be encoded in descriptions rather than dedicated API fields. Change only the completion field when marking a task done or reopening it, preserving due dates and source links. Keep ordinary calendar-event done markers dashboard-local instead of editing or deleting upstream events. Reuse existing services rather than replacing them to simplify the dashboard.
6. **Preserve lighting automation as the source of truth.** Read the actual script and timer definitions before exposing schedule edits. Show enabled state, timezone, on/off times, colors and next transition; make manual override duration and return-to-schedule explicit. Do not create a competing scheduler or treat a controller acknowledgment as visual confirmation. Use `linux-desktop-setup` for OpenRGB discovery and verification.
7. **Defer only the blocked acceptance step.** If the user cannot physically confirm one device, record that narrow dependency in the project checkpoint and continue authorized inventory, integrations and other independent work. Being away is neither approval for a pending installation or hardware test nor a reason to pause the whole dashboard. Keep unverified device controls clearly disabled or labeled pending.
8. **Accept behavior, not a plausible overview.** Read the actual health endpoint and response contract before encoding a deployment/rollback guard; a guessed JSON field can roll back a healthy application. Reconcile displayed guests and storage against the current API roster, compare service links with their actual routes, exercise refresh failure/recovery and verify the LAN access boundary. Test completion/undo only with a clearly tagged disposable task, read back the exact task after each mutation, and verify its cleanup. Verify client-network and Host restrictions plus cross-origin mutation rejection; a LAN bind alone is not a browser-origin defense. Report separately source implementation, deployed runtime, live verification and remaining physical or operational gates.

9. **Promote accepted static UI without rebuilding the backend.** When the user selects a tested redesign as the main dashboard, update the canonical project contract to supersede comparison-only boundaries and integrate it into the existing implementation, rather than maintaining a parallel product. Inspect actual static serving behavior and deployment/source drift first. If only runtime-read HTML/CSS/JS changes, verify the accepted source and live-data rendering with read-only interactions, stage an exact hash-checked asset allowlist, preserve a rollback copy and use a same-filesystem atomic directory exchange where supported. Check the filesystem/platform primitive before switching; do not add a service restart, credentials/state migration or unrelated remediation unnecessarily. Read back served asset hashes, backend identity, PID/restart count, health and actual desktop/phone views; retain distinct backend/UI revision markers for a partial deployment. Verify rollback hashes without toggling production merely as a test. For remote `uv` commands, discover the noninteractive absolute binary path and pass both interpreter selection and the command explicitly: `<uv> run --no-project --python <python-path> python -c <code>`. Resolve startup errors from captured stderr before retrying; reconcile ambiguous deployment outcomes first.

10. **Separate privileged configuration validation from applying changes.** For the dashboard, offer an editable draft, diff, explicit Validate action and separately confirmed Apply action; invalidate validation when the draft changes. Interpret applying configuration separately from upgrading a service binary. Resolve the actual executable and reload mechanism from the effective unit and running process before querying versions, hashing binaries or preparing commands; a stock executable on PATH can have a different version and module set. Use the verified custom executable for adaptation, validation and reload, preserving its bytes and unrelated routes. Protect management reads and writes with the agreed access gate as well as LAN/Host/Origin/CSRF checks; treat a selected passcode as a string so leading zeros survive, store only a salted hash and bound unlock attempts and sessions. Keep privileged credentials out of the frontend and repository. Caddy validation provisions modules, so validate candidate configs as the service user inside a verified sandbox, never as unrestricted root. Prove apply/rollback on disposable instances and respect a no-live-apply boundary during development. Test the exact helper policy against the unchanged live baseline before enabling its bridge: an earlier sandbox-only validation does not prove policy compatibility. If existing directives or comments are rejected, keep controls disabled and report the blocker; never silently strip, redact or weaken the live configuration to make acceptance pass.

For Caddy configuration cutovers:

- Discover the admin listener from the adapted live configuration before choosing the readback transport; a working CLI reload can use a Unix socket even when TCP port 2019 is closed. Read back the active configuration through that exact listener rather than rolling back a healthy change because a guessed admin URL failed.
- Preserve an append-only change's original Caddyfile bytes as an exact prefix, then compare adapted routes semantically. The adapter regenerates `groupN` labels and automatically hides the input config filename in existing `file_server` handlers. Account only for bijective generated-group renaming and that known staged filename, preserve existing route ordering and group relationships, and verify the effective configuration loaded from the production path. Do not strip real directive changes to satisfy a guard.
- Reconcile source, active configuration and rollback bytes after a failed cutover before retrying. Reuse an existing backup only when it exactly matches the required preimage; preserve unrelated routes, the custom executable and the protected process identity.

See the Proxmox dashboard discovery and API-access recipe in `references/service-audit-playbook.md`; use `references/proxmox-major-upgrade-readiness.md` only when an upgrade assessment is needed. For ordered deployment acceptance, resuming accepted container rollouts after rollback, bounded periodic service evidence, safe probes and the Caddy validation sandbox/management gates, load `references/home-dashboard-deployment.md`.

## Retire a Compose application

1. Resolve the live project label, exact Compose path, effective service set, network attachments and all bind/named/anonymous volumes before removing anything. Check for external containers sharing its network or mounts, application endpoints referenced by other containers, system/user units, cron and relevant proxy routes. Treat commented example URLs as comments, not active dependencies.
2. Interpret a general application-removal request as permission to remove its dedicated runtime, not automatically to purge unique databases, credentials or authored source. State the preservation boundary and retain persistent data unless destructive data removal is explicitly in scope; do not repeatedly ask for permission to remove already-authorized containers.
3. Save a private retirement receipt with exact owned-container inspect records, retained volume names and protected-container ID/image/start/restart identities. Existing retained data is not a new backup, and no redundant full archive is needed merely to remove containers.
4. Use the exact Compose project and service ownership. For runtime-only retirement, run `docker compose -f <verified-file> down --timeout 30` without `--volumes`, `--rmi`, `--remove-orphans` or broad Docker pruning. Preserve shared helpers; a dependency bundled in the same project is removable only after checking its other consumers.
5. Read back the absence of every owned container and network, retained-volume presence, released listeners and unchanged protected containers. Exercise a real operation through the protected consumer, not just its health endpoint. Report runtime removal separately from retained source, data, configuration and images.

## Full audit workflow

### 1. Establish host and capacity context

Collect hostname, OS, boot time, addresses, memory, filesystems, inode usage, and user lingering. Capacity matters because disk or memory failures can masquerade as application instability.

Check at minimum:

- `hostnamectl`, `hostname -I`, `uptime`;
- `free -h`;
- `df -h / /tmp` and `df -i / /tmp`;
- `loginctl show-user <user> --property=Linger --property=State --property=Sessions`.

If user services are expected at boot, verify `Linger=yes` rather than assuming an interactive login starts them.

#### Resource and thermal audit variant for Proxmox fleets

1. Establish the live scope first with `pvesh get /cluster/status --output-format json` and `pvesh get /cluster/resources --output-format json`; retain running QEMU/LXC guests, deduplicate by type and VMID, and calculate coverage counts programmatically. Exclude stopped guests unless requested, and do not wake them for discovery. Then collect per-node `qm list`, `pct list`, `pvesm status`, `lvs -a -o lv_name,lv_size,data_percent,metadata_percent`, and `df -hT`. Verify guest addresses with `qm guest cmd VMID network-get-interfaces` or `pct exec VMID -- hostname -I`; do not trust display names or equate VMIDs with IP suffixes. Use the identity/access fallback and cluster resilience checks in `references/service-audit-playbook.md`. Read-only SSH is sufficient; do not change services or install sensors during an audit.
2. Capture live `uptime`, `free -h`, `vmstat 1 3`, `/proc/pressure/memory`, and top processes (`ps -eo pid,comm,%cpu,%mem,rss --sort=-%cpu`); correlate hot host KVM PIDs with VMIDs and inspect the guest's processes and both system/user `systemctl` managers before attributing sustained load. An enabled user miner or other compute service may be deliberate; report its owner, resource cost, and thermal effect without stopping it or calling it malicious solely from its name.
3. Compare live samples with `pvesh get /nodes/NODE/rrddata --timeframe day --cf AVERAGE --output-format json`. Parse the JSON programmatically for a defined window and state that CPU maxima are maxima of averaged buckets, not instantaneous peaks. Distinguish configured guest RAM, host RSS, cached memory, `available` RAM, occupied swap, active `si/so`, and PSI. Verify the scope of LXC `/proc` measurements before attributing load, vmstat activity, or PSI to one container: these interfaces can expose host-wide counters. Use the container's cgroup `cpu.stat`, `memory.current`, `memory.events`, `memory.pressure`, and `io.pressure` for guest-specific attribution where available.
4. Read `sensors` for CPU/GPU/NVMe/DIMM/fans, or `/sys/class/hwmon/hwmon*/temp*_input` and `/sys/class/thermal/thermal_zone*/temp` if a formatter is unavailable. Compare measured CPU package temperature with reported high/critical limits and `/sys/devices/system/cpu/cpu*/thermal_throttle/*`; a DIMM sensor whose high/critical limits are zero may display a spurious alarm. Temperatures are spot measurements unless historical logging exists.
5. For each block device, map `lsblk` to storage and guest disks, then inspect `smartctl -H/-A` for temperature, power-on hours, wear, and bad/pending sectors. A passing SMART result does not erase age/temperature risk. Compare the thin-pool's *physical* free space with the guest's `df` free space: thin provisioning can exhaust the pool before the guest filesystem, even when a separate bulk mount has space. Inspect discard and the guest's `fstrim.timer` before suggesting reclaim; a dry-run trim's reported bytes need not predict physical savings.
6. Read failed units, recent error-level journal entries, and kernel thermal/USB/I/O errors; count and time-bound recurring errors rather than quoting a few lines as an outage. Close with the few resource or thermal risks that change decisions, plus a short read-only report; leave cleanup, service stops, monitoring, and recurring alerts to separately authorized actions.

### 2. Inventory all supervisors

Inspect:

- running, enabled, and failed **system** services;
- running, enabled, and failed **user** services;
- system and user sockets;
- system and user timers, including the most recent result of each triggered oneshot;
- Docker containers, Compose projects, restart policies, and health status;
- Podman if installed;
- crontab and `at` jobs when applicable.

Do not equate `enabled` with `running`, or `active (exited)` with a live server.

For an upstream Docker Compose deployment, also render and inspect the effective configuration before launch: service list, images versus local builds, profiles, ports, restart policies, environment interpolation, and bind mounts. Compare that output with the current upstream Compose and self-host documentation rather than an older execution plan. If the application depends on an OpenAI-compatible LLM, test the exact capability it requires (tool use, JSON schema, vision, or embeddings); a successful generic chat response does not prove feature compatibility. See `references/self-hosted-firecrawl-compose.md` for a worked example.

### 3. Identify custom unit definitions

List custom unit files in:

- `/etc/systemd/system/`;
- `~/.config/systemd/user/`.

For each custom unit, collect only operationally relevant properties:

- description, state, enablement, fragment path;
- `ExecStart`, working directory, user/group;
- restart policy, delay, restart count, result, start timestamp;
- environment-file locations without reading or printing secret values;
- memory and CPU counters;
- dependencies and install target.

Run `systemd-analyze verify` against discovered custom units. This catches syntax and dependency mistakes without starting them.

### 4. Map listeners

Use `ss -lntupH`, then deduplicate IPv4/IPv6 and compress deliberately published ranges. Correlate ports with:

- process/PID information available to the current user;
- systemd `MainPID` and child processes;
- unit `ExecStart` arguments;
- Docker published-port declarations;
- known infrastructure such as PostgreSQL, Redis, SSH, CUPS, and mDNS.

If privileged socket ownership is hidden and sudo is unavailable, mark the owner as unverified rather than guessing. A likely identification may be stated separately as a hypothesis.

### 5. Probe application responsiveness safely

For web-looking ports, issue short-timeout GET or HEAD requests and record:

- connection success/failure;
- HTTP status;
- content type;
- redirects;
- known `/health`, `/healthz`, `/readyz`, `/docs`, or `/openapi.json` routes.

Interpret carefully:

- `404` at `/` still confirms an HTTP service answered;
- `401`/`403` may be a healthy authenticated service;
- connection reset may indicate a non-HTTP protocol, not a dead service;
- public OpenAPI documentation is an exposure finding, not automatically a vulnerability;
- never dump personal or secret-bearing response bodies merely to prove access. Headers and status are usually sufficient.

After the audit, re-check important services to confirm the read-only probes did not disturb them.

### 6. Audit failures and restart behavior

For a bounded cross-host failed-unit investigation, use `references/failed-unit-triage.md`: reconcile exact host/unit coverage, distinguish stale transient supervisors from real outages, diagnose headless portal activation and LXC TUN passthrough, and exercise feed parsers without database writes or false-empty normalization.

For failed units and anomalous restart counts:

1. inspect `Result`, `NRestarts`, and timestamps;
2. read the latest journal entries;
3. if the current tail is clean but the restart count is large, inspect the journal around the last transition or stable start time;
4. identify the underlying resource, dependency, packaging, permissions, or configuration cause;
5. verify whether the cause is still present.

A five-second `Restart=on-failure` delay can evade the default short start-limit window indefinitely. For persistent applications, explicitly consider:

```ini
[Unit]
StartLimitIntervalSec=300
StartLimitBurst=10

[Service]
Restart=on-failure
RestartSec=5s
```

Pair rate limiting with `OnFailure=` or an external alert. Otherwise, stopping a restart storm may leave a service silently down.

For services that launch Chromium, Puppeteer, Playwright, or another browser runtime, distinguish the **initial trigger** from the **storage/restart amplifier**. A startup dependency may fail only once, while missing browser cleanup leaves one profile per launch and an unrestricted restart policy multiplies it until ENOSPC. Correlate profile birth time with service start time and Chrome's `--user-data-dir`; modification time is weak because active profiles change continuously.

Repair browser-backed services at both layers:

- application: close pages in `finally`, call an idempotent browser-close function from framework shutdown, and await shutdown on SIGTERM/SIGINT;
- startup ordering: resolve failure-prone external dependencies before launching Chrome where practical;
- service containment: point `TMPDIR` at a service-specific `RuntimeDirectory=` so abnormal-exit leftovers disappear when the unit stops;
- monitoring: alert on stale global profiles, unexpected runtime profile count/size, disk thresholds, and service failure transitions.

See `references/browser-service-temp-storage.md` for diagnosis, safe cleanup, systemd configuration, compiled-entrypoint preflight, and real-browser verification.

### 7. Audit exposure and firewall posture

Classify each listener as:

- loopback only;
- host LAN address;
- all interfaces;
- container-internal only;
- explicitly public through a reverse proxy;
- game or non-HTTP protocol requiring direct exposure.

Pay special attention to:

- databases;
- model APIs that often lack native authentication;
- personal-data APIs;
- admin dashboards;
- development servers and API documentation;
- broad Docker port ranges.

For APIs whose OpenAPI schema declares bearer authentication, verify the **runtime gate** rather than trusting the schema. A global `USE_AUTH=false`-style setting can leave documented `security` requirements unenforced. Use one safe read-only endpoint without credentials to prove the effective policy; do not exercise mutating routes during a read-only audit. Report separately what the schema advertises, what configuration says, and what the probe proved.

When auditing secret-file modes, evaluate the entire access path before declaring a disclosure:

- file owner/group and mode;
- execute/traverse permissions on every parent directory;
- membership of the owning group;
- actual regular local accounts.

A mode-`664` secret beneath a mode-`700` directory is still poor defense-in-depth, but it is not automatically readable by every local user. Distinguish **currently exploitable access** from **permission hygiene that could become exposure after a future directory/group change**.

Do not infer firewall enforcement from `systemctl is-active ufw` alone. UFW can be active as a unit while its own configuration is disabled or empty. Check, as permissions allow:

- `ufw status verbose`;
- `/etc/ufw/ufw.conf`;
- UFW user rule files;
- runtime nftables/iptables rules;
- Docker's `DOCKER-USER` path, because Docker-published ports can bypass ordinary UFW input expectations.

When a reverse proxy is on another LAN host, loopback binding will break it. Prefer binding to the service host's LAN address plus a source-IP allowlist for the proxy, rather than blindly recommending `127.0.0.1`.

### 8. Audit unit hygiene and resilience

For fleets that share centralized authentication, do not treat `network-online.target` or an active Auth process as application readiness. Audit liveness/readiness endpoints, bounded client deadlines, fail-closed request verification, non-blocking idempotent registration retries, internal service URLs, manager boundaries, and controlled outage/recovery behavior. Use `references/auth-dependency-brittleness.md` for discovery and cascade analysis, then `references/centralized-auth-boot-resilience.md` for the implementation and verification contract.

Review whether persistent app units have:

- explicit network ordering;
- stable absolute executables rather than shell-dependent PATH lookup;
- production commands rather than Vite/tsx/watch-mode processes;
- complete production artifacts: after switching to a compiled entrypoint, verify templates, static files, migrations, schemas, and certificates are copied into the output before changing the live `ExecStart`;
- environment files with restrictive permissions rather than inline secret values;
- restart-storm limits and alerts;
- documented memory/CPU expectations;
- appropriate `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem`, `ProtectHome`, and capability restrictions;
- correct writable paths before hardening is enabled.

Do not blanket-enable `ProtectHome` for applications whose code or state lives under the user's home. Apply hardening incrementally and verify startup plus real workflows after every change.

### 9. Produce a canonical registry and plan

Recommend one source-of-truth registry rather than replacing systemd and Compose with a monolithic custom runtime. Each record should include:

- ID, description, owner, environment, and lifecycle status;
- supervisor type and unit/container/Compose identifiers;
- repository, working directory, and executable;
- bind address, port/protocol, public URL, and exposure class;
- health/readiness endpoints;
- dependencies;
- data, log, and backup paths;
- secret-file location, never secret values;
- restart policy, resource budget, and alert route.

A status collector can then read the registry, query systemd/Docker, execute declared health checks, track restart deltas, and alert on failures or resource thresholds.

## Report structure

Use this order so the user can act quickly:

1. scope and explicit statement that no changes were made;
2. executive summary with counts;
3. custom system services;
4. custom user services;
5. timer/oneshot jobs;
6. container projects;
7. infrastructure listeners;
8. current failures and anomalies;
9. exposure/security findings by priority;
10. capacity/logging;
11. recommended registry architecture;
12. P0/P1/P2 remediation plan;
13. audit limitations.

Use the structure above for durable evidence, but make the chat delivery self-contained. For multi-machine audits, send readable node/active-guest groups rather than a long supervisor-by-supervisor dump or a file link. Mark partial groups as partial, and finish with only the fleet-wide priorities and unresolved coverage gaps, not a replay of every group.

For an in-flight status question, refresh only the relevant task-owned runtime and exposure state, then answer promptly: accepted code/tests, observed deployment state, current concrete blocker, and whether proxy/DNS cutover occurred. Do not delay the status reply with another full suite or review round. Keep source acceptance, image build, successful production startup and public readiness distinct; do not call the observed fault the last blocker before remaining integrations have been exercised.

## Context-sensitive findings and service-state interpretation

- Separate **observed exposure** from **actionable risk**. Before prioritizing bind addresses, firewall state, or unauthenticated endpoints, establish the host's threat model: intended homelab/LAN exposure, upstream Proxmox or hypervisor filtering, reverse-proxy topology, network segmentation, and data sensitivity. Do not turn every generic hardening observation into a remediation requirement.
- Preserve services that the operator actively uses. A failed unit is not necessarily stale: confirm whether it provides required remote access, backup, monitoring, or recovery capabilities before recommending disablement.
- For third-party daemons with both an init/systemd wrapper and an application-level service manager, inspect both layers. An enabled systemd unit can coexist with an application reporting its internal daemons disabled, and a configured automatic boot mode does not prove the daemons are currently running. Record separately: systemd enablement, application start mode, application runtime status, process presence, and listener presence.
- For NoMachine specifically, `sudo /etc/NX/nxserver --startmode` reports boot policy, while `sudo /etc/NX/nxserver --status` reports current internal service state. Do not interpret `Automatic` from the former as proof that `nxserver`, `nxnode`, or `nxd` are running. If NoMachine is used, keep `nxserver.service` enabled and repair the internal state before changing the unit.
- Installed-system remnants should be classified by function, not merely by failed state. `casper-md5check.service` is a live-ISO checksum verifier and may safely be disabled when `/cdrom/md5sum.txt` is absent on an installed system; `casper.service` is a separate live-environment shutdown helper and should generally be left alone.

- `references/third-party-service-state.md` for the NoMachine and Casper state model and safe read-only verification sequence.
- For agent upgrades, preparation, recovery and maintenance-unit cleanup, ensure the coordinated procedure covers private WAL-safe recovery, managed launchers, disconnect-safe workers, frontend/runtime acceptance and lifecycle cleanup.
- `references/system-user-duplicate-units.md` covers duplicate system-vs-user units for the same service name, the `After`+`PartOf` follower wiring (with live verification), and a worked gateway/dashboard case.

## Pitfalls

- Correlate startup logs with the unit's current `InvocationID`, not only `MainPID`. Launchers such as `uv run` can remain the service main process while the Python child emits application logs under another PID. Read `systemctl show -p InvocationID` and filter journal entries by `_SYSTEMD_INVOCATION_ID` before declaring initialization missing or accepting stale success markers.

- Preserve repeated properties when parsing `systemctl show`: fields such as `TimersMonotonic` can appear once per timer expression. A plain dictionary comprehension silently retains only the last expression and can falsely reject a correctly configured periodic timer. Aggregate repeated values and distinguish configured next activation, an observed automatic trigger and a manually started oneshot.
- Give bounded development gateways an independent exact-root collector when temporary files outlive the process. Verify its real oneshot on a short-lived synthetic scope rather than changing the live clock or sweeping an old store; keep cleanup credential-free, deterministic and scoped to the initialized private root. Recurring cleanup still needs user authorization, and retirement must include the timer lifecycle.

- `systemctl --failed` includes desktop/session noise and stale installer units; classify these separately from application failures.
- `NRestarts` can reveal a severe historical incident even when the service is currently green.
- Compare actual process scheduling priority with systemd properties before flagging CPU competition. An application may set nice +15 itself while its unit reports Nice=0; report measured consumption separately from intentional low-priority work.
- Check package-index freshness and effective APT::Periodic settings before treating successful apt timers as evidence of patching. Cached upgrade counts are package candidates, not CVE counts or a current inventory when indexes are stale.
- Distinguish occupied swap from active memory pressure using vmstat and memory PSI; old swapped pages alone do not prove current thrashing.
- Do not attribute host-global `/proc/pressure`, load averages, or vmstat CPU/I/O counters to an individual LXC. They may expose the shared host and produce near-identical readings across containers. For guest-specific pressure/resource attribution, inspect the container's host cgroup (`memory.pressure`, `cpu.pressure`, `io.pressure`, `memory.current`, `memory.swap.current`, and sampled `cpu.stat`) and label the source explicitly.
- A stable service after an `ENOSPC` loop does not mean the control gap is fixed; disk alerts and restart limits may still be absent.
- Docker container status `Up` is weaker than a health check.
- Compose stacks with `restart: unless-stopped` or `always` may already be boot-persistent through Docker.
- Do not read or reproduce `.env` contents during an inventory. Record paths and variable names only when useful.
- Before deploying a read-only API route over an existing database table, check the application's effective role with `has_table_privilege(current_user, 'schema.table', 'SELECT')`; authentication-table access does not imply data-table access. Run a masked read-only integration probe with auth dependency overridden, and report permission failures rather than provisioning an unapproved role or key.
- Do not call an unauthenticated endpoint and print private data when a status code/content type proves the finding.
- Do not recommend moving every workload to system-level units. User services with lingering are often safer and easier for user-owned code.
- A unit name can exist at BOTH system and user level, and the copy actually running may be the one without the intended dependency wiring. When a service "lags behind" a parent it should follow, diff `/etc/systemd/system/<name>.service` against `~/.config/systemd/user/<name>.service` and check which manager owns the port. Tie a follower to its parent with BOTH `After=<parent>` (start ordering) and `PartOf=<parent>` (restart/stop propagation), then prove it by restarting the parent and confirming the child gets a new PID and re-listens. See `references/system-user-duplicate-units.md`.
- Do not restart failed units merely to test them during a read-only audit; inspect logs and ask before causing side effects.
- Do not model consumer readiness as a one-way startup latch. If protected traffic requires live centralized Auth, readiness must become 503 again when Auth later disappears and recover without restarting the consumer.
- Do not validate authorized-only identity fields before handling `{ authorized: false }`; many Auth deny responses intentionally omit client/organization details.
- A finite five-attempt "background retry" is not durable convergence. Use indefinite capped backoff or periodic reconciliation, and retain/cancel/settle the task during shutdown.
- When a VM is unreachable but apparently powered on, compare guest and host boot history before blaming the NIC. Near-simultaneous abrupt journal endings support a host-wide interruption, but do not prove power loss rather than a hard reset or complete lockup. Zero virtio error counters and empty pstore are limited negative evidence, not exclusion tests. Correlate peer membership losses with explicit administrative Corosync restarts and orderly reboots before counting unexplained outages. See `references/vm-unreachable-root-cause.md` for the evidence boundaries and host-versus-guest watchdog tradeoff.
- When `systemctl show -p MemoryCurrent` prints nothing (accounting disabled, or a systemd version where the `*.service` glob does not expand), attribute resources from cgroup v2 directly instead of guessing from `ps`: `memory.current` and `pids.current` per unit directory, and CPU from `usage_usec` deltas in `cpu.stat` sampled over a fixed window. Report `ps` RSS as the real footprint and label cgroup numbers as charged, because `memory.current` also includes page cache charged to that cgroup - a service that merely read a large file can look like a multi-gigabyte consumer.
- `pkill -f "<pattern>"` run inside a remote `ssh '<command>'` kills the ssh wrapper itself whenever the same pattern text also appears later in that command line (typical when the command both stops the old process and starts a new one by name). Stop services by PID resolved from the listener instead: `P=$(ss -tlnp | grep :PORT | grep -oP 'pid=\K[0-9]+' | head -1); kill $P`.
- Before benchmarking a service on a shared host, confirm the port is free. Shipped load-test scripts commonly default to a well-known port (for example `http://127.0.0.1:8000`) that another service already owns on the target host, so the run fails with a confusing 404 from the wrong application rather than a connection error. Always pass an explicit URL/port, including the full endpoint path — a bare host:port can 404 from the right server when the harness POSTs to `/`.

## Supporting material

- `references/fleet-clock-and-dst-audit.md` covers read-only cluster clock/DST checks, UTC exceptions, inherited LXC clocks, Windows trigger-start synchronization, scheduler offset guards, and explicit access gaps.
- `references/service-audit-playbook.md` contains a condensed command checklist, registry schema, and evidence-to-conclusion guide for repeat audits.
- `references/browser-service-temp-storage.md` covers browser-profile leak diagnosis, dual-layer cleanup and containment, safe stale-profile handling, compiled artifact preflight, and lifecycle verification.
- `references/auth-dependency-brittleness.md` covers cross-service auth-dependency audit technique — identifying which services depend on a common auth provider, checking for missing request timeouts, startup-gating scope registration, systemd ordering gaps, URL hairpin, and cascade analysis.
- `references/centralized-auth-boot-resilience.md` gives the application/systemd contract, deterministic tests, controlled outage proof, manager-boundary rules, live/source parity checks, and redaction-safe documentation review for centralized dependency recovery.
- `references/self-hosted-firecrawl-compose.md` is a worked Compose deployment example covering upstream-drift checks, selective bulk persistence, PostgreSQL/pg_cron initialization, OpenAI-compatible structured-output probing, derived-image compatibility patches, and layered verification. It also documents the no-LLM operation mode (all LLM env vars optional, Hermes `web_extract` never triggers the LLM path) and the `json_schema` hard constraint.
- `references/searxng-backend-recovery.md` covers degraded-search diagnosis, live engine batteries, missing-Compose reconstruction, loopback canary updates, atomic rollback, sidecar preservation, and end-to-end Firecrawl/SearXNG verification.
- `references/temporary-lan-dev-service-exposure.md` covers safe temporary LAN exposure for split Vite/frontend and HTTP/WebSocket backend services: endpoint rebinding, build-time loopback traps, exact process replacement, cross-host firewall proof, browser verification, and the temporary-versus-persistent boundary.
- `references/fleet-health-reports.md` is the deterministic multi-machine health-collector + LAN report-serving pattern: stdlib-only collector over SSH (with quoting pitfalls), per-machine probes, Basic-Auth static wrapper, systemd units. Example deployment: `<data-dir>/reports` (collector `collect_health.py`, `audits/`, `history/<date>/`, `past/`), port 8930, units `reports-server.service` / `reports-daily.timer`, passphrase in `~/.config/reports-server.env` (0600).
- `references/windows-wsl-minecraft-infra.md` covers minimal Ubuntu Base/Docker on F:, infrastructure-only scope, WSL keepalive, port/manager verification, and prepared Caddy TCP/UDP cutover boundaries.
- `references/windows-over-ssh.md` covers operating a headless Windows host from Linux over SSH: the reliable .bat probe pattern, PowerShell `$` mangling, `cmd /c` quoting failures, detached background processes via `Start-Process`, ffmpeg DirectShow device enumeration, netsh firewall rules, and tasklist/sc query/netstat equivalents.
- `references/vscode-extension-containment.md` covers VS Code-family extension incidents: hidden staged installs, profile/index/cache removal, SSH persistence checks, version-specific auto-update settings, remote pinning, and independent read-back verification.
- `templates/serve_reports.py` is the known-good Basic-Auth + no-directory-listings static server wrapper (copy and adapt; passphrase via EnvironmentFile, refuses to start without it).
