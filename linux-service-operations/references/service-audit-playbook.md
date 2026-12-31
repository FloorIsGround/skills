# Linux service audit playbook

This is the compact execution reference for `linux-service-operations`. Adapt usernames, paths, and privileges to the target host.

## Read-only collection checklist

### Host and capacity

```bash
hostnamectl
hostname -I
uptime
free -h
df -h / /tmp
df -i / /tmp
loginctl show-user "$USER" --property=Linger --property=State --property=Sessions
journalctl --disk-usage
```

### System systemd

```bash
systemctl list-units --type=service --state=running --no-pager --no-legend --plain
systemctl list-units --type=service --state=failed --no-pager --no-legend --plain
systemctl list-unit-files --type=service --state=enabled --no-pager --no-legend --plain
systemctl list-units --type=socket --state=running --no-pager --no-legend --plain
systemctl list-timers --all --no-pager --no-legend
```

### User systemd

```bash
systemctl --user list-units --type=service --state=running --no-pager --no-legend --plain
systemctl --user --failed --no-pager --plain
systemctl --user list-unit-files --type=service --state=enabled --no-pager --no-legend --plain
systemctl --user list-units --type=socket --state=running --no-pager --no-legend --plain
systemctl --user list-timers --all --no-pager --no-legend
```

Custom definitions normally live under:

```text
/etc/systemd/system/*.service
~/.config/systemd/user/*.service
```

For each custom unit, query selected properties rather than dumping every property:

```bash
systemctl show UNIT \
  -p Id -p Description -p ActiveState -p SubState -p UnitFileState \
  -p FragmentPath -p MainPID -p ExecMainStartTimestamp -p NRestarts \
  -p Restart -p RestartUSec -p Result -p User -p Group \
  -p WorkingDirectory -p ExecStart -p EnvironmentFiles \
  -p MemoryCurrent -p CPUUsageNSec
```

Use `systemctl --user show` for user units.

Validate without starting:

```bash
systemd-analyze verify /etc/systemd/system/example.service
systemd-analyze --user verify ~/.config/systemd/user/example.service
```

### Listeners

```bash
ss -lntupH
```

Post-process the result to:

1. deduplicate IPv4/IPv6 copies;
2. compress consecutive published ranges;
3. retain protocol, port/range, bind scope, process, and PID;
4. correlate missing privileged owners through units and containers;
5. label unresolved owners as unverified.

### Docker and Compose

```bash
docker ps -a --format '{{.Names}}|{{.Image}}|{{.Status}}|{{.Ports}}'
docker compose ls --all --format json
docker inspect $(docker ps -aq) \
  --format '{{.Name}}|restart={{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}}|health={{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}|started={{.State.StartedAt}}'
```

Do not treat absence of a Compose systemd unit as absence of boot persistence. Check Docker's own enablement and each container's restart policy.

### Other schedulers

```bash
crontab -l
atq
```

Missing optional schedulers are not an audit failure; record them as not installed if relevant.

## Proxmox scope, access, and recovery checks

1. Fetch `/cluster/status` and `/cluster/resources` as JSON. Filter running QEMU/LXC guests and save the roster before partitioning audit work by node; reconcile every running guest to either inspected services or an explicit access limitation.
2. Resolve guest identity using `qm guest cmd VMID network-get-interfaces`, `pct exec VMID -- hostname -I`, and the MAC in `qm config VMID`. If the guest agent is unavailable, match that MAC against `ip neigh show` or existing DHCP metadata. Use bounded LAN discovery only when needed to populate neighbor records. Do not infer identity from a numeric VM name.
3. Compare configured and live IP/MAC assignments across all active guests. If IPs collide, collect guest-local evidence via the owning node's `pct exec` or existing QEMU agent; an SSH alias may reach either guest, and occasional successful outbound timers do not disprove the collision. Attribute timeout symptoms separately from the proven configuration defect.

Preserve existing SSH trust with `BatchMode=yes`, `StrictHostKeyChecking=yes`, `ClearAllForwardings=yes`, and `ForwardAgent=no`. The forwarding options prevent audit aliases from creating tunnels or forwarding an agent. If ordinary guest SSH lacks privilege but its existing QEMU agent works, use an explicitly read-only command through `qm guest exec VMID -- /bin/sh -c 'COMMAND'`; parse `exited`, `exitcode`, and `out-data` before claiming success. Use `pct exec` for LXCs. Do not enable an agent, accept a new host key, inject a key, or change privileges during discovery.
4. Inspect `pvecm status` and qdevice installation/service/registration on **each node**, plus `corosync-qdevice-tool -s` where installed and, on the witness host, `corosync-qnetd-tool -l`. A node missing the qdevice client can report three present votes while peers count four; do not assume uniform witness-assisted failure tolerance. Record expected votes, present votes, quorum threshold, registered clients, and the witness's physical failure domain. If the witness is itself a guest, map its owning node and inspect HA placement before claiming it supplies independent resilience. Calculate remaining votes for a node-plus-colocated-witness loss; current quorum does not prove survival of that failure.
5. Read `/cluster/ha/resources`, `/cluster/replication`, and `/cluster/backup` with `pvesh`. Separate configured recovery mechanisms from merely running HA/scheduler daemons. For installed Ceph, run bounded `ceph -s` and `ceph health detail`; distinguish an empty installation warning from degraded storage that actually holds guest data.
6. Verify backup evidence independently of schedules: inspect each applicable node/storage with `pvesh get /nodes/NODE/storage/STORAGE/content --content backup --output-format json` and recent node tasks for successful `vzdump` operations. An empty schedule does not erase manual archives. Report separately schedule coverage, latest successful archive, same-host versus independent copy, and restore-test evidence. Do not create backups or perform restores as part of the audit. Check database WAL/PITR policy read-only when relevant; a VM archive is not proof of continuous database recovery.

For an inaccessible fileserver, an existing SMB mount and its `df` can prove share accessibility and share capacity, but not root-disk capacity or internal daemon health. Keep those conclusions separate.

## Proxmox dashboard discovery and API access

### 1. Establish the API baseline before choosing a package

Use existing trusted SSH for read-only discovery:

```bash
pveversion
pvesh get /version --output-format json
pvesh get /cluster/status --output-format json
pvesh get /cluster/resources --output-format json
pvesh get /storage --output-format json
pveum role list --output-format json
```

Reconcile counts in code by resource type and guest status. Use `(type, vmid)` for guest identity and retain its current node, because placement can change. Retain node identity with local-storage records; similarly named storage on different nodes is not automatically one shared capacity pool. Missing capacity on an inactive storage is unknown, not zero free bytes.

The corresponding REST base is `https://NODE:8006/api2/json/`. A small backend client can query these endpoints directly; installing a separate inventory platform is optional. Verify against https://pve.proxmox.com/wiki/Proxmox_VE_API and the running node's schema rather than assuming the newest online API viewer describes the installed release. Compare lifecycle and release guidance separately from cached APT candidates; latest-in-configured-repositories does not establish latest supported major release.

### 2. Enrich guest facts without overstating access

For a running QEMU guest, inspect the informational endpoints:

```bash
pvesh get /nodes/NODE/qemu/VMID/agent/network-get-interfaces --output-format json
pvesh get /nodes/NODE/qemu/VMID/agent/get-fsinfo --output-format json
```

These require an enabled, responsive guest agent and appropriate permissions. Treat an unavailable agent as a coverage limitation; do not install or enable it during discovery. Filter loopback/link-local addresses and preserve interface/MAC evidence when selecting display addresses. Keep filesystem usage separate from provisioned virtual-disk capacity and hypervisor thin-pool consumption.

Check the **installed endpoint ACL**, not just the role name, before promising read-only monitoring access. PVE 8's QEMU agent implementation defaults these informational queries to `VM.Monitor`; `PVEAuditor` alone therefore does not establish access. PVE 9 introduces finer-grained informational guest-agent permissions. Inspect `pveum role list --output-format json` for the exact installed privilege `VM.GuestAgent.Audit`; when `PVEAuditor` already includes it, do not add a redundant broader monitoring role. Confirm the endpoint ACL as well as the role contents before provisioning a dedicated token. If needed, inspect the command definitions and permission registration in `/usr/share/perl5/PVE/API2/Qemu/Agent.pm`, or locate the implementation in that release. Do not grant broad monitor/guest-execution access merely to fill IP or free-space fields. Keep token creation separately approved and secrets out of the browser, registry and logs.

Good: show unknown guest free space while node storage remains visible, and explain the missing informational permission. Bad: grant a dashboard arbitrary guest execution rights or label virtual-disk capacity as free space.

### 3. Build a service directory from independent evidence

1. Collect only selected Docker fields such as container identity, labels, published ports, supervisor and health state; omit environment values and secrets. Do not expose an unrestricted Docker socket to the dashboard as a shortcut to read-only discovery.
2. Collect system and user systemd units and correlate their listeners; one manager alone misses user-owned applications.
3. Parse reverse-proxy host/path-to-upstream relationships using the sanitized procedure below. Preserve route associations and distinguish a browser URL from an internal upstream URL.
4. Merge these observations into stable registry identities with curated labels, categories and preferred links. Separate confirmed services, unidentified listeners and intentionally stopped entries. Automatic rediscovery must preserve operator annotations.
5. Refresh inventory and health independently with bounded requests. Retain last successful data with an explicit stale timestamp after a source failure; an unreachable collector must not silently erase the fleet or report everything healthy. Do not claim continuous coverage until refresh and outage/recovery behavior have actually been exercised.

Good: discover a VM from Proxmox, identify its app through Docker/systemd/proxy evidence, and probe the declared URL. Bad: assume a generic VM name identifies the host or that an HTTP failure on a raw TCP port proves an application outage.

## Fleet patching and SBOM tool selection

### 1. Establish scope and mechanisms

Partition the roster into Proxmox nodes, guest OS packages, application source/lockfiles or installed environments, and deployed images. Record the identifier and collection method for each layer. Do not equate package inventory, an application dependency graph, and a service dependency registry.

### 2. Inspect stable upstream capabilities

For a GitHub-hosted candidate, retrieve release metadata before reading feature documentation:

```text
GET https://api.github.com/repos/OWNER/REPO/releases/latest
GET https://raw.githubusercontent.com/OWNER/REPO/TAG/README.md
GET https://api.github.com/repos/OWNER/REPO/git/trees/TAG?recursive=1
```

Parse `tag_name` and inspect relevant integration source at that tag. If a documentation URL fails, use the repository tree to locate its current path instead of repeatedly guessing directories. Extract only relevant sections of HTML documentation after removing script/style content; clipping raw HTML often retains boilerplate rather than evidence.

Candidate routing, subject to current release verification:

- **PatchMon:** evaluate for OS-package/repository inventory, dry-run approval, patch execution, scheduling, and history. Inspect its Proxmox auto-enrollment implementation at `server-source-code/internal/agents/proxmox_auto_enroll.sh`; `pct` discovery establishes LXC enrollment, not QEMU enrollment or safe cluster rolling upgrades. Start at https://github.com/PatchMon/PatchMon.
- **OWASP Dependency-Track:** evaluate for CycloneDX SBOM ingestion and component vulnerability/license/outdated-version tracking. Pair it with a generator and a refresh pipeline; do not assume it pushes package updates. Start at https://docs.dependencytrack.org/.
- **Trivy:** use project filesystem scans for application inputs, image scans for deployed images, and rootfs scans for host OS inputs. Inspect current command documentation and language coverage before choosing flags. SBOM generation is documented in `docs/guide/supply-chain/sbom.md`, project scanning in `docs/guide/target/filesystem.md`, and host scanning in `docs/guide/target/rootfs.md` under https://github.com/aquasecurity/trivy.
- **Proxmox Datacenter Manager:** evaluate for the hypervisor control plane and cross-node/cluster visibility using https://pdm.proxmox.com/docs/introduction.html. Do not infer arbitrary guest package or library management from host update management; verify compatibility with installed versions.
- **Ansible:** use `community.proxmox.proxmox` dynamic inventory for cluster discovery and configuration facts, then separate patch playbooks for controlled execution. Inventory support alone does not establish working SSH, privilege escalation, or application-aware recovery.

Do not turn a limited search into a categorical absence claim. State which official materials were checked when reporting that no native adapter was found.

### 3. Prove a limited pilot before expanding

With deployment and mutation authorization, enroll one noncritical guest, compare collected package inventory to guest-local evidence, preview the exact transaction, obtain approval, execute, and verify affected services. Keep hypervisor maintenance separate and follow https://pve.proxmox.com/pve-docs/chapter-sysadmin.html for host upgrade semantics.

For dependency tracking, generate/import one application SBOM and one deployed-image SBOM. Confirm expected direct/transitive components where supported, versions, project identity, and image digest; lockfile intent is not automatically installed-runtime evidence. Identify omitted environments or unsupported ecosystems explicitly. Establish the refresh trigger and freshness indicator before claiming continuous coverage. Updating a container's host packages does not rebuild that container image.

Report research-only candidates as such; the procedure above is an acceptance contract, not evidence that any tool was installed or exercised.

## Health probing

Use short timeouts and suppress bodies unless content is explicitly needed. Leave TLS verification enabled for the initial probe; use `-k` only for a separately labeled diagnostic when certificate verification fails:

```bash
curl -sS -o /dev/null \
  --connect-timeout 2 --max-time 4 \
  -w '%{http_code}|%{content_type}|%{redirect_url}\n' \
  http://127.0.0.1:PORT/
```

Probe declared routes first. If a guessed health path returns 404, inspect only OpenAPI route metadata to find the actual health path; do not treat the guessed-path response as a service failure. If none are documented, try a small common set:

```text
/health
/healthz
/readyz
/docs
/openapi.json
```

For suspected unauthenticated private-data access, preserve privacy:

```bash
curl -sS -D - -o /dev/null --max-time 3 http://127.0.0.1:PORT/SENSITIVE_ROUTE
```

A `200` plus JSON content type is enough to establish unauthenticated readability; do not print the body.

### Reverse-proxy path and protocol verification

1. Inspect the proxy's effective configuration without dumping credential-bearing headers, DNS-provider secrets, or environment values. For Caddy, run its installed binary's `adapt --config PATH` command without `--environ`, parse the JSON, and emit only host matchers, listeners, handler types, and upstream addresses. Preserve associations between routes and upstreams rather than flattening unrelated values together.
2. Test the real hostname against the proxy LAN address with `curl --resolve DOMAIN:443:PROXY_IP https://DOMAIN/DECLARED_ROUTE -sS -o /dev/null --connect-timeout 2 --max-time 6 -w '%{http_code}|%{time_total}\n'`. This tests TLS SNI and certificate validity as well as virtual-host routing; bare-IP HTTPS failures do not establish a domain-route outage. State that this proves the LAN proxy path, not external WAN forwarding.
3. Check the upstream with its actual application protocol. An HTTP reverse proxy targeting a Minecraft TCP listener can return 502 even while the separate raw TCP game proxy works. Classify protocol mismatch, refused upstream, TLS failure, and application error separately; do not call all four service outages. Use a normal game list-ping or a safe database protocol handshake rather than sending HTTP to non-HTTP ports.
4. Separate intended LAN exposure from verified public reachability. A Caddy TCP database listener confirms a proxy path, not a router port forward; do not claim Internet database exposure without upstream-network evidence.

## Failure investigation

```bash
systemctl show UNIT -p Result -p NRestarts -p ExecMainStartTimestamp
journalctl -u UNIT -n 100 --no-pager

systemctl --user show UNIT -p Result -p NRestarts -p ExecMainStartTimestamp
journalctl --user -u UNIT -n 100 --no-pager
```

When the tail is healthy but `NRestarts` is unexpectedly high, inspect around the stable start timestamp:

```bash
journalctl --user -u UNIT \
  --since 'YYYY-MM-DD HH:MM:SS' \
  --until 'YYYY-MM-DD HH:MM:SS' \
  --no-pager
```

Common evidence patterns:

| Evidence | Safe conclusion | Follow-up |
|---|---|---|
| `ENOSPC` creating `/tmp` files | Disk or tmp capacity caused startup failure at that time | Check present bytes/inodes, identify growth, add disk alert and restart limit |
| `NRestarts` in thousands, current state active | Historical restart storm; current process is stable | Find transition journal; do not call it currently broken |
| `active (exited)` | Unit start command exited successfully | Determine whether that is intended oneshot behavior |
| Docker `Up` without health | Container process exists | Add or execute app-level health verification |
| Root HTTP 404 | HTTP server answered | Probe declared health/readiness route |
| HTTP connection reset | Listener rejected HTTP | Check whether protocol is non-HTTP before calling it unhealthy |

## Firewall evidence hierarchy

Collect all available layers:

```bash
systemctl is-active ufw
systemctl is-enabled ufw
ufw status verbose
```

Read-only configuration evidence:

```text
/etc/ufw/ufw.conf
/etc/ufw/user.rules
/etc/ufw/user6.rules
```

With elevation, inspect runtime rules and Docker handling:

```bash
sudo nft list ruleset
sudo iptables -S
sudo iptables -S DOCKER-USER
```

Interpretation rule: an active UFW service unit is not proof that useful policy is enabled. Docker exposure also cannot be judged from UFW's headline state alone.

## Suggested registry schema

```yaml
services:
  - id: example-api
    description: Example internal API
    owner: <user>
    environment: production
    lifecycle: active

    supervisor:
      kind: systemd-user
      unit: example-api.service

    code:
      repo: /home/<user>/projects/example-api
      working_directory: /home/<user>/projects/example-api

    network:
      protocol: tcp
      bind: 127.0.0.1
      port: 9000
      public_url: null
      exposure: local
      reverse_proxy: null

    checks:
      health_url: http://127.0.0.1:9000/healthz
      readiness_url: http://127.0.0.1:9000/readyz

    dependencies:
      - postgresql

    operations:
      secrets_file: /home/<user>/projects/example-api/.env
      data_paths: []
      backup_policy: none
      restart_policy: on-failure
      memory_budget: 512M
      alert_route: ntfy

    notes: []
```

Never store secret values in the registry.

## Standard user-unit baseline

Apply only after checking the application's required write paths and home access:

```ini
[Unit]
Description=Example API
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=300
StartLimitBurst=10

[Service]
Type=simple
WorkingDirectory=%h/projects/example-api
EnvironmentFile=%h/projects/example-api/.env
ExecStart=%h/projects/example-api/.venv/bin/example-api
Restart=on-failure
RestartSec=5s
NoNewPrivileges=true
PrivateTmp=true
MemoryMax=512M
# Add ProtectSystem/ProtectHome only after mapping reads and writes.
# OnFailure=service-alert@%n.service

[Install]
WantedBy=default.target
```

Verification sequence after any unit change:

1. `systemd-analyze --user verify PATH`;
2. `systemctl --user daemon-reload`;
3. restart only with user approval or within an approved maintenance action;
4. check `systemctl --user status` and journal;
5. execute health and one real workflow;
6. confirm listener scope and restart policy.

## Audit closeout checklist

- [ ] No unapproved service changes occurred.
- [ ] System and user managers were both covered.
- [ ] Timer outcomes, not just timer schedules, were reviewed.
- [ ] Container restart and health policies were captured.
- [ ] Listener ranges were compressed and mapped.
- [ ] HTTP status was interpreted correctly.
- [ ] Private response bodies and secret values were not exposed.
- [ ] Failed and restart-looping units have journal-backed causes.
- [ ] Firewall conclusions state privilege limitations.
- [ ] Root bytes, inodes, and journal size were checked.
- [ ] Report separates current failures from historical incidents.
- [ ] Registry and P0/P1/P2 remediation path are included.
