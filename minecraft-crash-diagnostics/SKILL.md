---
name: minecraft-crash-diagnostics
description: Diagnose modded Minecraft crashes from logs and reports.
version: 1.0.0
author: FloorIsGround
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [minecraft, neoforge, forge, modpack, crash, modrinth, sinytra-connector, entity-nbt]
    category: gaming

---

# Minecraft Crash Diagnostics Skill

Diagnose modded Minecraft (Forge/NeoForge/Fabric-via-Connector) client and server
crashes from the artifacts players and hosts actually produce: `crash-reports/*.txt`
files and `logs/latest.log`. This skill covers forensic reading, dependency-version
mismatch checking against the Modrinth API, and entity-save NPE rescue. It does NOT
cover server administration (Crafty, pack install, JVM tuning) — that lives in
`gaming-automation-workflows`.

## When to Use

- User pastes or drops a Minecraft crash report / log file (often `crash-<ts>-client.txt`
  or `latest.log` copies) and asks "what caused this crash".
- A modpack client fails to launch (startup mod-construction failure) or crashes
  mid-gameplay (entity tick / save NPE).
- You need to know which dependency version an addon actually requires, without
  scraping web pages.

## Prerequisites

- The crash artifact. If the user pasted only the **mod-list footer** of a crash
  report, ask for the **top of the .txt** (`Description:` + stacktrace) or the **tail
  of `latest.log`** (~100 lines before `[Render thread/FATAL]`). The footer is the
  least useful part of the file.
- `curl` + Python 3 stdlib (for `scripts/modrinth_deps.py`). No API keys.
- Log files may be flagged as binary by ripgrep-style search (CRLF/multibyte): use
  `grep -a` or `read_file` instead of the content-search tool when a search returns 0.

## How to Run

1. Get the artifact, read the right section (see Quick Reference).
2. Classify: **startup failure** (mod construction) vs **runtime crash** (gameplay).
3. Follow the matching procedure below.
4. Verify the fix claim (dependency pins from Modrinth API are authoritative).

## Quick Reference

| Artifact | Where the answer lives |
|---|---|
| `crash-reports/crash-*-client.txt` | TOP: `Description:` line + first ~3 stack frames; `-- Entity being saved/ticked --` sections; `-- System Details --` for versions |
| `logs/latest.log` | TAIL: ~100 lines before `[Render thread/FATAL]`; first `ERROR` + its `Caused by:` |
| Mod-list footer (bottom of report) | Almost useless for diagnosis — only confirms installed versions |

Key rules:
- `Cowardly refusing to send event ... broken mod state` ×30 + Sodium
  "Something has gone horribly wrong" = **cascade fallout from ONE failed mod
  construction**. Find the first `ERROR: Failed to create mod instance`, fix that.
- `Error loading class:` WARN spam during startup = normal optional-class probing. Ignore.
- `Failed to create mod instance. ModID: X` + `Caused by: ClassNotFoundException`
  in a `<clinit>` = **addon/dependency version mismatch** (class removed/renamed).
- `Description: Saving entity NBT` + NPE in `addAdditionalSaveData` = entity with a
  corrupt/null field; the `-- Entity being saved --` section names type, id, coords.

## Procedure

### A. Startup mod-construction failure

1. Find the first `ERROR ... Failed to create mod instance. ModID: <X>` in latest.log
   and its `Caused by:` line.
2. If `NoClassDefFoundError`/`ClassNotFoundException` for a class in another mod's
   package (`it.hurts.sskirillss.*`, `dev.architectury.*`, etc.): the addon was
   compiled against a newer/older API than installed.
3. Check the addon's real dependency pins:
   `python3 scripts/modrinth_deps.py <addon-slug> <mc-version>` — prints each release
   with loaders and resolved dependency versions (`DepName=pin(required)`).
4. Compare pins vs installed jars (mod list in the report footer).
5. Fix, ranked: update the dependency to the pinned version → remove the broken
   addon. Prefer the CurseForge-app pack update if the instance is CurseForge-managed.

### B. Mid-gameplay entity-save NPE (world crashing every tick)

1. Note the entity type/id/coords from `-- Entity being saved --`.
2. Check the coords for oddity (e.g. y=-61 = inside the bedrock floor) — explains
   how the entity got into a broken state.
3. Identify the trigger: a mod calling `saveWithoutId()` during `baseTick` (per-tick
   force-save) converts a latent save bug into a hard crash. Mixin frames show it.
4. Rescue, backup first:
   - **Multiplayer**: kill from the server console — the server usually does NOT run
     the client-only tick path, so it can act. Do it before the chunk unloads (a
     normal chunk save hits the same NPE).
   - **Single-player**: can't /kill in-game (crashes every tick). Remove the trigger
     mod, load, `/execute positioned <x> <y> <z> run kill @e[type=<mod>:<entity>,distance=..8]`,
     then restore the mod.
   - **External**: Amulet Editor (delete entity) or NBTExplorer on the region `.mca`.
5. Report the underlying mod bug upstream (it may be unfixed in the current release —
   verify via the Modrinth version list before claiming an update exists).

### C. Fabric mods in NeoForge packs (Sinytra Connector)

- A Fabric jar loaded via Connector gets a mojmap-remapped sibling
  (`*_mapped_moj_*.jar`). `Skipping jar. File X is a Fabric mod and cannot be loaded`
  (plain jar) vs later loading the mapped jar = **the jar identity changed between
  launches**; that change can arm a previously-skipped mod as a crash trigger.
- Crash reports from Connector packs print `SINYTRA CONNECTOR IS PRESENT!` — consider
  Connector involvement before blaming mod authors.
- Connector-loaded Fabric mods are prime suspects for pathological behavior (e.g.
  force-saving entities every tick). If the pack doesn't need them, removing them is
  the cleanest fix.

## Client Connection Hangs (Non-Crash)

Not all connection failures are crashes. When a client authenticates but never joins:
- **Symptom:** Logs show "Handshake completed successfully" but no "Receiving client config" - timeout after 60s
- **Cause:** Mod channel mismatch between client and server. Even one mod at a different version breaks the 1.20.1+ config phase
- **Diagnostic:** Check if `bclib Sending Hello to Client` appears for the connecting player. If not, mod channels aren't matching
- **Fix:** Ensure client has the exact same modpack version. CurseForge launcher auto-matches; manual installs drift easily

## Pitfalls

- Diagnosing from the mod-list footer alone — the exception block is the evidence.
- Treating the "broken mod state" cascade as N separate bugs — it's one.
- Trusting "latest version exists" without checking: the installed version may BE
  current (case study 2: Friends&Foes 4.0.26 was the latest 1.21.x build; no update
  fix existed, only an upstream report + trigger removal).
- Editing worlds without a backup.
- Forgetting the trigger vs the bug distinction: removing the mod with the NPE does
  not fix the corrupt entity; removing only the trigger leaves the bomb armed for
  the next normal save.

## Verification

- [ ] Fix claim backed by the exact failing line (log line / stack frame + line number).
- [ ] Dependency claims backed by Modrinth API pins (script output), not vibes.
- [ ] Rescue path preserves the world (backup taken; entity removed, not the whole save).
- [ ] Cascade errors explained as fallout of the single root cause.

## Reference Files

- `references/neoforge-crash-case-studies.md` — Two real 2026-08-02 case studies
  (Relics/createrelicsplus startup mismatch; Tuff Golem null-home + bbs trigger) with
  exact log lines and rescue commands.
- `scripts/modrinth_deps.py` — Resolve a Modrinth project's versions + dependency
  pins (project id → slug, pinned version id → version number) from the API.
