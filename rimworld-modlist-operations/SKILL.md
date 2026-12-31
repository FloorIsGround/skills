---
name: rimworld-modlist-operations
description: "Use when managing or auditing RimWorld modlists."
version: 1.0.0
author: FloorIsGround
platforms: [linux]
---

# RimWorld Modlist Operations

## Scope and discovery

- Treat an error-inspection request as read-only. Do not Sort, Save, toggle mods, launch another game instance, generate a world or overwrite saves without permission.
- Verify the actual tool host before assuming a LAN target needs SSH. Back up saves/configuration before authorized changes. Content-mod removal can be unsafe mid-save; use a disposable test colony.
- Find the correct Steam library: often `~/.steam/debian-installation/steamapps` or `~/.local/share/Steam/steamapps`. RimWorld is `common/RimWorld`; Workshop is `workshop/content/294100`; local pinned copies can be under the game's `Mods/`.
- Linux user data commonly lives at `~/.config/unity3d/Ludeon Studios/RimWorld by Ludeon Studios/`. Configuration is `Config/ModsConfig.xml`.
- Check both legacy `Player.log` directly under user data and **`Logs/Player.log`** for newer Waylith/1.7 builds. Read the header's actual Version, Command and Log file fields rather than trusting old Steam manifest or manager metadata.
- RimSort's Linux log commonly lives at `~/.local/state/RimSort/log/RimSort.log`.

Good: identify the runtime version from the current log and snapshot that exact file.
Bad: assume the runtime is an older version from a stale manifest or conclude no log exists without checking the Logs subdirectory.

## Read-only audit workflow

1. Snapshot the live log and ModsConfig.xml to task scratch, recording source paths and hashes. Preserve originals.
2. Parse active package IDs and inventory `About/About.xml` from both Workshop and local mods. Match IDs case-insensitively, retaining duplicate candidates and their paths.
3. Collect name, package ID, supported versions, version folders, dependency alternatives, load constraints and declared incompatibilities. Apply `*ByVersion` overrides for the actual runtime. Declared metadata is not a complete runtime compatibility check.
4. Parse structured log headers such as `YYYY-MM-DD HH:MM:SS.mmm ERROR [Verse] ...`. Attach continuations and stacks to their event. Count events, not stack-frame lines. Group repeated first-line errors while retaining full context and original line numbers in the snapshot.
5. Read the earliest assembly/type-load or definition failure before interpreting cascades. Missing types, failed XML patches, invalid bodies and missing cross-references can all originate from one incompatible mod.
6. Inspect its LoadFolders.xml and the actual paths in errors. Loading old `1.5/...` patches under 1.7 together with missing API implementations is stronger evidence than unsupported-version metadata alone.
7. Examine failing symbols to establish scope. An AI think-tree failure is a localized pawn/raid risk even if the menu loads. Missing textures or hand-position warnings are not equivalent to world-generation assembly failures.
8. Re-read the live log and configuration before finalizing. State when evidence only covers startup/menu rather than world generation, simulation and save/reload.

## Attribution and reporting

- Do not blame every Harmony wrapper in the trace. Logging, XML-loading and deferred-action patches may only expose another mod's error.
- Do not declare every older-version mod broken: missing advertised support warrants review; actual loading or behavior failures warrant stronger conclusions.
- Do not attribute a lighting transpiler failure to a particular visual mod merely because both are installed. Ownership and controlled retesting are needed for causality.
- Distinguish observed errors from predicted risks. Say potential world/map generation or spawning failure, not proven save corruption without evidence.
- Report tiers: confirmed startup/API incompatibility; localized gameplay risk; functional/visual issue; cosmetic/noise. Give actionable mod names and exact failing identifiers without dumping every stack trace.
- Keep RimSort's dependency/order results distinct from the game log: correct ordering does not prove runtime compatibility.

## Authorized follow-up

Change one candidate at a time with the original list preserved. Restart fully and compare a fresh log. Verify a disposable world/map, the affected feature or pawn, simulation time and save/reload before calling the list playthrough-safe. Never silently test against the user's real colony.

## References

- [RimWorld / RimSort on Linux](references/rimworld-rimsort-setup.md) — installing, configuring, and troubleshooting RimSort on Linux (AppImage, database layout, Qt/X11 `libxcb-cursor0` fix, and GUI verification).
