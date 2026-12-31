# Project Zomboid Build 42 Map Diagnostics

Use this reference after the general SFTP triage identifies a Project Zomboid map problem. Keep physical world data, global metadata, and the M-key vector map as three separate systems.

## 1. Classify the Symptom Before Changing Files

- **Physical world failure:** wilderness where a town should be, buildings cut at a straight boundary, wrong terrain, or a void. Inspect `Map=`, bundled chunks, and saved chunks.
- **Global metadata failure:** large runs of invalid building/room meta IDs after map-order changes. Inspect and, during downtime, regenerate `map_meta.bin` and `map_zone.bin` from a verified map stack.
- **M-key vector failure:** terrain is physically correct but roads, labels, or building outlines are blank, displaced, or clipped. Inspect `worldmap.xml`, `worldmap-forest.xml`, their compiled `.bin` files, client logs, and client rendering. Chunk deletion does not repair vector assets.

A screenshot with a rectangular blank footprint while the physical town exists is a vector/visibility clue, not proof of a bad saved chunk.

## 2. Coordinate Math

Build 42 physical cells are 256 by 256 tiles:

```text
cellX = floor(tileX / 256)
cellY = floor(tileY / 256)
offsetX = tileX % 256
offsetY = tileY % 256
```

Each physical cell covers 32 by 32 saved 8-tile chunks:

```text
chunkX = cellX * 32 ... cellX * 32 + 31
chunkY = cellY * 32 ... cellY * 32 + 31
```

Compute every reported coordinate independently. Nearby-looking coordinates can cross a cell boundary, while several distant points may all be the same cell. Never infer reset scope from a screenshot alone.

## 3. Establish the Mod's Physical Cell Set

Treat `common/media/maps/<MapFolder>/*.lotheader` filenames as the physical source of truth. Parse only filenames matching `X_Y.lotheader`; descriptions and Workshop prose often retain old Build 41 coordinates.

Compare each saved `chunkdata_X_Y.bin` with the corresponding bundled file when present:

- Same size is supporting evidence, not proof, that the cell regenerated from the mod.
- Different size or an older timestamp flags a cell for in-game inspection, not automatic deletion; player edits and regeneration can change it legitimately.
- Missing cell-level data suggests it may be unvisited, but check `map/` and the rest of the host's save layout before declaring it untouched. It may generate when approached after configuration is fixed.
- If the corrected-order server has restarted and the **exact** cell's physical terrain is correct, do not reset it for reassurance. Rebuild the manifest for only reproduced defective cells at maintenance time; an earlier dry-run manifest may be stale after play.

## 4. Build a Reversible Cell Reset

Require an explicit clean-shutdown marker plus stable log before moving files; silence or stable size alone may mean an idle server. Build a deterministic manifest for the exact defective target cells across:

```text
chunkdata/chunkdata_<cellX>_<cellY>.bin
map/<chunkX>/<chunkY>.bin
metagrid/<chunkX>/<chunkY>.bin
zpop/<chunkX>/<chunkY>.bin
apop/<chunkX>/<chunkY>.bin
```

Inventory the actual save tree first because a build or host may vary names. Some Build 42 saves use flat cell files such as `metagrid/metacell_X_Y.bin`, `zpop/zpop_X_Y.bin`, and `apop/apop_X_Y.bin` rather than the nested chunk paths above; `isoregiondata/datachunk_<chunkX>_<chunkY>.bin` may also exist. Match the real paths before counting or resetting. Preserve player, vehicle, symbol, explored-map, and global-mod databases unless the task explicitly targets them.

Before moving anything:

1. Create a local archive of critical state.
2. Record path, size, and preferably SHA-256 for every archived file.
3. Create a dated remote rollback tree.
4. Move, do not permanently delete, each targeted file.
5. Verify every source is absent and every rollback target exists with the expected size.

After startup, verify the exact target cell against the bundled source and inspect the world in-game. Regeneration of one adjacent cell does not validate another.

## 5. Global Metadata Boundaries

`map_meta.bin` and `map_zone.bin` may need regeneration after changing `Map=` order. Back them up and move them aside only during downtime. Preserve:

```text
players.db
vehicles.db
servermap_symbols.bin
map_visited_server/
global_mod_data.bin
```

Regenerated metadata can fix building/room identity mismatches. It does not rewrite mod-provided M-key vector assets or remove per-player markers.

## 6. Diagnose Build 42 Vector Exports

For each affected map, compare:

- Physical cells from `*.lotheader` filenames.
- `<cell x="..." y="...">` values inside `worldmap.xml` and `worldmap-forest.xml`.
- The map's intended absolute location from known coordinates or `zoomX`/`zoomY` in `map.info`.

Old 300-tile XML beside 256-tile physical lots is a diagnostic clue, not a failure verdict. Build 42 map releases may retain the old XML as source while shipping an authoritative `worldmap.xml.bin` with magic `IGMB`, version `2`, and cell size `256`. Validate that binary before proposing conversion:

1. Parse its header and reject only unsupported version/cell-size data.
2. Reconstruct each binary point in absolute coordinates as `binaryCell * 256 + localPoint`.
3. Reconstruct each source-XML point as `xmlCell * 300 + localPoint`.
4. Compare global geometry, properties, and target cell coverage. The Build 42 compiler assigns each feature to every 256-tile cell touched by its inclusive bounding box without clipping the geometry.
5. If the feature sets and cell coverage are equivalent, leave both XML and binary alone; regenerating them cannot fix the visual symptom.

The old-to-new absolute-coordinate relationship, when conversion is genuinely needed, is:

```text
absoluteX = oldCellX * 300 + oldLocalX
absoluteY = oldCellY * 300 + oldLocalY
newCellX = floor(absoluteX / 256)
newCellY = floor(absoluteY / 256)
newLocalX = absoluteX - newCellX * 256
newLocalY = absoluteY - newCellY * 256
```

The asset loader prefers `worldmap.xml.bin` over `worldmap.xml` when both exist. Therefore an XML-only edit is inert while a binary remains, but do not remove or replace that binary until semantic comparison proves it stale. When a repair is required, distribute identical assets to clients and server through an author update or compatibility mod; ad-hoc server-only edits do not fix client rendering and can create checksum/version drift.

## 7. Test Helper-Mod Configuration Before Asset Surgery

- When Map Mod Manager is installed, explicitly select every map present in the server's active `Map=` list, apply its configuration, reconnect/reload as required by the mod, and retest the M-key map. Treat a successful visual repair here as decisive evidence against XML conversion.
- Its "found locally, not in the database" notice only describes discovery status; it does not prove the map is selected or that rendering is broken.
- Map Mod Manager does not regenerate physical chunks or player data, so keep a remaining wilderness report in the physical-world diagnostic path even if map visuals are fixed.
- Full-map visibility fixes can force `HideUnvisited=false` and `BlurUnvisited=false`, but do not replace the Map Mod Manager selection check.

Inspect helper-mod Lua when behavior remains unclear, but prioritize the reproducible configuration test over assumptions based on whether files are client-side.

## 8. Offline Object Localization Near a Stranded Player

Use this for a placed object that prevents entry, not for broad terrain regeneration. Keep diagnosis separate from a tested repair.

1. Obtain a diagnostic copy of `players.db` and all existing journal/WAL companions. Record source size/mtime before and after transfer, hash copied bytes, and run SQLite `PRAGMA quick_check` locally. Inspect `sqlite_master` and `PRAGMA table_info` before querying. In applicable B42 saves, `networkPlayers` exposes `username`, `name`, `x`, `y`, `z`, and `isDead`; select only the identity and position fields needed. A valid, individually stable copy remains a persisted-state observation, not a cold world backup.
2. Use the verified survivor position as the center of a bounded search. Compute `chunkX = floor(x / 8)` and `chunkY = floor(y / 8)` with a tool, then inspect copies of `map/<chunkX>/<chunkY>.bin` and immediate neighbors. A player standing beside an appliance can be in another chunk; never equate their saved tile with the object tile.
3. Verify the exact game's serializer before interpreting binary offsets. A local installation is usable only after comparing relevant class bytes with the hosted JAR. A seekable Paramiko SFTP file works with Python `zipfile.ZipFile`, allowing selected entries to be read without transferring the full archive:

   ```python
   import hashlib
   import zipfile

   # sftp is an already authenticated, read-only SFTP client.
   entries = (
       "zombie/iso/IsoChunk.class",
       "zombie/iso/IsoGridSquare.class",
       "zombie/iso/IsoObject.class",
       "zombie/iso/objects/IsoClothingWasher.class",
       "zombie/iso/objects/ClothingWasherLogic.class",
   )
   with sftp.open("java/projectzomboid.jar", "rb") as remote_file:
       with zipfile.ZipFile(remote_file) as remote, zipfile.ZipFile(local_jar) as local:
           for entry in entries:
               remote_bytes = remote.read(entry)
               assert remote_bytes == local.read(entry), entry
               print(entry, hashlib.sha256(remote_bytes).hexdigest())
   ```

   Discover the hosted JAR path first. Extract and decompile only the required classes into scratch storage, for example `java -jar <cfr.jar> <IsoChunk.class> --outputdir <scratch/decompiled> --silent true`. Do not launch a game/server merely to inspect class files.
4. For the verified world-version-249 layout, first validate the big-endian chunk header: byte debug flag, int world version, int total length, and long stored CRC32. The CRC covers bytes from offset 17 to EOF. The grid is traversed x-major then y-major across 8 by 8 tiles, with a long vertical-presence mask per column and variable-length square/object records. Re-derive these details for another version; do not turn them into unversioned offsets.
5. Prove object boundaries, class, tile/floor, and container state through structural parsing or an engine-backed diagnostic. Printable strings and matching class-ID byte patterns are leads, not deletion offsets: nested item payloads and variable-length subclass records can contain the same bytes. Report the containing chunk rather than inventing an exact tile when decoding is incomplete.
6. If investigating load-time cleanup, inspect exact-build event ordering and both world-update deregistration and square removal. An event name or source-level plausible hook does not establish a working repair. Require copied-save execution and relog/persistence verification before describing a cleanup as tested; do not deploy an unverified hook or binary edit as a quick fix.

## 9. Verification Checklist

- `Map=` entries are trimmed, custom maps precede vanilla, and every folder name exists exactly.
- Required tile/library mods load before dependent map mods.
- Startup reaches ready markers with no required-mod blocker.
- Invalid metadata counts are compared before and after regeneration.
- Every target coordinate maps to an explicitly handled cell.
- New saved chunks match the intended mod source closely enough to identify provenance.
- Physical terrain and M-key visuals are tested separately.
- Roads/building outlines are checked on a client with current assets.
- Rollback locations and archive hashes are retained until the user accepts the repair.
