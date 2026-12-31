# Home-to-Bulk Migration Playbook

Use this when a large home directory must be reorganized onto a secondary filesystem without breaking active services.

## Classify before moving

Put each candidate into one of four classes:

1. **Move** — cold model weights, datasets, archives, benchmark outputs, backups.
2. **Move with stable path** — data referenced by code through a fixed path; copy to bulk and leave a symlink or update the owning service/config.
3. **Delete/rebuild** — caches, virtual environments, build directories, old editor servers, package-manager downloads.
4. **Keep fast/local** — live databases, active service code, frequently memory-mapped hot models, high-random-I/O state.

Do not move a whole tree merely because it is large. Large source trees are often mostly `.venv`, `node_modules`, model weights, or build output; split those from source first.

## Discovery

```bash
du -x -h --max-depth=2 "$HOME" 2>/dev/null | sort -hr | head -50
```

For each candidate, inspect one level deeper and identify large individual files. Then cross-check all consumers:

- user and system systemd `WorkingDirectory`, `ExecStart`, `EnvironmentFile`, and absolute paths;
- Docker/Compose bind mounts;
- open files and memory mappings with `lsof +D <path>`;
- code/config references to the old path;
- filesystem type, free space, mount options, ownership, and `/etc/fstab` persistence for the bulk mount.

A move is not safe merely because no shell is currently inside the directory. Models may be memory-mapped, containers may bind-mount it, and timers may reference it only periodically.

## Duplicate-tree verification

When a destination copy may already exist, use a metadata-preserving dry comparison before deleting the source:

```bash
rsync -aHAXSni --delete /source/tree/ /bulk/tree/
```

Empty output means the trees match under rsync's size/mtime/metadata comparison. **Read the itemized output rather than trusting only a line count:** `.d..t...... ./` is only a root-directory timestamp mismatch, while `*deleting extra/` means migration scaffolding was accidentally created inside the mirror. Keep auxiliary directories (for example `_envs`) outside a destination that is intended to exactly mirror the source, then run one final real rsync to restore root metadata before requiring an empty dry run.

A changing live cache may legitimately have a newer destination file. In that case, compare complete path/size/mtime manifests, inspect every difference, and require the destination copy to be newer or a superset before deleting the old tree. For high-value data, additionally checksum representative or all files. Confirm source and destination are not the same inode/hardlink when estimating reclaimed blocks.

## Virtual environments and hardlinks

**Preferred:** preserve dependency manifests and recreate a virtual environment at its intended location. Entry-point shebangs and metadata commonly contain absolute paths, so changing the path visible to callers can break it.

**Compatibility-shim exception:** a byte-for-byte copy to another filesystem can work when the *original absolute path remains unchanged* via a symlink. Use this only when recreation is undesirable and verify the real interpreter, imports, console entry points, and service startup through the old path. The safe sequence is stop → `rsync -aHAXS` → zero-difference check → rename source for rollback → symlink the original path to bulk → exercise the workload → remove rollback copy. Do not rewrite shebangs or invoke the environment through its new physical path.

`uv` and other installers may hardlink package files across environments. Consequently:

- `du` totals for separate environments can overstate reclaimable space;
- `lsof` may display a mapped hardlink under a surprising sibling environment path;
- deleting one environment may reclaim much less than its apparent size;
- copying related trees in separate `rsync -H` operations does not preserve hardlinks *between* those trees, so bulk usage may exceed the root blocks actually reclaimed.

Before removing an apparently unused environment, stop the dependent service, verify its configured interpreter and imports, temporarily rename the candidate, exercise the real workload, and only then delete it.

## Model-weight migration

Cold or test weights are ideal bulk candidates. For a path that code expects:

1. stop the owning service if the file is open or memory-mapped;
2. `rsync -aHAX --info=progress2` to a purpose-specific bulk directory;
3. compare source and destination;
4. rename the source to a temporary rollback name;
5. create a symlink at the old path, or update the service/config explicitly;
6. restart and exercise cold load, model switching, and inference;
7. remove the rollback copy only after verification.

If bulk storage is slower HDD-backed storage, measure cold-start and page-fault behavior. Frequently served mmap models may belong on the fast root disk even when large.

## Editor/server cache cleanup

For VS Code Server, do not remove the whole tree blindly. Identify the active commit from the running `code-<commit>` process, preserve the matching `cli/servers/Stable-<commit>` directory, and remove only inactive server builds. Keep the newest installed extension version, prune superseded versions, and clear `data/CachedExtensionVSIXs` because it is redownloadable. Verify the original agent PID remains alive and exactly one intended server build remains. This reclaims space without forcing an active remote session to reinstall or disconnect.

## Containers and backups

Prefer changing declared bind mounts over symlinking paths hidden inside container trees. Keep live worlds/databases on fast storage where appropriate, while routing backups, imports, archives, model caches, and generated artifacts to bulk. Stop or quiesce writers before the final sync.

## Suggested bulk taxonomy

```text
/bulk/
├── models/
├── datasets/
├── artifacts/
├── backups/
├── archives/
├── services/
└── scratch/
```

Keep active code in a predictable home path (`~/src`, `~/services`, or `~/projects`). Reorganizing production service source is a separate migration because absolute systemd and Compose paths must be updated and verified one service at a time.

## Verification and rollback

After each move:

- confirm the bulk mount is present before service startup (`RequiresMountsFor=` where appropriate);
- verify ownership and permissions;
- start the service and execute a real health/workload check;
- inspect logs and open-file paths;
- reboot-test boot ordering for persistent services;
- retain the renamed source until the verification window closes.
