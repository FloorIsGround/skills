# NeoForge Crash Case Studies (2026-08-02)

Both from "Create World of Gears - Create 6.0.10" (MC 1.21.1, NeoForge 21.1.243,
FML 4.0.43, CurseForge instance on Windows; GPU RTX 4070 Ti, Ryzen 5600X).
The same pack also runs Sable, Iris, Vista, Sinytra Connector, C2ME, and 300+ mods.

## Case 1 — Startup: mod construction failure (createrelicsplus vs Relics version)

**Symptom:** crash ~90s after launch at the loading screen, before the main menu.
The user's first paste contained only the mod-list footer — the actual exception
lived in `logs/latest.log` (or the top of the crash report .txt).

**latest.log key lines:**
```
ERROR: Failed to create mod instance. ModID: createrelicsplus, class com.bisya.createrelicsplus.Createrelicsplus
java.lang.NoClassDefFoundError: it/hurts/sskirillss/relics/items/relics/base/WearableRelicItem
  at createrelicsplus@1.5.1/com.bisya.createrelicsplus.registry.ModItems.<clinit>(ModItems.java:17)
Caused by: java.lang.ClassNotFoundException: it.hurts.sskirillss.relics.items.relics.base.WearableRelicItem
FATAL: Failed to wait for future Mod Construction, 1 errors found
```
Then ~30 `Cowardly refusing to send event ... broken mod state` lines + Sodium
"Something has gone horribly wrong" — all cascade fallout of that ONE failure.

**Root cause:** pack shipped `relics-1.21.1-0.10.7.8.jar`; `createrelicsplus` 1.5.1
pins **Relics 0.12.7** (verified via Modrinth API: `OCJRPujW:3puaIcSu(required)` =
Relics 0.12.7, `LNytGWDc:UjX6dr61` = Create 6.0.10). The `WearableRelicItem` base
class was removed/renamed in Relics 0.11+/0.12, so the addon's `<clinit>` blows up.

**Fix:** update Relics → 0.12.7 (the pinned version) or remove the addon. Check for a
pack update in the CurseForge app first.

**Detection recipe:** `python3 scripts/modrinth_deps.py create-relics-plus 1.21.1`
→ `deps: Relics=0.12.7(required), Create=6.0.10(required), ShatterLib=ANY(required),
Architectury=ANY(required), Curios=ANY(required), creerelics-integration=ANY(optional)`.

## Case 2 — Mid-gameplay: "Saving entity NBT" NPE (Tuff Golem null home + bbs trigger)

**Symptom:** client crashes while playing (world was reachable — the startup fix
worked), every tick while the offending entity is loaded.

**crash report top:**
```
Description: Saving entity NBT
java.lang.NullPointerException: Cannot read field "x" because "home" is null
  at TuffGolemEntity.getHomePos(TuffGolemEntity.java:668)        (Friends&Foes 4.0.26)
  at TuffGolemEntity.addAdditionalSaveData(TuffGolemEntity.java:240)
  at Entity.saveWithoutId(Entity.java:1723)
  at SelectorOwner.check(SelectorOwner.java:67)                  (bbs / BBS FS v2.4, Fabric mod)
  at SelectorOwner.update(SelectorOwner.java:49)
  at LivingEntity.handler$bbs$onBaseTick(...)                    (per-tick mixin hook)
Entity being saved: friendsandfoes:tuff_golem, ID 215465, at -1267.50, -61.00, -1254.50
```

**Two bugs colliding:**
1. **Trigger — bbs (BBS FS mod, McHorse), a Fabric mod running via Sinytra Connector**
   (`bbs-2.4-1.21.1_mapped_moj_1.21.1.jar`). Its `SelectorOwner` mixin force-saves
   every LivingEntity EVERY tick. Pathological: converts any latent entity-save bug
   into a hard crash. Telling detail: the previous launch had SKIPPED the plain
   Fabric jar (`Skipping jar. File mods\bbs-2.4-1.21.1.jar is a Fabric mod and cannot
   be loaded`); the mapped jar appeared later — the jar identity change armed it.
2. **Bug — Friends&Foes `TuffGolemEntity.getHomePos()`** dereferences a null `home`
   BlockPos. This golem ended up at y=-61 (inside the bedrock floor — likely
   displaced by a Create contraption and never re-homed). F&F 4.0.26 IS the latest
   1.21.x build (checked Modrinth: only fabric builds newer, no newer neoforge) —
   no update fix exists; report upstream to Faboslav.

**Rescue (backup world first):**
- Single-player: remove the bbs jar → launch → `execute positioned -1268 -61 -1255
  run kill @e[type=friendsandfoes:tuff_golem,distance=..8]` → save → restore bbs.
- Multiplayer: kill from the server console (`kill @e[type=friendsandfoes:tuff_golem]`)
  — the server does not run the client-only tick path, so it can act; do it before
  the chunk unloads because a normal chunk save hits the same NPE.
- External: Amulet Editor (delete entity 215465) or NBTExplorer on `region/r.-3.-3.mca`.

**Prevention:** report the F&F null-home NPE upstream; question whether bbs is worth
keeping (per-tick entity save = perf cost + crash amplifier; it was originally
rejected by the loader).

## Side notes from this pack (non-fatal, worth mentioning once)

- Vista logs: "IRIS mod detected. Vista WILL have visual issues and degraded
  performance" — known Iris↔Vista incompatibility (sky visuals only).
- Sable logs: "Sable is loaded with Flywheel... extensive shader overrides" — compat
  flag, not fatal.
