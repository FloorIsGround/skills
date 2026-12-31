# Stateful Service Data Migration to Bulk Storage

Use this for Docker/Compose or systemd services whose persistent data must move to another filesystem without changing user-facing paths or losing state.

## Preflight

1. Confirm the destination mount is persistent, writable, executable when needed, and supports symlinks, hardlinks, xattrs, and mmap.
2. Record current service/container states, endpoints, bind mounts, ownership, file counts, and source/destination filesystem usage.
3. Identify all writers with systemd definitions, Compose labels/config, `docker inspect`, and `lsof +D`.
4. Separate bind-mounted data from Docker named volumes; moving a Compose source tree does not move named volumes.
5. Check whether the parent directory can be replaced. If `/srv` permissions prevent swapping the whole tree, keep the tiny Compose/control directory there and move only persistent data using explicit absolute bind paths.

## Controlled migration

1. Stop or quiesce the service. For Compose stacks, use `docker compose down`; for a single container, stop it gracefully with a suitable timeout.
2. If SQLite is involved, stop writers and run `PRAGMA integrity_check` against the copied database before restart.
3. Copy with metadata and sparse-file preservation:

   ```bash
   rsync -aHAXS /source/ /bulk/destination/
   rsync -aHAXSni --delete /source/ /bulk/destination/
   ```

4. If source ownership cannot be reproduced without privilege, use `--no-owner --no-group` only after confirming the container's UID/GID behavior; preserve modes and test writes afterward.
5. Update declared bind mounts to absolute bulk paths. Prefer this over relying only on Docker to resolve symlinked bind sources. A compatibility symlink at the old browsing path may still be useful.
6. Validate Compose syntax before recreation, then start/recreate the service.

## Runtime verification

Do not stop at “container is up.” Verify all of the following:

- HTTP/API health or login flow, following expected redirects;
- `docker inspect` shows each bind source on the bulk filesystem;
- a marker written *inside the container* appears at the expected host bulk path;
- database integrity and absence of permission/locking/fatal errors;
- the actual application workload or model cold load succeeds;
- final intended state is restored (for example, test a service and then leave it disabled if the user said it is inactive).

An endpoint returning 404 is not automatically a migration failure. Inspect OpenAPI, routes, or the application's known health endpoint rather than assuming `/v1/models` or `/health` exists.

## Cleanup and rollback

- Keep the renamed source until runtime verification passes.
- Remove it only after a zero-difference copy check and successful live exercise.
- Leave stable compatibility paths for absolute systemd/script references.
- Document the new physical paths, service states, restart commands, mount dependency, and any performance caveat.

## Performance caveat

Controller usability and file integrity do not prove workload latency. HDD-backed bulk storage can increase Minecraft chunk-generation latency, database random-I/O latency, and model cold-load/page-fault time. State exactly what was exercised and what was not benchmarked.
