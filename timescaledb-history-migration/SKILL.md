---
name: timescaledb-history-migration
description: Use when migrating PostgreSQL history to TimescaleDB.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [postgresql, timescaledb, storage, migration, backup]
    related_skills: [storage-audit]
---

# TimescaleDB history migrations

## When to Use

Use for full-snapshot migration evaluations, Hypercore columnstore sizing,
or backup/restore validation before production cutover. Load `storage-audit`
for disk-headroom and source capacity checks.

## Procedure

- Establish source row counts, date ranges, schema/index sizes and backup/PITR coverage first. An isolated, access-controlled, anonymized export is safer for a full-data performance test than changing the source database. Keep the export snapshot consistent and do not expose identifiers in logs.
- Benchmark the **same** test hypertable before/after converting chunks; otherwise index differences masquerade as compression. Record heap/index/total bytes and row counts. Add source row ID as a provenance column if migration fidelity requires it, but confirm the intended production PK is unique without that extra ID.
- Set `segmentby` to common exact filters (e.g. server/world/player) and `orderby` to time descending. For recent-per-player queries, compare actual `EXPLAIN ANALYZE` plans. Full-table analytics may still take seconds; pre-aggregate heavy insights.
- One-year `add_columnstore_policy(..., after => INTERVAL '1 year')` compresses only chunks older than one year; manually converting all chunks in an *offline benchmark* measures the eventual cold-data footprint, not immediate production savings. Do not confuse columnstore policies with retention; avoid a retention policy when historical samples must stay queryable.
- Compare per-month/world counts, source-ID sums and a per-row-content hash reduction before conversion, after conversion and after restore. An XOR hash is probabilistic, not a cryptographic proof; for smaller subsets also run two-way `EXCEPT ALL`. Check source duplicate keys when the target unique index differs.
- Test same-version logical backup/restore using `pg_dump -Fc`, create extension in the new database, call `timescaledb_pre_restore()` before `pg_restore`, restore **without `-j`** (TimescaleDB docs disallow parallel restore), then call `timescaledb_post_restore()` **in a separate successful command**. Verify `SHOW timescaledb.restoring` is `off` from a new connection plus query row count and compressed-chunk count. A failed later statement in the same multi-statement `psql -c` can roll back `post_restore`, leaving chunks invisible even though their storage exists.
- An offline restore is not a production cutover. Before production install/migration, separately plan backup/PITR, extension availability, disk headroom, collector continuity, incremental backfill/dual-write reconciliation, API query rewrites, validation and rollback. PostgreSQL native-partitioned parents cannot simply be converted in place to Timescale hypertables; plan a new target table.
- A whole-VM backup of a running PostgreSQL cluster must be recovery-tested, not just hashed: restore both OS and PGDATA disks on an isolated VM, remove its network NIC and disable autostart *before booting*, then verify PostgreSQL recovery, database inventory, table counts and extension availability through the QEMU guest agent. Verify no duplicate LAN interface exists; shut the clone down afterward. A snapshot is point-in-time, not PITR.
- For an incremental mirror during historical backfill, attach the legacy source ID in the same transaction when the collector writes legacy first. Otherwise samples ingested after the final month's snapshot remain indefinitely provenance-NULL and count reconciliation becomes a moving target. Test source-first, native-only, and late-provenance conflict paths; preserve true native-only rows. Keep a disk headroom check and explicit rollback while backfill runs.
- Before an API read cutover, execute the *actual opt-in SQL* through the application's own database role. The migration owner may see the new schema while a read-only API role lacks `USAGE ON SCHEMA` and `SELECT ON` the new hypertable; grant only those privileges, read them back as the API role, and test both endpoint query shapes before changing the runtime flag.
- Stage an explicit, reversible read flag separately from code deployment: keep legacy the default until full-history signatures pass, then use a narrow systemd drop-in for the API and restart. Verify the live process inherited the flag, compare authenticated response digests before/after on a stable historical player, read back billing units (including 404/zero-unit behavior), and rerun full-history signatures after cutover. Retain both source tables and the transactional mirror until a separately tested writer transition; enabling Timescale *reads* does not make it the primary writer.
- For the final writer transition, stop the bounded timer, swap a tested direct-hypertable writer, run one live collection, and verify the old tables freeze while the target advances. A source-versus-target signature query and a second direct-only census must share a repeatable-read snapshot; minute-by-minute collector writes otherwise create a false v2-only count mismatch. Do not assume provenance NULL means data loss after the switch: new direct rows have no legacy ID by design.
- Before dropping redundant source tables, make a *fresh post-writer-cutover* whole-cluster backup, copy it to a separate failure domain, hash all copies, restore an isolated NIC-less clone, and execute the exact guarded DROP transaction there. Check the retained hypertable count and API health, then shut down and remove temporary restore VMs to reclaim their large disk allocations while preserving the archives. On production, drop dependent views and mirror in one no-CASCADE transaction with a short lock timeout, then verify free space and live writes. A removed source table means the old API flag is no longer a rollback: plan forward fixes and a recurring backup/PITR path for post-snapshot writes.
