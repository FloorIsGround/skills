# Project Zomboid Character-State Diagnostics

Use this procedure for Build 42 character complaints such as unexplained muscle strain, pain, injuries, exercise fatigue, or a suspected mod repeatedly changing body state.

## Read-only evidence collection

1. Prefer an existing verified server backup when it is recent enough. For a live SQLite database, copy `players.db` together with any `players.db-wal` and `players.db-shm` files before opening it; copying only the main file can produce an inconsistent view.
2. Open the copied database through SQLite read-only mode, for example `sqlite3.connect("file:/tmp/players.db?mode=ro", uri=True)`. Never test a parser against the authoritative server file.
3. Enumerate tables and schemas before assuming a Build 41 layout. Build 42 multiplayer character rows commonly live in `networkPlayers`, with identity columns plus a binary `data` blob.
4. State the snapshot boundary explicitly. A saved blob proves only what was persisted at that save or shutdown; an empty queue does not disprove a queue created later or still present only in the live JVM.

## Migrating character traits between mods

1. Recall prior audits, then reread the active configuration, effective versioned `mod.info` plus common files, Workshop manifest and newest startup/runtime logs. Resolve identity from deployed metadata and official author sources, not an acronym, folder name or old repository URL. Pin public source comparisons to a commit and label them as source audits: a repository `modversion` or current Workshop page is not an installed artifact version.
2. Check exact acquisition/execution approval and reuse rights before fetching or running an absent successor or dependency. Original addon drafting, identifier manifests and mocked tests can continue without installing the third-party mod. Do not redistribute restricted source/assets; use original API-based code and permission-valid, private staged edits.
3. Create a new independent config/world/mod working copy for each native test and verify its cold rollback before launch. Preserve the canonical world, working installation, immutable archives and Workshop originals; do not hardlink mutable data. Recheck controller ownership, listeners, exact build and existing isolation, and reuse active copy/snapshot jobs. Record original/patched hashes and intentional test-only order changes.
4. Enumerate registrations programmatically, excluding commented-out definitions. Classify every legacy ID as an explicit successor mapping, semantic substitution candidate, creation-only retained state or unmapped retained state; distinguish candidates from approved mappings. Keep unknown saved IDs and counters visible and intact. Namespaces alone do not translate XP, injuries, fitness, dynamic progress or initial-grant flags; definition counts are not affected-character counts.
5. Inventory custom item full types, assets, callbacks, recipes and injectors before removing the old mod. Retain required legacy registry/item definitions and callbacks through a minimal shim, not deprecated gameplay handlers wholesale. Distinguish existing possessions from future loot generation. Verify nested player/world/container inventories, equipment references, item identity/condition/uses/modData, offline records and native post-save reload; display names and an error-free startup are not preservation proof.
6. Trace client and server initial-load hooks before selecting migration timing. Inspect character creation, delayed ticks, server commands and missing-ModData initialization separately: a successor can reset fitness or grant/remove possessions without an explicit converter. Ensure legacy definitions resolve before deserialization, then migrate before conflicting initialization or supply a validated no-grants path. Keep live migration disabled while ordering or item-definition coverage remains unverified.
7. Use validated game APIs with trusted server-side eligibility and per-character version markers, never guessed blob offsets or client-supplied target IDs. New characters receive no legacy bonuses. Add and verify destinations before removing legacy membership; preserve destinations already present. Journal before-state for both sides and successor ModData, reject same-character reentrancy, roll back partial failures, and retain an inspection-required marker if rollback fails. Prevent duplicate grants and initialization on retries.
8. Label offline conversion honestly: lazy next-join migration means startup converts no offline player. Preserve their records and legacy definitions until checked. Removing old trait behavior can precede retiring a preservation shim, but do not remove the last definitions needed to load an unmigrated character or item.
9. Validate in layers: unchanged-function reproduction, minimal correction and feature-off paths; pure/mocked regressions; bounded startup, actual save completion and graceful shutdown; then connected multiplayer and native character/inventory save-reload. Test missing IDs, new/existing/offline characters, multiple players, retries, existing destinations, failures after add/remove/init and failed rollback. Keep mock serialization and algorithm invariants separate from native persistence proof.

### More Traits to Evolving Traits World identity and initialization

- Verify installed overlays against official More Traits item `1299328280` and Evolving Traits World item `2914075159`. ETW's main ID is `EvolvingTraitsWorld`; `EvolvingTraitsWorldTraitSandbox` is optional. Re-read official requirements: installed dependencies are not necessarily enabled or version-compatible.
- The author-linked repository is `MusicManiac/EvolvingTraitsWorld`; older names can redirect. Its README points to Workshop permissions prohibiting redistribution without creator permission. Keep the private bridge original, with identifier mappings rather than bundled ETW code/assets.
- Inspect `ETW_ModData.createETWModData`/`ensureETWModData` and both authority paths in the pinned payload. The audited initializer seeds `GymTraitsSystemCounter` and calls `setInitialExerciseRegularity` when the counter is absent; that function clears existing regularity. Preserve fitness explicitly and test ordering before mapping GymGoer to GymRat.
- Check the author's current compatibility discussion against the active stack. Become Desensitized-style mods overlap ETW's Bravery System; choose one behavior owner in disposable tests rather than silently retaining competing handlers. Do not infer Build 42 multiplayer compatibility from stale snippets or generic extracted Steam banners.

## Verify Lua-to-Java API failures before patching

1. Locate the exact effective mod function and execution side. Extract the unchanged function for isolated reproduction; a failure before `sendClientCommand` cannot be repaired by changing only the server handler.
2. Inspect public names, JVM descriptors and static/instance flags from the installed JAR's class bytes. For a method-existence question, Python `zipfile.ZipFile(jar).read("zombie/characters/BodyDamage/BodyPartType.class")` plus a classfile constant-pool/method-table reader avoids acquiring a decompiler. Inspect method bodies separately when the question concerns serialization or side effects. Class signatures alone do not establish Lua exposure.
3. For the inspected B42.21 GymGoer path, `BodyPartType` exposes static `ToIndex(BodyPartType)` and instance `index()`, not `getIndex()`. Pin the installed source hash, require exactly one intended replacement site, and compare the unchanged `partType:getIndex()` failure with `BodyPartType.ToIndex(partType)`. Reject source drift rather than applying a broad replacement.
4. Check all twelve referenced muscle-part indices, command module/name and payload, repeat execution without duplicate clearing, single-player behavior, absent trait and disabled sandbox option. Label those as mocked function checks until the corrected client path and body-state synchronization run in the actual game. Disabling `MoreTraits.GymGoerNoExerciseFatigue` loses functionality and is only a mitigation.
5. Keep fitness-queue correctness separate: fixing enum conversion does not make a body-part name a valid muscle-group queue key, nor safely remove active queue entries. Follow the queue-aware design below before changing cleanup arguments.

## Derive the serializer instead of guessing offsets

1. Decompile the installed `projectzomboid.jar` for the exact game build. CFR is sufficient:

   ```bash
   uv run --with requests python -c 'print("download CFR through an approved source")'
   <bundled-java> -jar cfr.jar projectzomboid.jar --outputdir /tmp/pz-decompiled --silent true
   ```

   Inspect `IsoPlayer`, `IsoGameCharacter`, `BodyDamage`, `BodyPart`, and `Fitness`. Treat their `save(ByteBuffer)` and `load(ByteBuffer, worldVersion)` methods as the format specification.
2. Parse sequentially from a structurally identified boundary. Do not hard-code an offset learned from one character because inventory, descriptors, mods, and world version change earlier field lengths.
3. Validate candidate structures aggressively: boolean bytes must be `0` or `1`; counts must be bounded; strings must have valid lengths; health, wetness, and stiffness must be finite and within their legal ranges. Reject candidates that merely happen to contain many zero bytes.
4. Preserve body-part ordinal order from `BodyPartType`: hands, forearms, upper arms, upper/lower torso, head, neck, groin, upper/lower legs, and feet. In current Build 42 serialization, each part's stiffness is written after wetness and before the three herbal factors.
5. Parse the `Fitness` block in serializer order:
   - `stiffnessIncMap`: group string plus float
   - `stiffnessTimerMap`: group string plus integer
   - `regularityMap`: exercise string plus float
   - `bodypartToIncStiffness`: active group strings
   - `exeTimer`: exercise string plus long

   The queue keys are muscle groups such as `arms`, `legs`, `chest`, and `abs`, not individual body-part names.

## Trace every writer

Search the active workshop versions and vanilla code for the mutation chokepoints before assigning blame:

```text
setStiffness(
addStiffnessValue(
removeStiffnessValue(
exerciseRepeat(
incFutureStiffness(
setCurrentExercise(
```

Use the server's active `Mods=` list and each mod's `mod.info` ID to exclude installed-but-inactive copies. Search every compatible version directory because Workshop items often ship several build-specific implementations.

Classify the observed body pattern before proposing a patch:

- Symmetric forearms/upper arms plus upper torso and thighs/shins matches vanilla Fitness groups `arms`, `chest`, and `legs`.
- In the current vanilla implementation, the `arms` group covers forearms through upper arms but excludes hands. Zero hands alongside equal forearm/upper-arm increments is therefore stronger evidence for the vanilla queue than for a direct setter that also modifies hands.
- Equal increments across all six arm parts, including hands, can come from an arm-specific mod setter.
- A sudden value near 100 on one or two arbitrary parts fits fall-impact stiffness.
- Current body-part stiffness returning after a remedy, while group queues remain nonzero, means the remedy cleared the symptom but not the producer.

Do not convict a mod merely because it mentions fitness. Show the call that reaches `exerciseRepeat`, `incFutureStiffness`, or `setStiffness`, then match its predicted body pattern and cadence to observation.

## Vanilla delayed-stiffness behavior

Current Build 42 Fitness behavior uses ten-minute game ticks:

- New exercise stiffness waits 72 ticks, or 12 in-game hours.
- Active pending stiffness decreases by one unit per tick while `increasePain(group)` adds 2.5 stiffness to the group's body parts.
- Pending stiffness is capped at 150 units, so application can continue for 25 in-game hours after the delay, or up to 37 in-game hours from exercise to completion.

This mechanism continues while the character is idle. Ask which body parts change and whether the increase arrives in small periodic steps; those two observations distinguish it from door impacts, falls, encumbrance, and combat.

## Compare sequential snapshots

When the symptom can be cleared temporarily, use the clear as a deterministic probe rather than relying on recollection:

1. Snapshot immediately after the clear and again after the next ten-minute game tick. A body-part value of exactly `2.5` with the matching group still present in `stiffnessIncMap` and `bodypartToIncStiffness` proves one vanilla application tick occurred after the remedy.
2. Convert each pending counter to remaining game time as `counter * 10 minutes`; report each group independently because they can drain at different times.
3. Diff `regularityMap` and `exeTimer` against an earlier snapshot. A newly present exercise or a sharp regularity increase proves that exercise's `exerciseRepeat()` path ran during the interval, even when the player reports no intentional workout.
4. Cross-reference each changed exercise against `FitnessExercises.exercisesType[exercise].stiffness`. Exercise regularity identifies which action ran; pending group keys identify what that action queued. Keep these as separate claims when several exercises or old queues overlap.
5. Recheck the copied database's modification time and journal/WAL companions before calling it current. An online character can have newer in-memory state than the latest committed blob.

## Queue-removal trap and safe patch design

`Fitness.removeStiffnessValue(type)` expects a group key. Passing `UpperArm_L`, `ForeArm_R`, or another `BodyPartType.ToString(...)` does not touch queues keyed by `arms`, `legs`, `chest`, or `abs`.

Do not blindly replace those arguments with group names during active application. `removeStiffnessValue(group)` removes the increment and timer maps but does not remove the private `bodypartToIncStiffness` entry. On the next update, the active-list lookup can find no increment value and return early, leaving `onGoingStiffness()` stuck. `resetValues()` is also unsafe as a targeted remedy because it clears exercise regularity but still does not clear the active list.

Use this queue-aware patch strategy:

1. During the timer phase, when `onGoingStiffness()` is false and `getCurrentExeStiffnessTimer(group) > 0`, cancel the future queue with the correct group key.
2. During the active phase, leave the internal queue intact so it can drain. Mark the character for temporary suppression and set the affected body-part stiffness to zero on each ten-minute tick.
3. Stop suppression only when every targeted group's timer and pending increment are zero and `onGoingStiffness()` is false.
4. Synchronize changed body parts through the game's normal multiplayer body-part sync path.
5. Keep this fix separate from exercise regularity and XP state.

## Read-only live diagnostic mod

When persisted data and live symptoms disagree, instrument before patching. A diagnostic-only mod should log on `EveryTenMinutes`, and only when a value changes:

- player identity
- all four group timers and pending increments
- `onGoingStiffness()`
- stiffness for all 17 body parts
- current character state
- current timed action and exercise type, when available

A diagnostic logger must not clear strain, alter queues, or send state-changing commands. One captured recurrence should identify whether the producer is vanilla delayed Fitness, a stale exercise action, or a direct mod setter.
