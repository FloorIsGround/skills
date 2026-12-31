# Reclaimable-Block Accounting and Multi-Host Reconciliation

Use this reference when reported storage totals conflict, the user remembers a prior cleanup, or caches/venvs/Docker make directory sizes misleading.

## 1. Prove host identity before comparing baselines

Capture together:

```bash
hostname
ip -br -4 addr
findmnt -no SOURCE,FSTYPE /
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL
df -B1 --output=size,used,avail,pcent /
```

Before saying space “grew back,” verify the historical cleanup used the same hostname/IP, root-device size, and mounts. In multi-host environments, a large machine with a separate `<bulk-mount>` and a small VM can otherwise be conflated. Session-history evidence is secondary to the live source, but it can identify which host a prior number belonged to.

## 2. Build one block-accounting view

Use one-filesystem scans so mounts do not contaminate totals:

```bash
du -x -B1 --max-depth=1 /home/$USER 2>/dev/null | sort -nr
du -x -s -B1 /home /var /usr /opt /srv /tmp 2>/dev/null
df -ih /
```

Expect gaps between `du` and `df` from protected paths, Docker storage, filesystem metadata, reserved blocks, and deleted-but-open files. Check:

```bash
lsof +L1
journalctl --disk-usage
docker system df -v
```

Do not add standalone `du` totals from overlapping or hardlinked trees.

## 3. Hardlinks: apparent size is not reclaimable size

Package managers such as uv may hardlink cached files into one or more virtual environments. A file can appear in several directory totals while occupying one set of blocks.

Inspect link counts and allocated blocks, not just logical size:

```bash
find ~/.cache/uv -type f -links +1 -printf '%n %b %p\n' | head
```

For a deterministic audit, walk the target filesystem with `lstat`, deduplicate by `(st_dev, st_ino)`, and sum `st_blocks * 512`. Track:

- `st_nlink == 1`: blocks exclusive to that tree;
- `st_nlink > 1`: blocks that may survive deletion because links exist elsewhere;
- modification windows: useful for separating recent growth from old accumulation.

Deleting only a uv cache entry with links in venvs may reclaim no corresponding data block. Deleting only one venv may likewise reclaim little. Identify all linked owners before estimating a combined cleanup.

## 4. Docker reclaim estimates

The headline `docker system df` reclaimable figure can be misleading around shared layers. Always inspect:

```bash
docker system df -v
docker image ls --format '{{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.Size}}'
docker builder du
```

For unused images, sum **UNIQUE SIZE** for images with zero container references; shared layers used by active images are not independently reclaimable. For build cache, distinguish private/reclaimable bytes from cache shared with current images. State both Docker’s headline and the conservative physical estimate.

## 5. Recent growth versus old accumulation

1. Compare same-host historical `df` snapshots (daily fleet reports, monitoring, or saved audits) with live `df`, matching hostname, root device, and filesystem size. Locate the interval where free space fell; compute the delta from the readings, not from today's directory totals.
2. Scan accessible regular files in that interval: deduplicate by `(st_dev, st_ino)`, sum `st_blocks * 512`, and group by top-level owner and file birth/ctime/mtime. Directory mtimes are insufficient. Birth time may be unavailable; ctime can change on metadata updates and mtime on in-place writes, so treat either as corroboration, not a historical byte-usage counter. Exclude mount points from one-filesystem walks.
3. When Docker is in scope, inspect `docker system df -v`, `docker image inspect <image> --format '{{.Created}} {{.Size}}'`, and `docker buildx du --format json` (newline-delimited JSON with `CreatedAt`, `Size`, `Shared`, `Reclaimable`, and build-step descriptions). Match image/cache creation to the observed `df` step change; look for package-manager cache mounts and old build generations. Do not sum BuildKit record `Size` values as physical growth: parent layers and active images overlap. If the Docker storage tree needs privileged access, label the attribution as a timing-and-magnitude inference rather than exact byte-for-byte proof.
4. Compare accessible recent unique blocks with the observed free-space delta. If they are much smaller, examine protected storage, Docker layers, filesystem metadata, and deleted-open files before blaming the largest visible home directory. Separate the cause of the **recent increase** from older baseline occupancy and from safe cleanup candidates.

## 6. Cleanup reporting

For each candidate report:

1. apparent size;
2. conservative reclaimable physical blocks;
3. active references and regeneration cost;
4. expected free space and `df` use after cleanup;
5. whether approval is required.

Use exact `df -B1` values for projections. GNU `df` computes the displayed percentage against blocks available to ordinary users, excluding ext reserved blocks, so project using the observed `used + avail` denominator rather than raw filesystem size.

Do not perform a destructive probe merely to prove reclaimability. Read-only audits remain read-only; delegated reviewers must receive the same explicit restriction, and the parent must verify both host identity and side effects before trusting their summaries.
