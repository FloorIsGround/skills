# Relocating a Live SQLite WAL Database to Bulk Storage

Use this when a service keeps hot state in SQLite and the user is considering moving only the database to another local mount through a symlink.

## Decide Whether Moving Is Worthwhile

Before proposing a migration, measure:

- Main DB, `-wal`, `-shm`, snapshots, and backup sizes separately.
- Free space on source and destination filesystems.
- Database workload: append frequency, FTS indexes, concurrent readers/writers, and latency sensitivity.
- Destination filesystem and storage class (`findmnt`, `lsblk -o ROTA,...`). A small hot database usually belongs on faster local storage; moving cold snapshots or archives often saves more space with less risk.
- Whether the application supports a dedicated DB path. A whole-home environment variable may relocate config, credentials, source, caches, and every profile—not just the DB.

Do not recommend moving a few hundred MiB of hot SQLite state from SSD-like storage to rotational bulk when many GiB remain free unless future growth or retention policy justifies it.

## WAL Safety Rules

SQLite WAL mode treats these as one coherent database:

- `database.db`
- `database.db-wal`
- `database.db-shm`

Keep them on the same local filesystem and in the same effective directory. Avoid NFS, SMB/CIFS, SSHFS, and uncertain FUSE mounts for multi-process WAL. Do not file-bind-mount only the main DB while sidecars remain elsewhere.

A file symlink can be viable on local Linux filesystems, but verify the exact SQLite runtime first with an isolated temporary probe: open a target DB through a symlink, keep two connections open, perform a committed write, confirm the second connection sees it, confirm WAL/SHM appear beside the target, and run `PRAGMA integrity_check`. Delete the probe afterward. Treat this as runtime evidence, not a universal promise for every VFS/platform.

## Clean Migration Sequence

1. Create an application-aware backup or use SQLite's backup API. Store a rollback copy separately.
2. Stop every writer and reader: service, gateway, dashboard, CLI/TUI clients, workers, cron processes, and ad-hoc agents.
3. Verify no process still has the DB, WAL, or SHM open.
4. Offline, run a final WAL checkpoint (`PRAGMA wal_checkpoint(TRUNCATE)`) and `PRAGMA integrity_check`.
5. Move the coherent database to a private directory on the destination. Do not copy only the main DB while the service is live; committed pages may exist only in WAL.
6. Create an absolute symlink at the application's expected DB path. Preserve ownership and restrictive permissions.
7. Add a startup guard that proves the destination is genuinely mounted and writable. This is especially important for `nofail` mounts; an empty mountpoint directory is not proof that the bulk filesystem is present.
8. Restart and verify application statistics, a known search/read, a fresh durable write, resume/reopen behavior, WAL/SHM placement, integrity, and service logs.
9. Keep the original offline copy until multiple restarts and normal writes have succeeded. Document a rollback that stops writers, removes the symlink, restores the original file, and rechecks integrity.

## Hermes-Specific Notes

Hermes's canonical session store is `<HERMES_HOME>/state.db`; normal components derive it from `get_hermes_home()`. `HERMES_HOME` is a whole-profile relocation mechanism, not a session-DB-only setting. Although `SessionDB(db_path=...)` exists internally, patching individual call sites is more fragile than a transparent filesystem-level relocation.

For a default-profile file symlink, verify that:

- Hermes and SQLite place `state.db-wal` and `state.db-shm` beside the resolved bulk target.
- Gateway startup cannot race an unavailable bulk mount.
- Pre-update snapshots and backup retention are measured separately; they may remain on root and can exceed the live DB.
- File-safety guards, updates, restores, profile tools, session search, and dashboard reads still follow the symlink correctly.

Useful post-migration checks include `hermes sessions stats`, a known `session_search`, a newly persisted message, a session resume, open-handle inspection, and an integrity check.

## Common Pitfalls

- Moving a live `database.db` without its uncheckpointed WAL.
- Assuming a symlink redirects sidecars without testing the deployed SQLite/VFS.
- Separating main DB and WAL/SHM across filesystems.
- Moving hot FTS-backed state to slower bulk storage for negligible savings.
- Ignoring larger cold snapshots, update backups, or archives on the source disk.
- Letting a service start against a dangling symlink or an unmounted empty directory.
- Switching an entire application home when only one DB was intended to move.
