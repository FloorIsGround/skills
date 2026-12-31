# Pterodactyl Read-Only Triage

## Jail paths

- SFTP root (`.`) is the container root. Game config for Project Zomboid lives under `.cache/`:
  - `.cache/Server/Zomboid.ini`, `.cache/Server/Zomboid_spawnregions.lua`
  - `steamapps/workshop/content/108600/<workshopID>/mods/<mod>/`
  - `.cache/Saves/Multiplayer/<Save>/chunkdata/`, `isoregiondata/`, `map_meta.bin`
  - `.cache/Logs/<latest>_DebugLog-server.txt`, `.cache/server-console.txt`

## Paramiko read-only pattern

- Connect with `Transport((host, port))` + password auth, then use only `listdir_attr`, `stat`, and `open(path, 'r')`.
- Install ephemerally: `uv run --with paramiko python script.py`. Never write, chmod, or restart on a live server.

## Snapshot scope before local reproduction

1. List the live save root and the host's existing archives with SFTP `listdir_attr`/`stat`; check local verified backups first. A small critical-state backup containing `players.db`, `global_mod_data.bin`, and server `.ini` can support read-only character analysis without transferring the whole world.
2. Verify the archive member names and roots before calling it a complete server copy. `tarfile.open(fileobj=sftp.open(path, 'rb'), mode='r|gz')` can cheaply inspect the first entries, but a full listing of a compressed tar over SFTP reads and decompresses the *entire* archive; budget for its full network transfer or ask before doing so. An initial `Zomboid/` save root does not establish whether the archive includes configs or Workshop mods.
3. To run locally, pair a consistent world save with matching server config, game build, enabled Workshop items and their deployed versions. Prefer a preexisting archive for exploratory work; take the final snapshot after clean shutdown because live SQLite journals and in-memory player state can diverge. Do not claim a complete/consistent copy until its contents and snapshot boundary are verified.
4. If a live read-only snapshot is useful before downtime, archive critical config, databases and journals, mod data, metadata, symbols, and explored-map files locally with restrictive permissions. Verify archive member hashes, source size/mtime before and after each copy, and `PRAGMA quick_check` on copied SQLite databases. Label it **diagnostic only**: a quiet journal, stable individual files, or quiet console cannot certify a consistent full-world rollback. Obtain a fresh stopped-server save backup and per-target copies before any reset.

## Project Zomboid B42 checks

- Mod layout per mod: `common/` + overlay (`42/` or `42.0/`). Read `common/mod.info` (`id=`, `require=`) and list `common/media/maps/` for the exact `Map=` folder name.
- Cell list per map: `common/media/maps/<MapName>/*.lotheader` gives `<cellX>_<cellY>` coverage.
- Log scan: collect all `loading <ModID>` lines and diff against `Mods=`; inspect `required mod` warnings. Separate benign absent optional directories from actual `AnimNode.Parse` XML/file failures, and separate startup bursts from runtime repetition. WaterZone warnings are usually non-fatal, not proof of healthy maps or mods.

## Save-vs-mod chunk comparison

- For each suspect cell `<x>_<y>`: check `.cache/Saves/.../chunkdata/chunkdata_<x>_<y>.bin`.
- Absent cell-level data suggests the cell may not have been visited, but check the host's other saved chunk directories before concluding it is untouched.
- Present: compare `st_size` and mtime to the mod-bundled `common/media/maps/<MapName>/chunkdata_<x>_<y>.bin` as **clues**. Player edits and regeneration change sizes; neither an older mtime nor a size mismatch proves terrain is wrong. Verify the exact cell physically in-game after the intended `Map=` order boots. Reset only a reproduced defective cell during downtime, with all of that cell's actual saved subpaths in a reversible manifest (not `chunkdata` alone).
