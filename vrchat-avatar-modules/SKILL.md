---
name: vrchat-avatar-modules
author: FloorIsGround
description: "Port, optimize or debug a private Unity VRChat avatar using the AvatarA and AvatarB patterns. Use for SDK migration, fidelity and performance checks, GoGo Loco, expression menus, color radials, matching fur and tails, baked avatar lighting, AudioLink, animated iris textures, sheer bangs, lashes, Build & Test or a discrepancy between SDK and client ratings."
---

# VRChat avatar modules

Work on a private, reversible copy. Pick the requested feature and its prerequisites. Keep the rest of the avatar stable.

1. Identify the target, current platform, source scene and intended change. In the AvatarBase example layout, a local module map at `Examples/Modules/README.md` lists the exact scenes, code entry points, limits and evidence. Elsewhere, inspect the user's own files. These controls and material names are examples from one project.
2. Record the avatar's saved menu, parameters, active FX controller, renderer paths, material slots, animation bindings, mesh attributes and SDK counters. Capture a default view and a stress case such as a blink, cap, bent knee or dark room. Decide which defaults, toggles and shape deltas must survive.
3. Clone the assets that the change will edit. Saving a scene under a new name leaves its referenced assets shared. Keep test scenes unlinked. Respect the applicable creator and add-on licenses. Never package licensed artwork, avatar bundles, account identifiers or personal material into a reusable skill.
4. Read the relevant recipe below. Implement only its needed parts. Preserve a working fallback and reject ambiguous material, rig or UV mappings. Compare exact bytes for claims of lossless data, rendered pixels for appearance and in-client results for the actual performance rank.
5. Report what the user can try, the rollback path and which checks ran in Unity, an emulator, the SDK and VRChat. A private online upload still requires the user's explicit request. Use the official SDK and leave personal rights attestations to the user.

## Choose a recipe

| Goal | Open |
| --- | --- |
| Bring an older project forward, preserve likeness, budget geometry, physics, particles or texture memory | [Migration and performance](references/migration-and-performance.md) |
| Preserve GoGo Loco and add native controls, baked shading, two hair colors or matching ears and tail | [Controls and lighting](references/controls-and-lighting.md) |
| Connect emission to music or drive an animated iris while retaining eye colors | [Reactive emission and eyes](references/reactive-emission.md) |
| Reveal only eyes and brows through hair, correct lash wings or check rear visibility | [Fringe and ink](references/fringe-and-ink.md) |
| Verify a test build, signed-in update, constraints or a client discrepancy | [Testing and delivery](references/testing-and-delivery.md) |

## Read-only tools

Run from the Unity project root. Use the installed skill folder or substitute its location. The tools use inline dependencies with `uv`. They run outside Unity and never call VRChat.

```bash
skill="$HOME/.codex/skills/vrchat-avatar-modules"
uv run --script "$skill/scripts/expressions.py" "Assets/Scenes/ExampleAvatarLashes.unity" --plan tail
uv run --script "$skill/scripts/texture_budget.py" "$HOME/.local/share/VRChat/VRChat/Avatars/ExampleAvatarFull.vrca" --limit 75
```

- [expressions.py](scripts/expressions.py) follows saved YAML references and checks reachable menus, radial types, names, bit widths and the 256-bit budget. Use `--parameters PATH --menu PATH` for direct assets when prefab overrides obscure a descriptor. `--plan` counts only missing declarations. Check prerequisites, page capacity, saved flags and animation behavior separately.
- [texture_budget.py](scripts/texture_budget.py) reads a trusted local Windows SDK export. It counts the storage for unique material texture objects with mip levels, array slices and cube faces. It separates other images. Treat the result as an estimate. Unsupported layouts need their own measurement.
- Both accept `--json`. Exit 1 indicates a failed limit or check. Exit 2 indicates input or interpretation problems. Keep reports private. Run one editor at a time with a memory limit covering its workers. Stop if the machine is under pressure.
