---
name: storage-audit
description: Use when auditing disks, database growth, and upgrades.
version: 1.2.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [devops, storage, hardware, proxmox, systems-administration]

---

# Storage Audit & Hardware Investigation

## When to Use

Use for disk-space audits, recent storage growth, evidence-based retention decisions, authorized cleanup or folder moves, database capacity planning and storage upgrades.

## Overview

Start inside the running system (VM or bare metal), then when applicable widen to the hypervisor host to understand real hardware. Keep source collection, retention analysis, destination preservation and source retirement as separate verified stages.

## Investigation Layers

### Layer 1 — Inside the guest/VM

```
# Mounted filesystems overview
df -h

# Physical/virtual block devices and partitions
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE

# Disk model info
lsblk -d -o NAME,SIZE,MODEL

# All block devices (including unpartitioned)
cat /proc/partitions
ls /dev/[sv]d* /dev/nvme* 2>/dev/null
```

If the system is a VM, it will only show virtual disks — proceed to Layer 2.

### Per-volume capacity accounting

When reporting available storage on a multi-drive host, name the exact filesystem and physical drive for every free-space figure. Show capacity, allocated usage and ordinary-user available space per volume; if giving a host total, sum distinct filesystems only and explain that separate volumes are not a shared pool. Account for ext4 reserved free blocks separately from used data. Distinguish current measurements from historical baselines and conditional post-cleanup projections. During a migration, use saved receipts and filesystem counters to explain growth without recursively rescanning the active destination; logical payload bytes are not the same as allocated usage, which can include file-allocation overhead and retained partial staging.

Good: “448 GiB free on the archive SSD, plus separately available space on the Linux root drive.” Bad: “The workstation has only 448 GiB free” based on the archive mount alone.

### Live resource use and foreground headroom

When the owner asks how much CPU migration work uses, or wants to game while it runs:

1. Measure a fresh bounded interval on the verified foreground host and relevant source host without starting another inventory, hash pass or benchmark. Use process CPU-time deltas, not lifetime-average `ps %CPU`, to answer “right now”.
2. Separate owned worker/SSH trees, shared filesystem helpers, Hermes desktop/runtime and unrelated applications. Match executable/script argv tokens and PID/start identity; exclude the diagnostic itself because embedded script names can falsely match its command line.
3. Report whole-machine CPU percentages with the sample interval and logical-CPU count; label one-core percentages separately if needed. Keep shared-driver attribution qualified and distinguish interval averages from point-in-time system counters.
4. Identify the measured competing workload before recommending relief. A wish to play is not permission to stop transfers, suspend processes, change antivirus settings or alter application configuration. Give a short workload table and a conditional gaming recommendation, not an FPS guarantee from CPU headroom alone.

Use the CPU-attribution recipe in `references/windows-curated-drive-migration.md` for Linux/Windows sampling, Steam shader compilation and memory/GPU caveats.

### Layer 2 — What's eating the space

If the question is **what changed recently**, establish the timing before ranking today's large directories: compare same-host `df` values in daily health snapshots or monitoring history, then inspect files and deployments in the interval where free space fell. A large old directory explains occupancy, not necessarily the recent jump. Use `references/reclaimable-block-accounting.md` for the time-window and Docker attribution procedure.

Run `du` at decreasing depth levels to identify the culprits:

```
du -h --max-depth=1 / 2>/dev/null | sort -rh          # top-level
du -h --max-depth=2 /chunky_dir 2>/dev/null | sort -rh | head -20
```

Common space hogs to watch for (inside home dirs):
- `~/.cache` — pip, HuggingFace, browser caches
- `~/.vscode-server` — VS Code remote server + extensions
- `~/.local` — user pip packages
- `~/.npm`, `~/.nvm`, `~/.gradle`, `~/.sdkman` — language toolchains
- `~/.lmstudio`, `~/.ollama` — local LLM model storage
- Large git repos, build artifacts, Docker images (`docker system df`)
- Minecraft/other game servers in `/srv`

System-level:
- `/var/cache/apt` — apt package cache
- `/var/log/journal` — systemd journal logs
- `/usr/local` — manual installs (CUDA, etc.)
- `/tmp/puppeteer_dev_chrome_profile-*` — temporary Chromium profiles that can accumulate during service restart storms

For browser-backed systemd services, use `references/puppeteer-systemd-storage-leaks.md` to distinguish per-document activity from per-browser-launch profiles, trace lifecycle cleanup, map Chrome processes to cgroups, and add restart/temp-directory containment.

### PostgreSQL capacity, history and retirement

Preserve the historical query granularity the user requires; aggregates are not substitutes for individual records. For example, for spatial or telemetry tracking workloads, retain historical per-entity samples alongside derived region insights unless a different policy is explicitly agreed. Measure the actual data-directory mount, heap/index growth and query workload before proposing retention or compression.

Use `references/queryable-timeseries-compression.md` for cadence-based capacity planning, scoped recovery-tested backups, privacy-safe compression benchmarks, additive cutover and old-storage retirement. Database/extension changes still require administrator access and the appropriate whole-cluster recovery gate; use `references/proxmox-vm-hardware-investigation.md` when that gate is a VM backup.

### Distinguish Docker engine storage from service-data moves

Before calling a Docker migration unfinished, query the exact daemon/context's `DockerRootDir`, resolve symlinks, and use `findmnt -T` on that exact path and the containerd data path. A daemon can still report `/var/lib/docker` after a bind-mounted move. Independently inspect container mount sources: application data may already be moved to bulk through Compose bind mounts while images, engine metadata and named volumes remain on root. Report these as separate milestones and narrow the remaining todo instead of repeating completed moves.

Good: identify bulk-backed service binds and root-backed engine/named-volume storage separately. Bad: infer no storage move occurred merely because Docker reports its default path.

### Layer 2.5 — Reclaiming Space and Moving Data

After identifying hogs, classify each candidate as **move**, **move with a stable-path shim/config update**, **delete/rebuild**, or **keep fast/local**. Do not recommend moving an entire large tree until you know whether its size is source, model weights, `.venv`, `node_modules`, build output, backups, or live state.

Before moving anything, cross-check user/system systemd absolute paths, Docker/Compose bind mounts, open files and memory maps, code/config references, bulk-mount persistence, ownership, and expected storage performance. Frequently memory-mapped models and live databases may belong on fast root storage; cold weights, datasets, experiment outputs, archives, and backups are strong bulk candidates.

For SQLite databases using WAL mode, measure the main DB, WAL/SHM, snapshots, and backups separately; compare source/destination storage latency; and keep the database plus sidecars on one local filesystem. When considering a file symlink, use the decision, isolated-runtime probe, offline migration, mount-guard, verification, and rollback workflow in `references/sqlite-wal-to-bulk-migration.md`.

**Don't delete or move without showing the user what's there first** — let them approve or flag things to keep. For a full move/verification/rollback workflow, including hardlinked virtual environments and model-weight symlinks, see `references/home-to-bulk-migration.md`. For Docker/Compose and systemd state migrations, including SQLite integrity, bind-source inspection, container write-through tests, and honest performance caveats, see `references/stateful-service-data-migration.md`.

**Cache safety quick reference:**

| Cache | Typical Size | Risk | Auto-redownload? |
|---|---|---|---|
| `~/.cache/uv` | 10-40G | None | ✅ `uv sync` re-fetches (long-lived `uv run` supervisors hold the cache lock, so `prune` waits — `--force` is safe because running venvs are already materialized and never read the cache at runtime) |
| `~/.cache/pip` | 0.5-3G | None | ✅ `pip install` re-fetches |
| `~/.local/share/pnpm` | 1-4G | None | ✅ `pnpm store prune` (leave alone if the user actively uses pnpm day-to-day) |
| `~/.vscode-server/cli/servers` | 0.7G per build, several kept | Low | ✅ Delete all but the newest `Stable-*` (mtime and `lru.json` must agree); current session unaffected |
| `~/.local/share/uv/python` | 0.3-1G per interpreter | Low | ✅ `uv python uninstall <version>` — only versions nothing uses; check `uv python list --only-installed` first |
| `~/.npm` | 0.5-5G | None | ✅ `npm install` re-fetches |
| `~/.cache/huggingface/hub/models--*` | 1-50G | Low | ✅ Re-downloads on next load |
| Docker build cache | 0-10G | None | ✅ Rebuilt on next build |
| Docker unused images | 0-30G | Low | ⚠️ Only if tag still exists remotely |
| `~/.cache/ms-playwright` | 0.5-2G | None | ✅ `playwright install` re-fetches |
| `~/.cache/puppeteer` | 0.5-2G | None | ✅ `npx puppeteer browsers install` |
| `~/.cache/mozilla` | 0.5-2G | None | ✅ Firefox profile cache (auto-regenerated) |
| `~/.vscode-server` | 4-8G | Medium | User may lose extensions/configs — ask first |
| HuggingFace model **weights** | 2-20G each | Medium | ✅ Re-downloads, but may be actively used by systemd services — **always check first** |

**Before deleting HuggingFace models, check active references:**
```bash
# Find code/config files that reference the model by org/name
grep -rl "org--model-name\|org/model-name" "$HOME" --include="*.py" --include="*.yaml" --include="*.toml" 2>/dev/null
# Check if model has open file handles
lsof | grep huggingface | head -10
```

**uv cache vs uv venvs — common concern:** `~/.cache/uv` is not the virtual-environment directory, but uv may hardlink cached package files into one or more `.venv` trees. Deleting cache entries normally does not break an existing venv because its links remain, but the cache's standalone `du` size is **not automatically reclaimable space**: multiply-linked blocks survive until their other links are removed. Conversely, deleting one hardlinked venv may reclaim much less than its apparent size. Before estimating savings, inspect link counts and deduplicate by `(device, inode)` using allocated blocks (`st_blocks * 512`).

When totals conflict, a prior cleanup may belong to a different host, or Docker/shared hardlinks may distort the apparent breakdown. Use `references/reclaimable-block-accounting.md` for identity-first baseline reconciliation, inode-safe accounting, conservative Docker estimates, recent-growth analysis, and exact post-cleanup projections.

**Before deleting migration or maintenance backups**, trace each archive's purpose through the owning host's recovery/runbook records and session history. A newer snapshot alone does not prove the original operation completed. Verify cutover, parity, retirement and restore-test milestones as applicable; inspect live service/database state, active jobs, and open archive handles without rerunning historical migration scripts. Distinguish unfinished work from a completed migration whose old baseline is retained only for recovery. Check retained copies in a separate failure domain and validate the newer archive against its recorded hash. With approval, delete only explicitly scoped files using canonical-path, regular-file, size and inode checks; read back absence and measure actual filesystem free-space gain. Preserve originals on other hosts unless separately authorized, and record any missing restore/PITR coverage honestly.

Good: establish completed migration and retained recovery copies before removing superseded workstation copies. Bad: delete a pre-cutover archive merely because a newer dated archive exists, or rerun pre-drop verification SQL against retired tables.

### Approval, evidence and completion rules

1. **Approve the concrete operation before non-cache changes.** Show the paths, sizes and risks, then obtain keep/move/delete scope. Once the owner explicitly authorizes that scope, execute within its verification gates rather than repeatedly asking for the same permission. Approval to analyze is not approval to transfer or delete; preserve unknown unique material and ask again only when the operation materially changes. Apply a mid-transfer scope correction to the actual worker before it can perform obsolete cleanup; changing only the report leaves the old operation authorized in code.
2. **Separate evidence validation from payload validation.** A selective report/code snapshot is not a full backup. Record `snapshot_hashes_verified`, current source checks, archive-member checks and restore tests separately. Do not write `source_unchanged=true` merely because local evidence hashes match; record that no source mutation was performed when that is all the evidence establishes. When native filenames or links require an archive representation, preserve deterministic reversible path mappings and original link metadata, include them in verification, and exercise the exact transport onto the actual destination filesystem before bulk execution. Distinguish byte-preserving archives from runnable applications or a redirected Windows profile; representation changes do not expand copy-only authority into source deletion or account-setting changes.
3. **Prioritize useful reclamation without dismantling provenance.** Preserve authored source, frozen revisions and failed-experiment evidence. Investigate large duplicated runtimes before tiny source duplicates, and compare original recovery points, pre-run checkpoints and post-run state separately; a later passing run does not supersede them automatically. Do not let unresolved duplicate/deletion analysis block an already-authorized intact preservation move: complete copy verification, fresh activity/source checks and source retirement provide a safe path without proving the originals redundant. When the owner excludes server/runtime files, preserve mods, worlds, configs, logs, custom code and unknown changes even inside installation directories; classify expendable files by verified content and provenance, never by the directory name alone. Keep existing mixed recovery archives intact unless member filtering is separately authorized and verified: excluding loose runtime files does not authorize stripping their archived copies or repacking recovery points. Make selective discard fail closed: require an explicit policy paired with its validator, and account for every inventoried source file in exactly one retained or authorized-discard set before cleanup. Keep reviewer KEEP/REVIEW recommendations distinct from the owner's later location/disposition authorization.
4. **Report milestones per root, not per batch.** Distinguish analysis complete, copy running, destination verified, source cleanup pending, source removal verified and application runtime tested. Reconcile the exact worker's latest output with per-root state and receipts before reporting status. Inspect the owning batch's per-root lifecycle, cleanup-result and source-readback records: an immutable copy receipt can remain at `verified_copy` with `source_deleted=false` after independently verified source removal. Treat handoff summaries and queued-root names as navigation hints, not completion evidence; resolve contradictions against the exact run's lifecycle receipts and current source readback before repeating a completion claim. Before calling a post-verification lock wait stuck, trace the cleanup path and existing child processes/logs: it may be performing a second destination rehash followed by a full source-metadata inventory without updating the copy-phase state or emitting progress. Use existing phase-start timestamps, output-file growth and bounded process CPU/I/O deltas rather than launching another scan; a live process alone does not prove forward progress. Mark older free-space readings as historical. Use lightweight status checks during a running transfer: poll its existing output, read saved state/receipts, check the destination mount and free bytes, and read back exact completed source paths. Do not start another recursive inventory or rehash merely to answer a progress question, because it competes with the transfer's disk I/O. Keep routine automated transfer heartbeats quiet; answer an actual progress request with a fresh snapshot, and surface failures, required decisions or verified completion rather than repeating every counter increment. Treat cumulative file/byte counters as snapshots, not deltas: polling and heartbeat delivery can repeat the same events. Compute throughput only from timestamped samples for the same run, root, selection policy and phase; do not divide current-root counters by batch uptime or assume the configured heartbeat interval equals the measurement interval. Treat counters as progress, not completion percentages or an ETA without a measured matching denominator: selective runtime omission changes the copy total, and copying, verification and cleanup have different costs. Tiny-file trees and large archives also have different bottlenecks. Call a folder moved only after the exact source state is read back; disclose any retained live subtree. Use measured filesystem free-space gain for reclaimed space, not copied logical bytes, and label decimal GB versus binary GiB consistently. Give the user a short changed/verified/pending summary rather than replaying the audit.
5. **Explain surprising copy totals from payload accounting.** When the owner questions a transfer's size, reconcile the exact run's saved manifest into disjoint retained and omitted byte groups before reassuring them. Show archives, world/user data and support files separately; a numerically consistent total does not establish that all retained history is necessary. Disclose when a selective move preserves whole mixed archives, including embedded runtimes, rather than producing a lean code/config bundle. Label snapshot-based final-size projections as conditional, not remaining-work measurements or completion evidence. Use the manifest reconciliation recipe in `references/windows-curated-drive-migration.md` without rescanning the live payload.

### Layer 3 — Host-side hardware (when inside a VM)

When the system is a VM on Proxmox (or similar), first identify its owning node from the live cluster/VM config and use configured read-only SSH when available; ask the user for host output only if access is absent. On that exact host inspect `lsblk`, `pvesm status`, `lvs`, `vgs`, `df`, `lspci`, and SMART to map physical disks, the VM volume, thin-pool utilization, and separate mounts. Verify a guest IP/MAC with `qm guest cmd VMID network-get-interfaces` rather than trusting its display name. An inactive cluster storage entry or a second bulk disk is not automatically capacity for the guest's existing root volume.

For capacity decisions and an explicitly authorized GPT/ext4 online resize, follow `references/proxmox-vm-hardware-investigation.md`. The guest-agent `qm guest exec` JSON `exitcode`, kernel partition size, and filesystem size must each be checked before claiming completion.

### Layer 4 — Upgrade compatibility

**SATA SSDs** — any 2.5" SATA III (6 Gbps) SSD works with any motherboard's SATA controller. 100% backward compatible. No motherboard-specific compatibility checks needed.

**NVMe on older boards (X79, etc.)**:
- Check `lspci` for an NVMe controller; absence of one does not prove that an adapter is impossible.
- A PCIe-to-M.2 adapter can work in a suitable x4/x8/x16 slot, but verify free lanes, slot wiring, firmware boot support, and physical clearance on the actual host.
- Older M.2 slots may be SATA-only or PCIe 2.0 x2; check the board specification.

**Upgrade options in order of disruption:**
1. Use verified free capacity in the VM's current Proxmox pool, leaving safe physical headroom.
2. Use an existing healthy, mounted spare disk as a second virtual disk when its performance suits the workload.
3. Add a compatible SSD or expand host storage, then grow the VM and guest filesystem.
4. Replace the boot drive with a larger one only with a cloning/recovery plan.

Research current drive and adapter prices separately in the user's actual region; do not rely on static numbers in this skill.

## Retail Research (known pitfalls)

Major retail sites (Scan, Overclockers, Ebuyer) commonly block automated access with **Cloudflare challenge pages**. Amazon may serve API errors or redirect loops.

**⚠️ ALWAYS verify the user's geography and currency** before quoting prices. Defaulting to the wrong region wastes everyone's time. Ask if unsure.

**What to try:**
- PCPartPicker — least aggressive to bots, but filters may not fully apply via URL hash
- Direct curl with a desktop User-Agent — only works on sites without Cloudflare (fewer every year)
- If search backend returns empty results (`data.web: []`), the backend (SearXNG) may be having issues — don't assume nothing exists

Do not carry forward a dated price table as a current quote. Verify live listings for the user's geography and currency before recommending a drive budget.

## Windows Read-Only Space Audits

Use `references/windows-readonly-space-audit.md` for remote metadata collection, bounded/partial scan accounting, existing WinDirStat checks, concurrent owner cleanup, and I/O-aware delegated classification.

For authorized Windows folder preservation or moves to a spare NTFS SSD, use `references/windows-curated-drive-migration.md`, especially its selective-folder section covering mount guards, native named streams, active portable apps, checksum receipts and unchanged-source deletion gates.

## Windows Remote Benchmark Safety

- Resolve Desktop through `[Environment]::GetFolderPath('Desktop')`; OneDrive redirection can make `$env:USERPROFILE\Desktop` nonexistent.
- Search the installed CrystalDiskMark `CdmResource/DiskSpd` directory before installing another diagnostic; bundled DiskSpd supports CLI throttling, QD1, unbuffered/write-through I/O and latency statistics. Inspect the exact binary's help before constructing flags.
- Smoke-test the exact remote transport with a harmless short script before starting a benchmark. Windows OpenSSH can reject long `-EncodedCommand` strings as "command line is too long"; do not assume the full Windows process-command limit survives its shell. Treat long stdin-based PowerShell execution as unproven until end-to-end output and termination are verified.
- Persist per-stage results and controller progress before stimulus, and retain them until collection succeeds. A local SSH timeout does not prove that the remote process terminated or cleanup ran. After an ambiguous timeout, inspect the owned processes and directory before any further stimulus; do not repeat the benchmark when the first run's severe-stall/abort outcome is unknown.
- Keep independent watchdogs scoped to owned child processes with PID-reuse protection, avoid unconditional unbounded `WaitForExit`, and report cleanup as unverified until the exact remote directory is read back. If recovery inspection hits an approval denial/timeout, stop and request user authorization rather than changing command syntax to bypass it.

## Common Pitfalls

1. **VM blindness.** Identify the VM's owning host and collect its read-only disk/pool evidence through configured access before drawing physical-capacity conclusions; guest `lsblk` alone cannot establish the backing hardware. Ask for host output only when access is absent.
2. **Bot-blocked retailers.** Treat a challenge or HTTP error as a failed retrieval, not evidence about the product; try another permitted retrieval route or independent listing and disclose any remaining price-verification gap.
3. **Empty web search results.** Broaden or change the query and try an independent source before concluding that no listings exist; an empty successful response proves neither product absence nor tool unavailability.
4. **Over-promising on price.** Don't give exact prices without a live verified source; give ballpark ranges and tell the user to verify at time of purchase.
5. **Confusing virtual and physical disk sizes.** A 128G VM disk may sit on a 128G physical disk, or on a 223G thin pool that's shared with other VMs. Host `lsblk` tells the real story.
6. **SATA SSD compatibility.** Every 2.5" SATA SSD is compatible with every SATA port. No need to check chipset compatibility — this is a solved standard.
7. **Moving virtual environments.** Python venv entry points and metadata commonly contain absolute paths. Delete/recreate them rather than relocating them. `uv` may hardlink packages across environments, so apparent per-directory sizes and `lsof` paths can misstate both ownership and reclaimable blocks.
8. **Moving active models blindly.** Check memory mappings and service references first. HDD-backed bulk storage can materially worsen cold load and page-fault latency even when steady-state inference is acceptable.
9. **Treating caches as archives.** Reproducible browser/package/editor caches should usually be pruned or regenerated, not moved behind fragile symlinks. Reserve bulk storage for durable models, datasets, artifacts, backups, and archives.
10. **Reorganizing service source as a storage cleanup.** Absolute systemd and Compose paths turn a cosmetic home-directory cleanup into a deployment migration. Update and verify one service at a time, or leave active code in place and move only its large data subtrees.
11. **Comparing different machines.** Before claiming storage “grew back,” match live hostname/IP, root-device size, and mounts to the historical baseline. Homelab cleanup numbers often belong to a larger host while the current target is a smaller VM.
12. **Adding overlapping `du` totals.** Hardlinked package caches and venvs can each appear large when measured alone. Never sum them without filesystem-wide inode deduplication; report conservative reclaimable blocks instead.
13. **Trusting Docker's headline reclaimable number.** Shared image/build layers can make the summary look much larger than the physical saving. Use `docker system df -v`, zero-container image `UNIQUE SIZE`, and private builder cache.
14. **Letting a read-only reviewer mutate state.** Security or storage proof does not justify temporary create/delete probes. Put the no-write boundary in every delegated prompt, reject summaries from the wrong hostname, and independently verify any claimed side effect or rollback.
15. **Untagged ≠ removed.** `docker rmi <name>` can untag an image that survives under a second tag — observed live: `debian:bookworm-slim` and `app-sandbox:bookworm-slim` shared one image ID, so removing the former left the image (and its full size) in place. Orphaned images from an older compose revision (e.g. `pgvector/pgvector:pg16` while compose references `pg15`) are common on long-lived hosts. Before pruning: list `docker images` tags, confirm no stopped containers hold them (`docker ps -a`), and `grep image:` the active compose files so you remove only what nothing references. Use explicit `docker rmi <repo:tag>` over `docker image prune -a` so the removed set is visible and reviewable.
