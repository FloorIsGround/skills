# Curated Windows Drive Migration to Linux and Remote Storage

Use this reference when retiring or replacing a Windows drive while preserving selected projects, WSL state, credentials, documents, notes, and pictures on a Linux workstation plus remote archival storage.

## Core Model

Treat migration as a catalog-and-restore workflow, not a bulk copy:

1. Keep the Windows disk as the source of truth.
2. Use the Linux workstation for private manifests, review, active project restores, and restore tests.
3. Use remote bulk storage for encrypted cold archives and original media.
4. Inventory and approve one directory subtree at a time.
5. Never delete source data until destination verification and restore tests pass.

## Windows Known Folders and Link-Safe Archives

Resolve the account's registered known-folder path before interpreting “Documents” or “Desktop”. Read the current user's `User Shell Folders` registry values under the verified account and compare them with the conventional profile path; OneDrive redirection can leave distinct, populated trees at both locations. If both contain data, obtain scope once and preserve them in separate, source-shaped destinations rather than merging or overwriting. A copy does not authorize source deletion, OneDrive changes or known-folder redirection.

Inspect reparse points with `lstat`/`follow_symlinks=False` and `st_reparse_tag`; do not assume every reparse point is a cloud placeholder or a Python-readable symlink. WSL/LX symlinks can make `os.readlink` raise `ValueError`. Do not follow compatibility junctions into Music, Pictures or Videos, project workspace links, or virtual-environment links outside the approved source tree. For an explicitly described archive representation, open the point itself with `FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS`, capture `FSCTL_GET_REPARSE_POINT` bytes plus the original relative path/tag/metadata in checksum-verified sidecars, and check the handle's `FileStreamInfo` for unhandled data. Reject unknown/offline/encrypted content instead of silently skipping it. Probe every discovered special-point class read-only before starting the bulk copy. A raw sidecar is preserved link metadata, not an activated native link or a runnable environment; disclose that boundary.

Reuse an exercised transfer/checksum implementation through an isolated, exact-root adapter rather than changing the shared module while other jobs are running. Keep one worker per physical source disk, distinct destination subtrees and per-root receipts. Before adding a parallel job, map each source volume to its physical disk and sample the existing destination's I/O, filesystem-driver CPU and metadata load. Independent source disks do not isolate a shared NTFS destination; prefer serial or staggered work when destination metadata or driver CPU is already limiting throughput. Treat an additional worker as a controlled experiment with separate evidence, not a promised speedup. Leave interrupted staging protected for explicit resume review, and report “copy running” until independent destination verification and receipt readback succeed.

Good: preserve conventional Documents and redirected OneDrive Documents separately, with source copies and Windows settings untouched. Bad: merge the trees, traverse links into unrelated folders, silently omit unsupported points, or call an archive copy a completed profile migration.

## Establishing Windows OpenSSH Access Safely

A Windows OpenSSH server can often use the same Ed25519 client key already used for Linux hosts. Verify before changing either machine:

1. Probe ICMP and TCP 22.
2. Read the SSH banner; `OpenSSH_for_Windows_*` confirms the Windows service.
3. Check `~/.ssh/config` for a likely username and any Tailscale alias.
4. Fetch host keys over both LAN and Tailscale routes when both addresses are known.
5. Compare RSA, ECDSA, and ED25519 public keys. Exact matches strongly establish that both routes reach the same machine.
6. Test authentication with a temporary pinned `UserKnownHostsFile`; delete it immediately after the test.
7. Only after successful identity and key verification, pin the permanent host keys and add a strict SSH alias.

Recommended alias shape:

```sshconfig
Host <windows-host>
    HostName 192.0.2.15
    User <windows-user>
    Port 22
    PreferredAuthentications publickey
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    ServerAliveInterval 60
    ServerAliveCountMax 3
```

Verification must include a non-mutating remote command such as `hostname` plus `whoami`, then `ssh -G <windows-host>` to confirm the resolved hostname, user, identity file, and strict host-key policy.

## Read-Only Discovery Pass

Before transfer, record:

- Windows hostname and account scope
- `Get-Disk`, `Get-PhysicalDisk`, `Get-Partition`, and `Get-Volume` output
- Drive-letter-to-physical-disk mapping
- BitLocker and filesystem state
- Top-level C: directories and Windows user profiles
- WSL distributions from `wsl.exe --list --verbose`
- Project roots and Git worktrees
- OneDrive or other cloud-placeholder roots

Prefer streaming inventory output over SSH to the Linux workstation rather than creating discovery artifacts on the Windows source.

## Directory Classification

Assign every reviewed subtree one disposition:

| Class | Action |
|---|---|
| `active-linux` | Restore for active use on the Linux workstation |
| `archive-remote` | Preserve as encrypted cold storage |
| `secret-encrypted` | Transfer only through a dedicated encrypted path |
| `photo-originals` | Preserve originals; optionally create derivatives |
| `recreate` | Reinstall or regenerate caches, venvs, toolchains, and build outputs |
| `reference-only` | Export package/config lists without copying payloads |
| `defer` | Leave for a later drive or scope |
| `needs-user-review` | Do not transfer until ownership or sensitivity is clear |

Track preservation and source retirement separately for every root:

```text
preservation: inventoried -> approved -> copying -> destination_verified
source move:  destination_verified -> source_revalidated -> cleanup -> source_state_verified
runtime use:  preserved_files -> configured_or_reinstalled -> runtime_tested
```

Record archive readability/restore tests as separate evidence where applicable. A verified copy with source removal still pending is not a completed move, and preserved editor binaries are not a working installation. Retain immutable copy receipts; append cleanup and source-readback receipts instead of rewriting a copy receipt to imply later work occurred.

## High-Value Windows Locations

Review the relevant user profile in this order:

1. Desktop, Documents, Downloads, Pictures, Videos, and cloud-sync roots
2. Common project roots such as `C:\projects`, `C:\src`, `C:\repos`, `source\repos`, and `Documents\GitHub`
3. Identity/config paths such as `.ssh`, GPG, `.aws`, `.azure`, `.kube`, `.docker`, `.config`, `.npmrc`, `.pypirc`, Git config, `.env` files, VPN profiles, recovery codes, and agent/editor config
4. Selected `AppData\Roaming` and application-specific `AppData\Local`
5. `C:\ProgramData`, `C:\Users\Public`, custom service data, scheduled-task scripts, and local databases

Do not bulk-copy Windows, Program Files, caches, swap/hibernation files, or all AppData as part of a curated migration.

## WSL Handling

Use two complementary preservation modes:

- **Curated extraction:** stream project/config trees with tar or another Linux-aware method so symlinks, executable bits, permissions, and case survive.
- **Cold rollback export:** after approval, use `wsl.exe --export` for important distributions.

Do not copy a live `ext4.vhdx` as the sole backup. Quiesce the distro before any VHDX-level handling. Recreate `node_modules`, virtual environments, package caches, build outputs, and downloaded toolchains unless they contain unique changes.

For each Git repository, record branch, HEAD, dirty/untracked state, submodules, LFS use, and remotes with credentials redacted. Clone clean remote-backed repositories fresh. Preserve full repositories plus untracked files when work is dirty, private, or unpushed.

## Sensitive Material

Never print secret contents during inventory. Store only private or encrypted manifests of paths, sizes, permissions, and types.

Important Windows limitations:

- DPAPI and Credential Manager material may be tied to the Windows account or machine.
- EFS files require the EFS certificate/private key export.
- Browser password/cookie databases may not be portable by file copy.
- Certificate private keys require supported export procedures.
- OneDrive placeholders may not contain local bytes.

Use an encrypted deduplicating repository such as Restic for cold archives, with recovery material stored separately from the repository. Small high-sensitivity bundles can use `age` public-key encryption. Never store the only decryption secret beside the archive.

## Pictures

Preserve originals before compression. Hash originals for duplicate detection, retain timestamps and metadata, then optionally create WebP/JPEG derivatives for browsing. Strip EXIF only from sharing derivatives, not archival originals.

## Verification Gate

A successful copy command is not completion. Inspect the actual saved manifest schema and path namespace before building a verifier: `source` and `target` may be relative POSIX paths with intentionally different layouts, and payload size may be named `bytes` rather than `size`. Preserve each explicit source-to-target mapping instead of applying the controller's working directory, assuming path identity, or matching basenames. A current manifest hash matching a frozen historical digest proves that manifest is unchanged, not that today's payload files still match it. For each batch:

1. Compare source/destination counts and logical sizes.
2. Hash files where practical.
3. Validate archive integrity.
4. Restore at least one file from each encrypted archive.
5. Open representative documents and pictures.
6. Run `git status` and verify HEAD/branches/remotes for projects.
7. Test a disposable WSL import or archive listing.
8. Record skipped, locked, inaccessible, and cloud-placeholder files.
9. Run a final delta pass before drive replacement.

Do not consider a source drive replaceable until irreplaceable data has at least two verified copies outside that drive and the decryption/restore path has been tested.

## Selective Folder Moves to Another Windows NTFS SSD

- Treat an explicit complete-folder move as a preservation operation: keep all project files and generated caches when requested, rather than silently substituting a curated source-only archive. Moving editor/application payloads does not migrate their installation, shortcuts or absolute-path registrations; label the destination as preserved files unless runtime use was tested.
- Bind both live host identities, source drive mapping and destination UUID/model before writing. Inspect NTFS/hibernation state and mount normally; do not force recovery or remove hibernation data merely to get write access. Guard against an absent/replaced destination mount so a long copy cannot fill the Linux root filesystem accidentally.
- Check process executable paths, command-line references and service paths before deleting source folders, including apparently cold Downloads directories. A portable Windows Terminal/OpenConsole can run directly from Downloads. Preserve its entire exact owning subtree and parent paths without killing the session; move/delete other verified content separately. A PowerShell process-reference probe must exclude its own `$PID`, or the probe's literal source path matches its own command line and falsely blocks every cleanup.
- For Windows-resident Python streaming, use extended `\\?\` paths, strict root allowlists, canonical relative-path validation, bounded protocol records and exact payload lengths. Keep Windows OpenSSH shell command length conservative and smoke-test the exact transport first. For a Python program that exceeds the validated shell budget, compress its source with `zlib.compress`, base64-encode the compressed bytes, and use a short remote `exec(zlib.decompress(base64.b64decode(...)))` loader. Check the final command length before launching; stream bulky policy/manifest data through a separately tested stdin channel instead of embedding it in arguments. Reject reparse points, offline placeholders and EFS-encrypted files rather than following links, skipping data, hydrating cloud content or silently exporting decrypted content. Supply an `os.walk(onerror=...)` handler that raises: the default otherwise silently omits unreadable directories.
- Enumerate alternate data streams with `FindFirstStreamW`/`FindNextStreamW`, preserving their exact names and bytes. On an NTFS-3G destination with its default xattr stream interface, native named streams such as Zone.Identifier can round-trip through `user.<stream-name>` xattrs. Prove that on an owned tiny destination probe before bulk transfer. Unsupported stream types or sizes must hold the source, not be dropped. File-byte/stream preservation is not proof of ACL, birth-time, EFS, hardlink topology or installed-application parity; retain relevant original metadata in a manifest and state untested limits.
- Stream source SHA-256 values alongside file content, verify counts/lengths and source identity/size/mtime before and after each read, then independently reread destination files and streams. Keep manifests and receipts outside the copied payload. For multi-million-file trees, stream saved JSONL records through verification and cleanup instead of materializing the whole manifest as JSON dictionaries or `read_text().splitlines()`; keep memory proportional to necessary path/identity accounting, not duplicate copies of every record. Flush recovery checkpoints in bounded batches. Use an exclusive incoming directory on the same target filesystem, flush it and only rename to the final path after successful verification. Existing targets or ambiguous failures need inspection rather than overwrite/replay.
- On a mid-stream read failure, inspect the exact run's remote stderr and preserve staging/manifests before attempting recovery. Windows antivirus can reject a normal executable open with Python `OSError(errno=22)` and then remove/quarantine that exact path. Compare a bounded read-only native-file probe and matching Defender detection metadata; do not disable protection, restore quarantine, repeatedly trigger the same file, or assume the folder name proves malware. Keep the source intact and mark the run failed until an explicitly scoped resume or held-subtree decision is verified. A failed copy cannot use an earlier success receipt from another root as cleanup authority.
- Before source cleanup, independently recheck destination hashes and inventories, then compare a complete fresh source file/directory inventory to the original file IDs, sizes and mtimes. Delete only exact unchanged files and remove known empty directories deepest-first; root has depth zero, not `len(''.split('/')) == 1`. Retained live subtrees are excluded from removal, and new/unexpected files must survive. Do not use recursive wildcard deletion against a changing Downloads or project tree. Read back each exact source root/remaining subtree and measure actual volume free bytes after deletion.

Good: preserve full approved Unity trees, checksum them on the target Windows SSD, and hold only the running portable-terminal subtree in Downloads. Bad: claim a complete move while omitting ADS, skipping unreadable directories, deleting active executable trees, or treating copied editor binaries as a working reinstallation.

## Resume and finish long transfers

1. Reconcile the recorded transfer process, per-root state, manifests and receipts before launching anything. Match the worker command, run ID, root and selection policy to the active batch; a superseded batch or interrupted staging directory must not supply another run's completion evidence. If a handoff claims completion but the matched run is still copying or verifying, retain the observed unfinished milestone until its own downstream receipts and source readback establish otherwise. Reuse the exact active job; do not replay a whole batch because a session resumed or one root has no terminal receipt yet.
2. Identify whether a rejected open occurred on the source or destination before changing filename policy: `OSError(errno=22)` alone does not distinguish destination-name rejection from a source security/read failure. When the destination rejects Windows-incompatible filenames such as `nul`, preserve the bytes under deterministic safe encoded components and record exact original-to-archive paths in both the manifest and a checksum-verified mapping. Escape the encoding prefix itself to avoid collisions; cover reserved device stems/extensions, trailing dots/spaces and encoded directory ancestors. Reject traversal and unexplained destination collisions rather than normalizing or skipping names. Exercise the real offending source file through the exact SSH sender onto an owned disposable directory on the actual destination filesystem, including source-reuse and link-sidecar paths when resuming. Run both shared-transfer and resume-adapter regression suites after changing a shared path or subprocess helper; isolated encoder tests cannot establish sender, test-double or resume compatibility. Keep source filenames unchanged and treat this as an archive representation, not a runnable profile migration.
3. Reuse failed-copy staging only after independently rehashing every completed file and alternate stream against its recorded digest. Reject unknown or partial staged files rather than overwriting them. Freshly validate each reused source file's identity, size, mtime and named-stream inventory, and fail if a previously copied source path disappeared or changed. Persist completed manifest records in bounded, flushed batches so another interruption does not erase the recovery checkpoint; retain the original failure record and create a separate resume receipt.
4. Bind explicitly approved held prefixes into both the resumed-copy scope and cleanup policy. Leave their source trees intact; separate already-staged fragments into a clearly incomplete destination instead of mixing them into the selected verified copy. A hold on an unavailable executable can conservatively preserve its whole owning package, but disclose that exception. Record `all_source_except_held_prefixes` or an equivalent explicit scope: verified selected content is not proof of a complete-folder copy or completed move.
5. Separate copy-only workers from guarded source cleanup. During a bulk copy, finish local report/accounting checks or destination-only verification rather than adding another source scan. A destination-only cleanup dry run establishes destination validity, not fresh source identity or inactivity.
6. After successful copy completion, run the guarded cleanup only for roots with accepted verification receipts and current authorization. Recheck destination bytes/streams and the complete unchanged nonheld source inventory immediately before removal. Stop on changes or ambiguous cleanup results; inspect the exact remaining paths before any retry.
7. Read back each source root and every intentionally retained subtree, measure current volume free space, and update the tracker from those observations. Keep copying, verified-copy, partially moved and fully moved roots separate in the final report.

Good: reuse only independently verified completed payloads, copy the remaining selected files, and retain a blocked package at source under an explicit hold. Bad: trust staged file size alone, silently skip a quarantined file, overwrite an unknown partial, or use a selected-copy receipt to recursively remove the whole source root.

### Progress checks without competing disk I/O

1. Poll the existing tracked worker with `process_manage(action='poll', session_id=<recorded-job>)`, then read the current root's state, batch entry and receipts. Use the latest output for moving counters: a state file may record only stage transitions. Bind each sample to its run, root, selection policy and phase. Treat cumulative counters as snapshots rather than adding log rows; heartbeat delivery can repeat events already seen in a direct poll. If a bounded output preview begins mid-record, ignore that partial line and use complete records, or page the exact job's log when the missing record matters. Do not launch a replacement job or a recursive source/destination scan for a status request.
2. Reconcile receipts in lifecycle order: copy verification, guarded cleanup, then source readback. Keep copy receipts immutable; their `source_deleted: false` records the copy-time state and does not contradict a later verified cleanup receipt. Report a completed earlier root separately from the root currently copying.
3. Use bounded live checks for current claims: verify the destination mount identity, query free space with `shutil.disk_usage()` or a volume API, and check exact source-path existence with `os.path.lexists()` after asserting the remote hostname. Read the active run's stderr for reported errors. Check retained destination-root existence without rewalking or rehashing its payload; full verification belongs to the transfer gates, not every progress update.
4. Interpret the worker's counter semantics before diagnosing a stall. During resume, distinguish independent verification of reused staging, replay/source validation of prior manifest records, and newly copied files. A rising aggregate file/byte counter with `new_files: 0` can represent validated reuse rather than new payload transfer; inspect the worker's actual counter definitions before reporting a stall, fresh-copy throughput or remaining work. If it increments only after each complete file, a large archive can keep file/byte counters unchanged while bytes are still streaming. Conversely, repeated world snapshots can contain many tiny files, so rapid file-count growth with little byte growth is expected. Do not infer individual file sizes, archive identities or a proven performance bottleneck from counter jumps alone: each event can summarize many completed files. Use manifest paths/sizes to establish payload composition, and bounded I/O evidence if a bottleneck diagnosis matters. Report the latest completed-file counters as such. Use a denominator only when it belongs to the same root, selection policy and phase: an earlier whole-tree inventory includes runtime files that a selective copy may omit, and a verified-file fraction describes verification, not the whole move. For throughput, calculate `(new_counter - old_counter) / (new_sample_time - old_sample_time)` only between timestamped samples in the same run/root/policy/phase. Prefer event timestamps; otherwise label it as a rate between controller observations. Do not use process uptime that includes earlier roots or substitute the nominal heartbeat interval for actual sample times. If timing is unavailable, report counters without a rate. Do not extrapolate a large-archive byte rate across tiny-file copying or treat copy completion as an end-to-end ETA. If a stall is suspected, inspect the owned process and bounded I/O/output evidence before disturbing it.
5. Present a short snapshot: newly completed and verified roots, current root and phase with latest counters, measured source free space, and remaining verification/cleanup. Compute units explicitly (`bytes / 1024**3` for GiB, `bytes / 10**9` for GB). Distinguish logical preserved/discarded bytes from measured filesystem reclamation; neither a large copied archive nor an old free-space reading is a current reclaimed-space total.

Good: report an earlier root as source-removal verified and the current root as copying, using fresh volume free bytes. Bad: let an old copy receipt make a finished move look incomplete, call a large-file transfer stalled because completed-file counters are quiet, or compete with the active job by rescanning its trees.

### Diagnosing a slow live transfer without disturbing it

1. Bind the active run/root/policy/phase and inspect the actual producer/receiver loops for serialization, flushes, per-file metadata/ADS checks, hashing and configured throttles. Do not infer a bandwidth cap from low payload throughput alone.
2. Sample the existing pipeline for a bounded interval rather than adding a benchmark or recursive scan. On the controller, combine per-process CPU tick deltas and wait-channel samples with destination block-device counters and link state. An unprivileged `wchan` value of `0` can mean unavailable visibility, not runnable work. A receiver mostly waiting on its input pipe while the destination block device is idle points upstream, not to destination bandwidth saturation.
3. Through established strict SSH, assert Windows host identity and collect a few spaced CIM performance samples: source drive-to-disk mapping, physical-disk read rate/queue/idle time, actual Ethernet link/utilization, total CPU and the producer/sshd/Defender process CPU. Process CPU can represent multiples of one logical core; distinguish it from total-machine CPU. Set PowerShell progress output to silent to avoid irrelevant CLIXML. Do not change Defender settings or create exclusions as a diagnostic shortcut.
4. Observe newly appended complete manifest records between monotonic sample boundaries to estimate current file rate, average file size and payload rate. Avoid reading the entire multi-million-row manifest; disclose any excluded boundary record and phase changes. Whole-interface traffic is not transfer-only traffic. Keep source and controller observation windows explicit rather than assuming simultaneous counters.
5. Separate demonstrated location from hypothesized mechanism: idle disks/network plus a pipe-starved receiver establishes a producer-side per-file bottleneck, but high Defender CPU only suggests a contributor until stronger attribution exists. Millions of tiny files through a serial safety pipeline can take hours without saturating any device. Preserve all verification gates; batching/concurrency changes require a controlled, separately verified resume, not edits to a running worker or another competing source reader.

Good: distinguish source-side per-open latency from link or SSD saturation using bounded process/device evidence. Bad: blame the Windows SSD from bytes/sec alone, claim antivirus causality from CPU alone, or benchmark the same disk during an authorized preservation move.

### Attributing CPU use and gaming contention during a move

Use this bounded read-only recipe when the owner asks what the background work is consuming or wants foreground gaming headroom. Do not rescan payloads or disturb the active workers to answer it.

1. **Bind hosts and the sampling window.** Verify `hostname`, current addresses and logical CPU count on the foreground host. Resolve the established source SSH alias with `ssh -G <configured-alias>` and use strict host-key checking, batch authentication and `ClearAllForwardings=yes`. Sample relevant hosts in parallel where possible; disclose different observation windows rather than implying synchronized measurements.
2. **Measure current Linux CPU deltas.** Over roughly 5-10 seconds, sample `/proc/<pid>/stat` user/system ticks with `time.monotonic()` and `os.sysconf('SC_CLK_TCK')`. Key identities by PID plus start ticks to reject PID reuse. Take spaced intermediate samples when helpers are short-lived; include observed new-process ticks only when their start falls inside the window, and disclose that processes born and exited between observations can be missed. Derive system busy and iowait separately from `/proc/stat`, excluding guest fields already counted in user/nice time. Use `ps` only for initial discovery, not a lifetime-average answer to a current-load question.
3. **Attribute actual process trees.** Split `/proc/<pid>/cmdline` on NUL bytes and match exact script-path basenames or executable identities; propagate ownership to SSH children through parent IDs. Do not substring-search the full command line: an inline diagnostic can contain every watched script name and count itself as a transfer. Exclude the probe and its launcher, and print only safe labels/PIDs rather than potentially secret-bearing command lines. Keep copy, move and waiting-pruner groups distinct. Separate Hermes desktop processes from agent-runtime processes; these totals are not necessarily attributable to this single chat. Report `mount.ntfs` as a shared filesystem-driver cost, not proven transfer-only CPU.
4. **Normalize every reported percentage.** Compute `one_core_pct = 100 * delta_cpu_seconds / elapsed_seconds` and `whole_machine_pct = one_core_pct / logical_cpu_count`. For Linux tick deltas, first divide ticks by `SC_CLK_TCK`. Aggregate disjoint process groups in code, never add a parent group to its already-included children. Prefer whole-machine percentages for the owner-facing table; identify the denominator explicitly so a multithreaded process above 100% is not confused with host saturation. System busy also includes work not captured in the process groups, so do not force their sums to match.
5. **Sample Windows without launching another workload.** Use two `Get-Process` snapshots keyed by PID and `StartTime.Ticks`, separated by `Start-Sleep -Seconds 5`, and compute `.CPU` deltas with a common elapsed interval rather than a denominator that changes as each row is formatted. Label inaccessible processes and exited/new processes as coverage limits. Obtain logical CPU count from `[Environment]::ProcessorCount`. A `Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'"` result is a separate system-counter observation, not automatically the same interval average as process deltas. Set `$ProgressPreference='SilentlyContinue'` and emit compact JSON to avoid irrelevant CLIXML. Keep encoded PowerShell within the previously tested transport budget.
6. **Check competing desktop work and memory/GPU context.** Group processes whose names begin with `fossilize` as Steam shader-compilation workers; Linux `comm` may truncate the full executable name. Count and sum the workers instead of overlooking their many individual one-core loads. Separate other Steam activity from compilation. Read `MemAvailable` and swap totals from `/proc/meminfo`; swap occupancy alone does not prove active swapping or current pressure. When relevant, use `nvidia-smi --query-gpu=name,utilization.gpu,memory.used,memory.total --format=csv,noheader` and keep its point-in-time GPU result separate from averaged CPU measurements.
7. **Recommend against the measured bottleneck.** If shader compilation dominates and transfers are light, identify compilation as the first competing workload to let finish or consider pausing through Steam. Do not stop jobs, alter priorities or change security settings just because the owner wants to play. State what remains unchanged, qualify shared-helper costs, and avoid promising smooth gameplay from low transfer CPU alone: foreground latency also depends on memory, disk contention and the game's workload.

Good: distinguish Steam's aggregate shader load, Hermes UI/runtime, transfer trees and shared NTFS overhead using a fresh normalized sample. Bad: blame migration for all host CPU, count the diagnostic by its embedded script names, compare a one-core process percentage directly with host percentage, or claim an unrelated system-counter snapshot is the process-window average.

### Explaining a surprisingly large transfer

Use this procedure when the owner questions whether the copied byte count or retained scope makes sense. Prefer the controller's existing manifest to a new source scan or destination `du` walk.

1. **Bind the evidence.** Read the active run's state and selection code with `read_file`; confirm the source root, run, policy and manifest event schema. Inspect only a bounded manifest prefix to learn whether copied files use `size`, omissions use `source.size`, and named streams are separate records. Do not treat directory metadata sizes as payload bytes.
2. **Take a finite local snapshot.** Through `terminal` with `uv run --no-project`, stream the manifest in binary mode. Capture its initial length with `os.fstat(handle.fileno()).st_size`, stop at that byte boundary, and process only newline-terminated records wholly inside it. Ignore a trailing incomplete record while the writer is active; reject malformed complete records. This avoids loading millions of dictionaries or chasing an indefinitely growing file. Aggregate in Python and save the snapshot boundary plus compact totals, rather than repeatedly rereading the full manifest.
3. **Separate accounting sets.** Count retained file/stream records and authorized discard records independently. Group retained bytes into non-overlapping root files, archives, world/user-data trees and support/runtime remnants using the manifest's exact paths. Count distinct case copies as distinct stored files; do not subtract presumed duplicates or sum recursive parent totals with their child totals. Verify that category sums equal the processed retained total. Treat this as a prefix snapshot, not a completed inventory or a new payload hash verification.
4. **Reconcile the expected scale.** Compare the saved original inventory with observed omitted bytes and the actual exclusion policy. If equivalent runtime copies suggest a final-size estimate, state that unchanged source inventory and matching remaining runtime hashes are assumptions. Convert the same byte totals explicitly to GB and GiB. Explain whether the large size comes from whole recovery archives, repeated case worlds, or other retained content; loose-file exclusions do not strip embedded copies from archives.
5. **Answer both questions.** Give a compact content/size table, then distinguish numerical consistency from retention necessity. Say whether the operation is conservative preservation or a lean authored-work export. Do not silently broaden exclusions, deduplicate worlds, repack archives or interrupt the worker because the owner asks about size; a real scope change follows the guarded procedure below. Before a long selective transfer, make any dominant intact-archive component explicit so excluding loose runtimes is not mistaken for removing every archived copy.

Good: explain the copied total from manifest categories and disclose intact recovery archives, while labeling the projected final size conditional. Bad: reassure from a progress counter alone, call every retained byte authored work, or interpret a size question as deletion authorization.

### Changing scope while a preservation move is running

1. **Locate the real execution boundary.** Inspect the tracked job with `process_manage` and use `read_file` on its batch, current root state and any cleanup-start/cleanup-result receipts. Confirm whether it is copying, verifying or deleting; queued-root names and an absent final receipt do not establish the current stage. Record completed roots separately so the replacement cannot replay their moves.
2. **Stop only the obsolete owned worker.** At a confirmed copy-only point, check the exact PID's command line and process identity immediately before sending a graceful interrupt. On a Linux controller, inspect `/proc/<pid>/cmdline` and start identity before using `signal.SIGINT`; do not use a broad name-based kill. Confirm the controller and its owned transfer children have exited before starting another source reader. Retain immutable manifests, stderr and incomplete staging. If cleanup has already started or the result is ambiguous, reconcile exact remaining source paths against cleanup receipts before any restart; interruption is not rollback.
3. **Define a separate selection policy.** Create a new policy/batch for remaining roots rather than rewriting the interrupted run as successful. Require the named discard policy and its validator as an inseparable pair: reject either supplied alone before creating staging or starting a source reader, and retain copy-all behavior when neither is supplied. Separate disposable installations from valuable content inside them: preserve Workshop mods, configs, logs, user data, authored code and changed/unknown runtime files. Where a frozen original-copy manifest exists, validate its schema and source-to-target mapping, freeze its digest, and omit only explicitly allowed runtime paths whose fresh SHA-256 matches that baseline. Preserve files carrying named streams unless those streams also have an explicit disposition. Preserve mixed recovery archives intact unless filtering their members is separately intended and verified; loose-runtime exclusions do not remove embedded binaries.
4. **Test selection and cleanup boundaries before bulk execution.** Exercise disposable fixtures for baseline-matching runtimes, changed/unknown files, mods, configs and named streams. Exercise the real selective transport on a bounded read-only source subset containing a stock runtime, a config and a mod asset; independently reread retained destination bytes and confirm omission of only the approved runtime. Label the subset receipt as a probe so it cannot authorize full-root cleanup. These checks validate the selection/transport path, not completion of the production move.
5. **Keep preservation and authorized discard independently accountable.** Record copied and explicitly discarded files separately in a complete source manifest, binding the source root, policy and frozen baseline identifiers. Before accepting cleanup authority, reconcile canonical source paths: retained and discarded sets must be disjoint, their union must equal the complete original source-file inventory, and each set's file/byte totals must match its receipt. Compare directories and named streams separately; zero streams is an observed count, not permission to skip enumeration. Reject missing, duplicate or unexplained records rather than trusting a batch success flag. Revalidate discard path scope, baseline digest, file hash and policy during cleanup as well as copy. Require independent destination rehash plus a fresh whole-source identity inventory before exact-file deletion; a selected-destination receipt without discard accounting must never authorize removal of omitted source files. Leave the earlier staging clearly incomplete until any later disposition is separately verified.

### Reducing backup retention late in an active move

- Resolve the owner's choice into exact archives and locations; distinguish rollback tar files from loose experimental worlds and authored content. A tentative remark about unnecessary backups is not a precise deletion set. Offer an explicit seed-only option without silently dropping worlds, mods, maps, configs or evidence.
- When excluded archives are already copied and the move is near verification, prefer a separately authorized post-move prune over restarting the whole transfer. Do not unlink staged files: the active verifier and guarded cleanup still require the original full destination inventory.
- Gate a post-move pruner on terminal batch/root completion, accepted copy and cleanup receipts, exact source-absence readback and acquisition of the mover's exclusive lock. A verified-copy receipt alone is too early because cleanup rereads destination files. While waiting, read only small lifecycle state; do not add competing bulk hashes.
- Freeze an exact allowlist, per-file digests/sizes/inodes and retained-seed identity. After the move exits, validate the complete deletion set and retained seed before the first unlink; stop on changed files, symlinks, unexpected streams, mount changes or missing source-absence evidence. Use exact filenames and read back absence. Keep the historical copy receipt/manifest immutable and append a separate retention/disposition receipt so intentional removals do not masquerade as transfer corruption.
- Exercise real deletions on disposable fixtures, including protection of seed/work files, whole-set abort on changed archives, incomplete-move denial and partial-replay refusal. Launch and read back the real waiting worker before calling pruning queued; report removal only after its exact receipt and target readback. Save its process handle and evidence paths for later completion checks.

## Pitfalls

- Do not normalize Windows paths or filenames before preserving a reversible archive.
- Do not assume drive letters identify physical disks; verify with Windows disk/partition commands.
- Do not copy locked live databases without quiescing the owning application.
- Do not expose credential-bearing Git URLs in manifests.
- Do not treat compressed photos as substitutes for verified originals.
- Do not accept a new SSH host key merely because port 22 is open; compare routes/fingerprints and pin explicitly.
