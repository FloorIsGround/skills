---
name: upstream-data-sync
description: "Keep local service data synchronized with an upstream source on a schedule. Covers systemd timer + oneshot service pipelines, diff-gated rebuild/restart, upstream schema migration handling, and passwordless sudo for controlled operations."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [upstream, data-sync, systemd, timer, scheduled, sudoers, format-migration]

---

# Upstream Data Sync

## Overview

Many services depend on external data files (tracking parameter lists, blocklists, filter sets, model catalogs, etc.) that update periodically. This skill covers the pattern of **automatically keeping those files in sync** on a schedule, with:

- **Diff-gated updates** — fetch the remote files, SHA256-compare, and only rebuild/restart when something actually changed.
- **Graceful format migration** — upstream providers can change their JSON/data schema; the code should normalize both old and new formats transparently so the update pipeline doesn't break.
- **Systemd timer + oneshot service** — native Linux scheduling, no cron needed. Calendar timers can catch up after downtime with `Persistent=true`; monotonic interval timers do not backfill missed samples.
- **Controlled passwordless sudo** — a narrow sudoers drop-in so the update script can restart the system service without a TTY.

## When to Use

- A local service (Discord bot, API, scraper) depends on JSON/CSV/XML files maintained by an external project.
- Those files change periodically and the service should stay current without manual downloads.
- The upstream uses a versioned or released data format (Mozilla, uBlock, OWASP, etc.) accessible via raw.githubusercontent.com or similar.
- You want to avoid unnecessary service restarts — only restart when the data actually changed.

## Audit a Running Sync Before Trusting Its Data

1. Trace the scheduled fetch through its exact output path to the parser's exact input path. Compare the live source's required keys/layers, counts, and response timestamp with the file the parser actually reads; a successful schedule can keep replaying an old file after the source drops a layer or renames a key.
2. Inspect source-file modification time and content fingerprint separately from the job's last run. For database sinks, compare the newest *source event/sample timestamp* and a real change-history timestamp with database `now()`; ingestion `last_seen`, service `active`, health 200, and repeated row counts prove only that the process ran, not that the underlying data changed.
3. Validate required layers, schema, and plausible record-count bounds before publishing or updating freshness metadata. When a required dataset is absent, fail closed and alert; retain a prior snapshot only if it is explicitly marked stale and downstream users cannot mistake it for current data.
4. Treat independent feeds separately: a fresh map endpoint does not establish that its database collector is advancing. Check each feed's latest persisted sample and process path independently. When a replacement geospatial API appears, read its official contract and probe a bounded live page: list membership, world identifier, geometry shape/vertical bounds, pagination, null-geometry semantics, and whether it covers all regions or only registered ones. Enumerate *all* registered entities and reconcile totals with per-world geometry; a world-list endpoint may omit unnamed UUIDs still referenced by regions, and an empty world may report `totalPages=0` with page 1. Cache versioned geometry locally for batch joins; validate representative point/column assignments against the authoritative point-lookup endpoint instead of making a remote call per player sample. Do not infer containment from a bounding box's nearest center, nor join historical samples against today's shape without recording the snapshot version.
5. When synchronizing property or other geospatial history, inventory the upstream's current-state, per-entity history and server-wide event routes separately. Prove both population and recurrence before calling the feed actively collected: identify the exact cron/timer command that invokes the intended synchronizer rather than a similarly named legacy region scraper, then compare sync-run timestamps, current-row `observed_at`, and change-log timestamps across scheduled cycles. A populated current-state table from one geometry import is only a baseline, not an active collector or thousands of historical changes. Verify whether an omitted event-type filter returns a *subset* (such as only sales/lettings); explicitly request the full needed types before treating an event feed as complete. Keep title/tenancy events separate from WorldGuard-style access permissions, and preserve event time separately from poll/observation time; a baseline cannot reconstruct earlier footprints. For inferred visits, join each player/server/world sample to the appropriate versioned polygon and vertical range, allow overlapping regions, split on polling gaps, and report estimated dwell and uncertainty rather than asserting continuous presence. Preserve raw per-player samples when trajectory history is a requirement; aggregates are rebuildable projections, not a substitute.
6. For read-only remote audits, return aggregate counts and timestamps instead of individual records or credentials. If history tables are inaccessible, report that limit rather than inferring the last genuine change from heartbeat columns.

## Converting a Long-Running Collector to a Timer

- First distinguish a permanent `while True` service from a cron-fired scraper; `Restart=on-failure` cannot recover a live process stuck inside an HTTP call. For each source use bounded connect/read timeouts and a systemd `TimeoutStartSec` as the whole-run ceiling. Use `OnUnitInactiveSec` when the desired delay begins after completion, but remember that this makes the start-to-start interval equal to runtime plus the configured delay. For a strict sampling ceiling, use `OnUnitActiveSec` with a small jitter margin, zero randomized delay, and tight `AccuracySec`; systemd will not overlap a second activation of the same oneshot service. Validate several per-source persisted timestamp gaps, not merely timer state, before declaring the cadence fixed.
- Check privilege and linger before deploying: a non-root SSH account without sudo cannot install/disable system units; a user timer with `Linger=no` is not an equivalent boot-persistent replacement. Stage and test unit files, but do not claim the timer is enabled until an administrator installs it and read-back shows active state.
- Distinguish rate limiting from a challenge: inspect HTTP status, `Retry-After`, and `cf-mitigated` before retrying. A `403` with `cf-mitigated: challenge` is not a `429`; test a full browser User-Agent once, then stop rather than hammer the endpoint. Compare public egress IPs before attributing the block to one host; matching IPs do not equate browser sessions. Do not copy a browser's clearance cookie into a daemon: it is visitor/device-bound and can be invalidated, so request an authorized machine-access path instead. Do not silently add another server feed to the old world's table without a source discriminator, and do not claim collection for an upstream whose response schema and access cannot be validated live.

## Systemd Timer Architecture

```
update-data.service (oneshot)      update-data.timer
  ├─ ExecStart: script below        ├─ OnCalendar=daily
  └─ (no User set = runs as root)   └─ Persistent=true
        ↓
scripts/update-data.sh
  ├─ curl -sL --fail <URL> -o /tmp/...
  ├─ sha256sum <existing> vs <new>
  ├─ if changed: cp, rebuild, systemctl restart
  └─ if unchanged: silent exit 0
```

### Why systemd timer over cron

- No cron installed required (minimal footprint).
- Calendar timers with `Persistent=true` catch up after machine downtime; monotonic `OnUnitInactiveSec` timers only schedule the next run.
- `RandomizedDelaySec=30m` spreads load across the hour.
- Integrates with `systemctl status`, `journalctl`, and logging infrastructure.
- The update service can be triggered manually: `systemctl start update-data`

## Implementation Steps

### 1. The Update Script

```bash
#!/usr/bin/env bash
set -euo pipefail

UPSTREAM_URL="https://raw.githubusercontent.com/..."
LOCAL_FILE="$HOME/service/src/data.json"
TMP_DIR=$(mktemp -d)
trap "rm -rf $TMP_DIR" EXIT

changed=0

fetch_and_diff() {
    local url="$1" dest="$2" name="$3" tmp="$TMP_DIR/$name"
    curl -sL --fail --connect-timeout 5 --max-time 30 "$url" -o "$tmp" || { echo "ERROR: required upstream $name unavailable" >&2; return 1; }
    local old new
    old=$(sha256sum "$dest" | cut -d' ' -f1)
    new=$(sha256sum "$tmp" | cut -d' ' -f1)
    if [ "$old" != "$new" ]; then
        cp "$tmp" "$dest"; changed=1
        echo "CHANGED: $name"
    else
        echo "UNCHANGED: $name"
    fi
}

fetch_and_diff "$UPSTREAM_URL" "$LOCAL_FILE" "data.json"
# Repeat for each file...

if [ "$changed" -eq 1 ]; then
    cd /path/to/service && npm run build
    systemctl restart my-service
else
    echo "Nothing to do"
fi
```

### 2. Systemd Units

**`/etc/systemd/system/update-data.service`** (oneshot, run as service user):
```
[Unit]
Description=Update local data from upstream
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=myservice
WorkingDirectory=/opt/myservice
ExecStart=/opt/myservice/scripts/update-data.sh
SyslogIdentifier=update-data

[Install]
WantedBy=multi-user.target
```

**`/etc/systemd/system/update-data.timer`**:
```
[Unit]
Description=Daily data update timer

[Timer]
OnCalendar=daily
Persistent=true
RandomizedDelaySec=30m

[Install]
WantedBy=timers.target
```

### 3. Sudoers for Controlled Restart (if needed)

If the script runs as a non-root user and needs to restart a system service:

```
# /etc/sudoers.d/my-service-update
myuser ALL=(ALL) NOPASSWD: /usr/bin/systemctl restart my-service
```

```bash
sudo install -m 440 /tmp/sudoers-file /etc/sudoers.d/my-service-update
sudo visudo -c -f /etc/sudoers.d/my-service-update
```

### 4. Install and Enable

```bash
sudo cp update-data.service /etc/systemd/system/
sudo cp update-data.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable update-data.timer
sudo systemctl start update-data.timer
```

Verify: `systemctl status update-data.timer`

## Handling Upstream Schema Migration

Upstream data sources sometimes change their format. The update pipeline itself should not break when this happens. **Handle format changes in the consuming code, not by transforming the upstream files.**

### Pattern: Normalize Raw Rules

```typescript
// Accept both old and new formats
type RawRule = {
  queryParams: string[];
  topLevelSites?: string[];   // legacy format
  isGlobal?: boolean;         // new format (global rules)
  origins?: string[];         // new format (per-site rules)
};

// Normalize to internal canonical format
function normalizeRule(raw: RawRule): InternalRule {
  if (raw.topLevelSites) {
    return { queryParams: raw.queryParams, topLevelSites: raw.topLevelSites };
  }
  if (raw.isGlobal) {
    return { queryParams: raw.queryParams, topLevelSites: ['*'] };
  }
  return { queryParams: raw.queryParams, topLevelSites: raw.origins ?? [] };
}
```

Key principle: **do not transform the upstream file** (that creates a diff every time the update script runs). Instead, accept both formats at the type level and normalize at load time. This way the update script can literally fetch and overwrite the raw upstream JSON without any transformation step.

## Common Pitfalls

1. **Avoid embedded passwords in scripts.** The tooling will block `echo password | sudo -S`. Use a sudoers drop-in instead.
2. **Don't transform upstream files before saving** — the next run re-fetches the raw upstream and re-diffs against the local copy. If you transformed the local copy, the next run will see a "change" every time even if upstream is stable. Always keep the raw upstream format on disk.
3. **Set a reasonable schedule.** Daily is fine for curated lists (tracking params, blocklists). Hourly only if data is mission-critical and changes multiple times per day.
4. **Test the script once manually** before relying on the timer. Make sure the rebuild/restart path works end-to-end.
5. **Scheduled jobs do not inherit an interactive or sibling service environment.** A synchronizer that works manually after `source ~/.config/app.env` can fail under cron with a missing DSN or token while later pipeline stages still run. In the cron wrapper, explicitly source the fixed mode-0600 environment file with `set -a`/`set +a`, emit only a generic error when it is unavailable, and test the exact wrapper under the same lock used by cron before waiting for a scheduled cycle.
6. **Consider `WorkingDirectory`** in the service unit — `npm run build` needs to find `package.json` and `node_modules`.

## Verification

- [ ] Script fetches upstream files correctly: `bash scripts/update-data.sh`
- [ ] SHA256 diff works: run twice, first run shows "CHANGED", second shows "UNCHANGED"
- [ ] Rebuild succeeds when files change: `npm run build` or equivalent
- [ ] Service restarts: `journalctl -u update-data -f` shows clean restart
- [ ] Timer is active: `systemctl status update-data.timer`
- [ ] Timer persists across reboot: `systemctl is-enabled update-data.timer`

## Reference File

See `references/mozilla-strip-on-share-example.md` for a complete real-world implementation:
- Mozilla strip-on-share list format details and URLs
- Upstream JSON schema migration (`topLevelSites` → `isGlobal/origins`)
- TypeScript normalizeRawRule adaptation pattern
- Complete reference pipeline including script, systemd units, and sudoers configuration
