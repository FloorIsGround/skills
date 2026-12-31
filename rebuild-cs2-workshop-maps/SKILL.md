---
name: rebuild-cs2-workshop-maps
description: "Use when rebuilding CS2 Workshop maps. Verify playability."
version: 0.1.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [cs2, source2, workshop, vpk, vmap, hammer, decompile, rebuild]
---

# Rebuild CS2 Workshop Maps

## When to use
Use for Source2 CS2 Workshop VPK recovery, VMAP edits, dependency or compile failures, and playable rebuild verification. Success means functional playable edited output, not exact original authoring structure.

## Authority and prerequisites
Knowledge handoff or saving this skill does not authorize tool installation, map modification, compilation, game launch, publication, or service changes. Obtain task-specific authority before those actions. Local rebuild authority does not authorize publication or live deployment. The user performs gameplay testing after the work unless launching/testing is explicitly authorized.

Use `search_files` and `read_file` for local discovery, `terminal` for authorized CLI execution and hashes, and `patch` for targeted source edits. Verify actual installed Windows CS2 Workshop Tools, Hammer, GPU and lighting capabilities before promising a build. Cross-platform export does not imply a Valve compiler is available on Linux. Do not invent compiler syntax, presets or platform/GPU guarantees.

## Procedure

1. Identify the exact Workshop item, playable internal map, requested change, game mode, game build and tool build. Preserve original archives outside output directories and hash inputs/outputs. Work in private copies, never the Steam subscription cache. Separate extracted resources, editable source, compiled output and delivery staging. Completion: explicit scope and input manifest.

2. Choose the least invasive supported route: original author VMAP when available; targeted overlay/entity edit for narrow changes only when supported; full VMAP reconstruction for geometry, collision, broad logic changes or maintainable source. Repacking VPK is not compiling. Generic overlay loading does not prove full decompile/recompile. Completion: route and limitations recorded.

3. Inventory the original package and entity/I/O/dependency graph. Prefer opening the OUTER Workshop VPK in Source2Viewer GUI and navigating the inner map, retaining enclosing custom resources and game search paths. Do not blindly isolate the inner VPK: maintainer guidance warns this loses context. Extraction fallback needs demonstrably equivalent enclosing custom assets plus base-game dependency resolution; `--game` alone is not proof. Completion: resource inventory and resolution context.

4. Pin Source2Viewer release and inspect local `--help`/`--version` through `terminal`. Verified release 20.0 differs from newer live documentation: no `--vpk_create` flag; `--game` requires an existing `gameinfo.gi` FILE, not a directory; no `-o -` stdout convention; caught processing exceptions can still yield exit 0. Inspect stderr, `exceptions.txt`, completeness and actual output content regardless of status. Do not assume newer docs' exit-code-2 contract applies to 20.0. Confirm exact filters and entity dump flags in pinned help; `--all` enables full entity information where applicable. Completion: pinned help/version and extraction/export evidence.

   Documented baseline command templates, to invoke via `terminal` only when authorized and after confirming pinned help:
   - `Source2Viewer-CLI -i <map.vpk> --vpk_list`
   - `Source2Viewer-CLI -i <map.vpk> --vpk_verify`
   - `Source2Viewer-CLI -i <map.vpk> -o <extracted-dir>`
   - `Source2Viewer-CLI -i <map.vpk> -o <export-dir> -d --game <CS2>/game/csgo/gameinfo.gi`
   These templates do not override the outer-package dependency-context requirement.

5. Export editable gameplay source using GUI Decompile & Export -> VMAP. glTF is a visual/reference route, not complete gameplay reconstruction. Place source at `content/csgo_addons/<addon>/maps/<map>.vmap`, adjacent to the matching dependency folder, preserving logical paths and case. Open through that addon in official Hammer. Completion: VMAP opens with resolved resource context; this is not yet proof of compilation or playability.

6. Export an UNMODIFIED baseline first. Count entities by class and raw/parsed records. Inspect names, I/O tuples, delays, fire counts, ordering, duplicates, parameters, wildcards/special targets and template transforms. Source2Viewer 20.0 already has an I/O graph and `point_template` wires; use them. Compare collision, spawns, objectives, triggers, dynamic areas and referenced scripts/assets. Classify missing resources by provenance: original outer/inner VPK, stock game, other addons, or genuinely missing. Avoid bulk-copying game assets or silently substituting gameplay placeholders. Recover skyboxes/submaps separately when needed. Completion: baseline static audit and dependency provenance.

7. Treat lost prefab/group organization, selection names and lightmap authoring as possible unrecoverable authoring details, not automatic blockers. Prioritize playable geometry/collision, objectives, scripts, lighting and assets. Do not blindly restore `vrf_stripped_` baked-probe keys. Compile reconstructed baseline source BEFORE edits to separate export/toolchain failures from requested changes. Completion: fresh baseline compile evidence, or explicit blocker.

8. Make one logical edit at a time and keep diffs. Use the installed Hammer build dialog/generated command line, recording settings. Fast/iteration modes can skip phases; never call skipped lighting complete. Incremental/entities-only builds require supported current tools and a compatible baseline. Capture stdout, stderr, status, settings, duration and fresh output hash. A stale VPK after a failed compile is not success. Diagnose in order: environment/mounting, dependencies/source, geometry/collision, lighting/GPU, then packaging/runtime. Do not delete crucial entities or geometry just to compile. Completion: edited source diff and fresh compiled output, or exact failure evidence.

9. Treat binary patching as an isolated experiment, not a guaranteed authoring route. VRF `Resource.Serialize` explicitly says NOT PRODUCTION READY; writing KV3 does not establish engine-valid resources. Require no-op read/write/read, exact semantic diff, expected-hash and match-count guards, unchanged-entry payload hashes, rollback, and later CS2 runtime testing. Never promise generic serializer validity. For known Insanity variants, six ad outputs share a relay with gameplay startup: preserve the relay and remove only exact known ad connections IF authorized. A generic overlay has no identified ad outputs; audit child lumps and scripts too before claiming no runtime ads. Completion: guarded semantic/payload evidence and clearly pending runtime gate where applicable.

10. Track evidence gates separately: inventory/extraction; editable export/static checks; baseline compile; edited compile; actual CS2 load; gameplay test. Mark each passed, failed or not run with evidence. CRC checks, viewer rendering and successful compilation alone do not prove playable output. Manual gameplay tests must confirm the correct rebuilt output is loaded; both teams' spawns/buy zones; complete rounds, restarts and team changes; objectives; collision on critical routes, doors, ladders and breakables; bullets, grenades and materials; triggers, templates and abilities; HUD, sounds, skybox and lighting; bots/nav if required; multiplayer asset availability if intended; performance and engine errors. Completion: honest per-map gate status, with user-run tests pending if not performed.

11. Deliver input/source/output hash manifest, dependency provenance, source changes, tool versions, reproducible build instructions, logs/warnings, per-map test status and exact next step. Never present staged original maps plus overlay as rebuilt maps. Completion: reproducible handoff without unsupported playability claims.

## Pitfalls and reporting
For Linux local-addon tests, do not assume `game/csgo_addons/<addon>/pak01_dir.vpk` automatically exposes the outer package's nested map VPKs. A user-run `map_workshop minecraft_insanity_inferno de_inferno_minecraft` on build 10924 selected/mounted the addon but failed with `Failed to mount world vpk file maps/de_inferno_minecraft.vpk, file could not be found`, despite intact packed data. Check actual file visibility independently of the mount log. The next isolated layout experiment extracts the OUTER resources into that addon directory, preserving compiled `maps/*.vpk` archives and every support asset unchanged; this extraction was hash/CRC-verified, but the user-run retry also failed. `-condebug` successfully wrote `game/csgo/console.log`; it confirmed the identical world-VPK-not-found error after addon selection. The physical nested map was readable through `/proc/<cs2-pid>/root`, with matching inode/size, ruling out Steam container file invisibility. Stock gameinfo has `RestrictFlatFileAddonsToTools 1` and `UseOfficialAddons 1`. Read-only inspection of the installed Linux engine's mount routine confirmed a packed branch that gets `OFFICIAL_ADDONS` search paths and constructs `<root>/<addon>/<addon>.vpk`; shipped `csgo_community_addons/<name>/<name>_dir.vpk` split archives match that logical VPK name. A separate unchanged combined candidate was hash/CRC-verified in `game/csgo_community_addons/minecraft_insanity_inferno/minecraft_insanity_inferno_dir.vpk` with all original-named chunks. The user-run retry loaded Inferno successfully through this packed-community route; `console.log` confirmed `Spawn Server: de_inferno_minecraft`, `SV: addon='minecraft_insanity_inferno'`, and client entry into the map. This passes mounting/map-load only, not gameplay or overlay gates. A subsequent `exec insanity_mc_load.cfg` was found but produced no logged `csglitch`/abilities startup, and the user saw no ability UI. Installed `libserver.so` registers `spawn_group_load` with flag `0x4000` (cheat protection). Original Insanity loads it from `cfg/maps/<base-map>.cfg` during map startup while `main.cfg` sets `sv_cheats 0`; manual post-join exec is not verified equivalent. Before repeating any group load, enable private-test cheats explicitly if authorized and use `ent_find point_script` to distinguish an absent overlay from a script/UI failure. Preserve `cfg/maps/<exact-playable-map>.cfg` when adapting the addon: CS2 automatically requests this file before world loading, and a missing file is directly logged. Use the original pattern, `exec maps/<unique-startup-settings>.cfg` followed by exactly one `spawn_group_load csglitch`, rather than assuming a post-join exec is equivalent. Keep the settings file free of additional group loads and do not permanently enable cheats. For the Inferno candidate, those two startup files were added in an isolated `_903.vpk` chunk with an atomic directory-index replacement; all existing resource hashes/chunks and stock gameinfo were verified unchanged, and a backup index is outside the addon root. The installed startup-hook static check passes. The user subsequently confirmed that the Insanity scripts loaded and the features worked in the Inferno test, establishing user-reported functional startup for the packed-community addon plus automatic map-config hook. This does not establish full gameplay regression coverage, other-map compatibility, or published Steam UGC distribution. Reuse the same archive naming and exact-map startup-hook pattern for additional private candidates, then test each map independently. After success, do not advise also executing the old manual loader, which can duplicate groups. Distinguish this local packed-community route from a genuinely published/downloaded Steam UGC item; do not call it a full Workshop distribution test. Keep `-insecure` for private unsigned tests and do not change stock gameinfo without authorization. Keep a rollback outside the addon root, never change stock gameinfo or Workshop originals, and distinguish physical-path verification from engine acceptance.

Treat previously staged four Minecraft-themed maps plus the Insanity overlay as static-checked staging, not full source rebuilds or runtime-tested maps. Re-evaluate artifact-specific evidence in future tasks rather than inheriting a success claim.

Good usage: export and audit an unchanged baseline, verify its compilation, make a scoped source change, compile fresh output, then report CS2 load/gameplay as not run until actual testing occurs.
Bad usage: repack an original VPK with a generic overlay, see exit 0 or render it in a viewer, and label it a playable rebuilt map.

## Recovering editable Insanity JavaScript

- Inspect the `.vjs_c` resource blocks first. A script DATA block can contain ordinary JavaScript text rather than opaque bytecode; confirm the extracted resource matches the installed package before using it as an oracle.
- Preserve hash-pinned original JS and resource copies in an isolated source project. Recover rotated string tables with a narrow static arithmetic interpreter, resolve decoder aliases through lexical bindings, and rename symbols with an AST scope API. Do not regex-rewrite identifiers or execute the full gameplay source merely to decode strings.
- Retain callback order, mutable closure state, entity/template names, HUD IDs, exact strings, queue behavior and random-call consumption. Start with one faithful readable file; module splitting and gameplay fixes are separate refactors.
- Use independent original-versus-recovered VM scenarios with explicit strict CS2 API fakes, seeded randomness, state snapshots and ordered side-effect traces. Add deliberate damage/callback mutations to prove the suite detects differences. Node VM contexts are not security boundaries, and named-function entry coverage is not branch coverage or CS2 engine compatibility.
- Protect edited source from regeneration. If a concurrent edit appears, preserve it and obtain user intent before changing it. Record approved behavior changes separately and apply only those changes to the oracle in memory; never rewrite the frozen original to manufacture parity. Verify the candidate differs from the reproducible baseline only by approved changes.
- Keep JS parity, resource-build validity and in-game regression as separate gates. Do not replace a known-working map merely because readable JS parses or mocked tests pass. Preserve rollback and use a separate private candidate for engine testing.
- For an explicitly authorized plaintext-script resource-patching experiment, require DATA to be the final block with no trailing sections; prove a no-op patch is byte-identical, preserve all other blocks/prefix bytes except the total-size and DATA-length fields, then update VPK length/CRC in a new external chunk. Retained RED2 metadata describes the original compiler inputs, so label the output as a patch experiment, not an official compile. Install a separately named packed-community addon using independent copies/reflinks rather than mutable hardlinks, verify every installed entry by CRC/hash, and fully restart CS2 to avoid stale script/resource caches. A renamed addon plus matching packed script hash distinguishes the test from the original-resource baseline.

## JavaScript runtime and external integrations

- Distinguish gameplay JavaScript imported from `cs_script/point_script` from Node.js, browsers and Panorama UI JavaScript. Using Node/npm for recovery, bundling or differential tests does not grant the in-game runtime those APIs.
- Check Valve's shipped API declarations before promising capabilities. SteamDatabase mirrors them at `https://raw.githubusercontent.com/SteamDatabase/GameTracking-CS2/master/content/csgo_addons/cs_script_demo/maps/scripts/point_script.d.ts`. The examined declarations expose game callbacks, entity I/O, commands and game objects, but no HTTP/fetch/WebSocket interface. Treat direct HTTP as unsupported by the documented gameplay API, not as something axios can supply. Recheck when the game API changes.
- Pure-JavaScript dependency code can be a bundling candidate only if it uses supported language features and no unavailable Node/browser/native APIs. Compilation and in-engine validation remain required.
- For external-event-driven gameplay, propose a trusted external service that handles HTTP and delivers narrowly validated actions through an appropriate server plugin or a verified RCON/entity-I/O path. Do not promise a particular console command works until checked against the actual build and permission gates. Keep credentials outside Workshop resources, allowlist actions, and avoid passing arbitrary API response strings into server commands.

## Sources and version limits
Research provenance supplied in the knowledge handoff: checked October 5, 2026. Release-20.0 implementation is the reference for pinned behavior, not necessarily for later builds. Recheck pinned help/source when changing release.

- Map export: https://s2v.app/ValveResourceFormat/guides/exporting-maps.html
- Format support: https://s2v.app/ValveResourceFormat/guides/format-support.html
- Live CLI documentation (may be newer): https://s2v.app/ValveResourceFormat/guides/command-line.html
- Release-20.0 implementation: https://raw.githubusercontent.com/ValveResourceFormat/ValveResourceFormat/20.0/CLI/Decompiler.cs
- Maintainer dependency-context discussion: https://github.com/ValveResourceFormat/ValveResourceFormat/discussions/770
- Release 20.0: https://github.com/ValveResourceFormat/ValveResourceFormat/releases/tag/20.0
- Serializer API warning: https://s2v.app/ValveResourceFormat/api/ValveResourceFormat.Resource.html
- Valve tools installation: https://developer.valvesoftware.com/wiki/Counter-Strike_2_Workshop_Tools/Installing_and_Launching_Tools
- Valve level design: https://developer.valvesoftware.com/wiki/Counter-Strike_2_Workshop_Tools/Level_Design

The two Valve Wiki pages returned 403 during the supplied research. Verify installed-tool capabilities directly or recover authoritative documentation; never fill those gaps with guesses.

## Verification
Verify persistence by reading back this skill using `skill_view` or `read_file` at the saved path. Workflow execution is a separate task: only actual evidence can pass its compile, CS2 load and gameplay gates. Saving this knowledge is not a map rebuild or runtime test.
