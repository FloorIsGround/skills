---
name: hermes-update-operations
description: Use when updating Hermes with Desktop or services.
version: 0.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [hermes, updates, systemd, desktop, maintenance, recovery]
    related_skills: [linux-service-operations]
---

# Coordinated Hermes Updates

Prepare, apply and verify a bounded Hermes update without losing the supervising session, confusing a failed check with a failed installation, or leaving service recovery implicit. This is an approval-gated maintenance procedure, not an automatic updater or recurring monitor.

## When to Use

- Update Hermes on a workstation running Desktop or on a remote gateway/dashboard host.
- Prepare a maintenance window, recovery material or a disconnect-safe update worker.
- Verify an interrupted update, investigate a failed maintenance unit or clean up its historical state.
- Explain which updater, application-launcher and synchronization units remain useful afterward.
- Do not use this procedure to upgrade T3, the OS, or an unrelated application.

## Prerequisites and Scope

1. Load `hermes-agent`. Resolve the active profile, actual host and installation owner before using paths or localhost endpoints.
2. Read current official [Updating documentation](https://hermes-agent.nousresearch.com/docs/getting-started/updating/) and the installed CLI help. Use the updater belonging to the actual distribution: source, bundled desktop, Store/MSIX, Docker and Nix have different ownership. This procedure's systemd worker examples apply to Linux source installs, not every distribution.
3. Separate permission to inspect/prepare from permission to close Desktop, interrupt active work, stop services, change code/dependencies or reopen applications. Preparation alone authorizes no downtime.
4. Respect the selected channel and backup preference. Do not silently switch to main/stable, downgrade, enable automatic backups or create recurring update/monitoring jobs.
5. Discover updater profile side effects before apply. Bundled skill/config synchronization can touch named profiles even when HERMES_HOME identifies default; obtain explicit approval for otherwise restricted profile changes.

Use `terminal` for CLI, systemd, Git and process inspection; `read_file`/`search_files` for local source and receipts; and `web_extract` for official documentation. Do not print secrets, environment values, tokens or database contents as maintenance evidence.

## Procedure

### 1. Inventory and freeze the intended transaction

- Inspect installed version, real launcher, source commit/channel, dirty state, disk headroom and both system/user managers. Inspect actual gateway/dashboard units and drop-ins, not only `hermes update --plan`; the plan can misclassify a user-systemd dashboard as manual.
- Identify Desktop's exact packaged executable/process ancestry, gateway/serve topology, expected listeners and other applications sharing its Python environment. Record stable PIDs, invocation IDs and restart counts.
- Read `hermes update --help`, `hermes update --check` and `hermes update --plan` through `terminal`. Resolve the channel target to its exact release/commit, not automatically origin/main. Record expected old and target commits and installation owner.
- Freeze a host-specific manifest with paths, service managers, profile scope, target, original timer states, minimum free space, recovery paths, deadlines and acceptance criteria.

**Gate:** correct host/install/channel, no unexplained WIP, defined disruption scope and an exact transaction manifest.

### 2. Prepare private recovery and a safe worker

- Respect an existing backup opt-out. Take an explicitly approved manual recovery point without changing that preference. Supplement native quick snapshots only for missing recovery scope: custom skills/plugins/memory/persona, units/drop-ins, launchers, PM selection metadata and additional user databases.
- Use SQLite-aware backups, not raw copies of live WAL databases. Verify required snapshot members, failed/skipped lists, restrictive modes, full-member hashes and offline SQLite checks. Explicitly close SQLite connections; immutable mode is for verified standalone offline snapshots only.
- Distinguish a local validated snapshot from an off-node backup, PITR or a tested restore. Preserve external symlinks without silently expanding them.
- Prepare a fresh, guarded controller outside the Hermes checkout/venv. Use a stable external interpreter via the discovered absolute uv executable, a private maintenance directory, flock, bounded runtime and an EXIT recovery trap. Do not import lifecycle-control code into the live gateway to test a predicate.
- Run preparation/preflight through an independent transient user unit and read that exact unit's result. Record that only preflight was exercised.

**Gate:** verified private recovery, an exercised non-disruptive preflight and explicit apply authorization.

### 3. Apply outside Hermes/Desktop process ownership

- Drain active agents/queues and other agreed work. Recheck exact host, old commit, clean source, target, profiles, space and recovery hashes immediately before apply.
- Start the controller with an independent `systemd-run --user` transient `hermes-local-update-<unique>.service`, `Type=exec` and a finite runtime. Retain its exact unit, invocation and logs. Do not run the update inside a gateway/dashboard/Desktop cgroup that it will terminate.
- Stop the skill-sync timer only if needed, recording its original state. Wait for an in-flight sync oneshot; stopping its timer does not cancel the current run.
- Close only the identified Desktop process family when authorized. Prefer ancestry and pidfds over process-title flags or broad pkill. Do not guess display credentials or kill unrelated serve processes.
- Stop dashboard then gateway through their actual supervisors. Require MainPID=0 and closed listeners. A service may be inactive OR failed after an intentional stop; neither alone establishes whether it is still running.
- Take and validate any required fresh quiescent snapshot immediately before code changes.
- Invoke the managed source updater with `--no-gateway-restart` when the controller owns restarts. Use `--no-backup` only when its independently validated recovery gate succeeded and this matches the approved backup scope. Preserve the selected channel unless a change was authorized.
- Use the installation-published launcher for service entrypoints. Do not hand-edit PM selection facts, mutate managed generations with raw uv/pip, or trust a legacy venv symlink to select the current Python.

**Gate:** one updater only, correlated native receipt, controller-owned service restoration and no unknown update outcome.

### 4. Verify the installation and restored applications

- Check exact source target and native receipt: outcome, per-step success, warnings and follow-ups. Exit 0 alone does not establish that optional frontend builds succeeded.
- Verify web output, source Desktop output AND packaged Desktop output/install stamp with the release's build-freshness verifier and PM-selected Node. A different Node from PATH can falsely report fresh builds as stale.
- Restore gateway then dashboard and originally active sync timers. Compare current gateway code stamp, stable PIDs/invocations and restart counts; use InvocationID when launcher and Python child PIDs differ.
- Require gateway health and dashboard login responses on the intended loopback/LAN addresses, plus health of other applications sharing dependencies. An HTTP login page does not prove an authenticated Desktop WebSocket connection or inference.
- Run one bounded no-tool inference canary against the configured provider/model when within scope. Preserve settings. The verified pattern is:
  `hermes chat -Q --oneshot --ignore-rules --toolsets "" --max-turns 1 --run-budget 90 --source tool -q 'Do not use tools. Reply exactly SMOKE_OK.'`
  Use `terminal` with a finite timeout. `--toolsets none` is not a valid replacement for the empty string.
- Relaunch Desktop only when authorized. Verify exact executable/ancestry and the actual backend topology: current releases may attach to the shared host gateway with no per-app serve child. Check packaged revision and a real interaction when available. Dashboard restarts can invalidate Desktop bearer sessions; authentication remains a distinct acceptance item.

**Gate:** exact code, dependency/frontend receipts, stable runtime, functional health and explicitly labeled remaining interaction checks.

### 5. Preserve failures honestly and close maintenance

- Save native receipts, original controller result, verification output, source hashes, logs, recovery locations and any corrected acceptance decision. State whether a failure was in installation, application recovery or verification logic.
- A recovery trap restores supervision; it is NOT an automatic source/database rollback. Session-runtime/schema migrations may make older code incompatible. Restore compatible code, runtime and offline data together only under a separately considered recovery action.
- Reconcile controller, launcher and real application lifecycles before cleanup. Read [worker lifecycle and recovery](references/worker-lifecycle.md).
- After independent acceptance, clear only the exact completed historical failed maintenance unit. Never rerun the updater to silence a stale failure, broadly reset all failed units or stop a launcher still hosting the live Desktop.
- Re-read exact state after cleanup and report what changed, what passed and what remains. The worker must exit; no new timer or resident updater is implied.

**Gate:** durable evidence, useful applications left running, obsolete maintenance state cleared only when justified, no hidden automation.

## Pitfalls

- For disruptive Hermes upgrades/recovery, prefer delegating execution AND supervision to an independently owned external agent (for example, a T3 Code agent) rather than merely asking it for advice. Hand off the authorized maintenance scope, exact installation/services, active-job preservation requirements, recovery limits, acceptance checks and durable report paths. Verify that the supervisor and its worker are independently owned outside Hermes's cgroup/process registry before stopping Hermes. Let that agent handle the upgrade, watch logs, recover failures within scope and verify restart/health while Hermes is offline; Hermes reads back the exact run and independently verifies afterward. Do not make a Hermes cron/watch process the sole supervisor of Hermes's own restart. External supervision still does not automatically protect unrelated Hermes-managed jobs: drain them or establish and test a real survival/resume path first.
- Do not promise that an independent systemd scope preserves a Hermes-managed background process across gateway shutdown. The gateway's process registry can terminate it with `gateway_shutdown` even outside the gateway cgroup. Inspect both cgroup ownership and registry shutdown policy before maintenance; establish a documented survival/detachment path or wait for completion. Correlate the exact invocation and process-result reason afterward, and treat SIGTERM/exit -15 as interruption rather than natural completion. Preserve staging and resume metadata; restarting a transfer that touches another host needs that scope authorized.
- A temporarily empty redirected updater log may be buffering during PM handoff; inspect its exact cgroup before calling it hung. Never start a second updater while the first outcome is uncertain.
- A previous worker is a transaction artifact, not a reusable command: pinned commits, profile scope, paths and backup assumptions must be restaged. See [host adaptation](references/host-adaptation.md).
- Do not rebuild frontends merely to fix a Node-version mismatch in the verifier.
- Treat `hermes config unset` as an absent-key no-op only when output explicitly says `Config key not set:`; do not suppress unrelated failures. Use CLI config commands, not hand-edited YAML.
- Linux-specific systemd, /proc and pidfd rules do not apply unchanged to macOS or Windows.

## Verification

Completion requires evidence for: host/install/profile/channel identity; approved downtime; validated recovery; independent worker execution; exact target and native receipt; current frontends/runtime; restored original supervision; bounded functional checks; and precise cleanup with no unintended recurring updater. Document unexercised authenticated/physical checks rather than presenting a partial gate as full acceptance.
