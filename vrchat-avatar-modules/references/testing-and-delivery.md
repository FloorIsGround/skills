# Testing and delivery

## Keep scopes separate

| Scope | Evidence to record | Limitation |
| --- | --- | --- |
| Blender or a paint app | Source topology, UV layout, isolated cap, editable texture | Cannot validate Unity controllers or VRChat ranking |
| Unity scene | Saved descriptor, compiled materials, shape and pose checks, matched camera comparisons | A Scene view alone misses runtime animation and platform variants |
| Play Mode / Av3Emulator | Actual controls, material property blocks, local and remote clone, save/reload, resets and physics | A simulated clone cannot confirm live networking |
| Windows SDK | Performance categories, platform, build status, true local marker, hashes, textures and compiled shader stages | Prebuild estimates can disagree with a client |
| VRChat | Applied avatar and platform, performance panel, AudioLink world, mirror, headset or second viewer where tested | One local copy does not test other viewers or platforms |

### Work safely on a busy machine

Use one disposable project and one Unity process at a time. Check the project lock and memory headroom. Limit the entire editor process group including shader workers. On the original Linux workstation the batch guard used one job worker, a 1,728 MiB hard limit, no swap in that scope, a pressure check and a timeout. These values describe a tested configuration. Choose appropriate limits on another machine. Reuse verified caches where possible. Never force-close an unrelated editor. Close the editor you started and confirm its workers have exited. Keep only reproducible results and selected previews.

An illustrative guard script is `Examples/Lashes/Source/budget.py`. The older raw launch examples in earlier modules can start more workers. Use the current guard around their operations. Limit reports to the results. Avoid sharing editor logs with account data, cookies, file links or license details.

## Layered checks

1. Verify clean originals with hashes of the files at risk. Confirm a single descriptor, correct renderer paths, no missing scripts or broken links, Humanoid validity and empty test blueprint IDs. Review all reachable controls and changed animation bindings. Compare prior defaults, puppet directions, sync bit widths, ownership, saves and reset scopes.
2. Reopen the saved scene. Exercise the FX graph through all toggle states including hidden clothing with physics off and restored. Exercise gestures, contacts, marker, hat clipping and facial shapes. For paired renders fix the camera, controller time, light, eye frame and audio level. Include a repeat control and a deliberate positive change. Record both the number and location of changed pixels.
3. Exercise the actual menu in a disposable emulator. Include defaults, independent and combined switches, dial extremes and midpoints, four reset groups where present, an owner reload and a remote clone. Compare network quantization against the chosen precision. Keep emulator components out of deliverables.
4. Check the platform's SDK categories and shader compiler messages. Inspect the finished Windows file for material and mesh counts, hidden dependencies, shared arrays, desktop and stereo shader variants, lighting/region tags and texture storage. Use [texture_budget.py](../scripts/texture_budget.py) on trusted local exports only. A new scene name or shader label proves little about actual content.

## Local test or private update

**Wear it locally.** Use the official [SDK Build & Test](https://creators.vrchat.com/avatars/#local-avatar-testing) on an unlinked scene. Look under **Avatars → SDK Test Avatars → Apply**. The real test file has one enabled `VRCTestMarker` on the same object as the avatar descriptor. A normal built file can be listed but fail on Apply. Rebuild with the correct action if the marker is missing. Never forge it. When SDK and game use separate Linux and Steam Proton folders, copy only the verified test file byte for byte into the active client's Avatars folder. Refuse a conflicting entry. Keep earlier tests available for comparison.

**Update the same online avatar only when explicitly requested.** Keep the exact approved source unlinked for local tests. Derive a dedicated upload scene, retaining the verified existing blueprint ID. Check ownership in the signed-in SDK, existing Windows entry, release status, version, thumbnail and metadata. Stop for a mismatched or missing record. Never detach the ID as a workaround. A new upload intentionally starts unlinked. Use the SDK's supported upload flow, let the user handle login and rights attestations, and preserve existing visibility. [VRChat's guide](https://creators.vrchat.com/avatars/creating-your-first-avatar/) covers the upload steps. [SDK 3.10.7](https://creators.vrchat.com/releases/release-3-10-7/) introduced a world disclosure field. Recheck later releases before assuming the current requirements.

Refresh the remote record after upload. Check the same ID, owner, visibility and updated platform package. Compare the local publish build with the approved test across mesh and texture bytes. The test marker should be absent on a publish build. Ask for the in-game rank only if it is unavailable. Distinguish an exact client reading from an estimate. Record published version, platform and the user's report without recording their credentials.

## Two recurring surprises

- **SDK Good, client Medium.** Recount array mips and all cube faces. In the AvatarB example the previous 74.58 MB SDK result corresponded to 79.73 MB in-game. Repacking the face preserved the Full eyes and yielded 73.19 MiB by material count. The user then confirmed Good on the updated avatar. Only the rank was confirmed for that second measurement.
- **A marker helper starts at zero.** A zero local scale can break Unity's parent constraint initialization. The editable copy used 0.001 on each axis, with the off clip still setting zero. SDK serialization can restore zero. Test both the editable state and the saved output in an unlinked snapshot. [VRChat converts Unity constraints on load](https://creators.vrchat.com/common-components/constraints/). A raw Unity snapshot and an SDK-converted copy can behave differently. A conversion test can rewrite linked animation clips, so use an isolated project with its own copies. Check drawing, erase, off, helper bounds, head-following particles and contacts. Avoid changing production solely to clear an advisory.
