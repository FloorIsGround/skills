# Feature-only sheer bangs and neutral lashes

The goal in this example was to read the eyes and eyebrows through the nearest locks while keeping forehead skin, the hair mass and the back of the head opaque. It uses existing facial geometry. A uniform alpha fade showed too much skin in the earlier study.

## Decide whether the technique fits

- Identify the real eye, lash, brow, skin and hair triangles. Inspect UV islands, material boundaries and blend shapes at blink and gaze extremes. If the eyebrows are painted on one continuous skin surface, first obtain a reliable feature mask. A face-wide quad would expose skin or project through the head.
- Check the pipeline, queue, depth, alpha cutout and stencil use in the actual material. Record renderers and draw order. Check for spare vertex attributes that survive the build without replacing normal, tangent, UV, lighting, tint, clothing or visibility data.
- Duplicate touched assets. Do not copy vertex IDs or saved mask values to another topology. If a tag crosses triangles with different meanings, split vertices where needed and propagate all skin weights, shape deltas and tangents. Keep the original as the reference.

## Order of operations

1. Draw the normal face and irises and preserve their depth. Keep the original iris animation, tint, eye tracking and emission. Tag only visible eye, lash and brow fragments where their depth equals what was drawn. Use color writes off.
2. Mark the nearest front hair depth once. Draw opaque hair where the visible feature mark is absent and blend only over the marked fragments at that same nearest hair depth. Multiple transparent layers would compound opacity and make the effect depend on hairstyle density.
3. Fade the effect toward profile using the head direction encoded in a skinned tangent frame. Account for perspective, orthographic cameras and each stereo eye. Do not use a fixed world direction. Keep direct rear and occluded geometry unmarked.
4. Clear temporary marks immediately. In the AvatarB example only, the low six bits are read with mask 63, marker value 45 is written over an initially clear field, and cleanup touches just those written bits. Its cleanup pass uses a depth-independent test **only after** the visibility and stencil gates. An unrestricted always-visible eye pass can draw through the head. Test a world using stencil, a mirror and another nearby avatar.
5. Expose a saved synced radial with a linear curve, `Studio/Bangs` 0–1 to `_BangsReveal` 0–.75. At 80% the shader gets .60. The default and Reset Colors restore 0. Tune the cap for the new shape and lighting. A zero dial should reproduce the opaque state. Measure any antialiasing differences introduced by pass order.

## Keep the lashes and brows uniform

AvatarB's `Body.001` face material uses slot index 1. The custom UV1 tags identify lash and brow regions. The renderer carries 512 iris, 268 lash and 60 brow triangles in this study. The other vertex channels already carry lighting, skin and wardrobe information.

- The visible lash needs its whole silhouette, including the outer wing, inner point and bottom edge. Check it during a blink with the fringe hidden. UV-bound skin color can leak through narrow points.
- Use one neutral ink constant for the visible lashes, brows and the brow contribution underneath the hair. Apply it after lighting and emission, before fog. Suppress extra-light contributions on the ink. Keep the coverage, original cutout and eyelid depth checks.
- Even neutral black can look gray or slightly cool under light hair. Compare bare ink with the composited result under black, white and colored locks. The hair and scene lighting contribute to the final pixel. Do not compensate by painting a hue into the brows.

## Falsify the effect

Render matched poses with fixed camera, light, animation phase and exposure. Use separate temporary meshes for feature removal and the normal reference.

| Risk | Useful test |
| --- | --- |
| Skin becomes visible | Compare zero vs maximum reveal outside the projected feature triangles. Inspect the bridge of the nose and hairline. |
| Eye projection through the head | Turn on bright emissive eyes, fix the frame, remove only the tagged front features in a duplicate, then compare the rear. Include a front control that must change. |
| Angle or depth errors | Sweep front, profile, both rear quarters, straight back and high/low views. Repeat with cap and without, perspective and orthographic, near and far. |
| Ink picks up light | Test a blue point light, dark ambient, angry brows, wink and blink. Compare pixels with the fringe hidden. |
| Stencil or feature regression | Probe leftover bits, zero and intermediate dials, stereo shader variants, additional light passes and other materials sharing a queue. |

The original local rear study used 400 captures. Removing the front features changed zero pixels at direct rear head height and at most one channel level over its rear views. This does not cover a camera inside the head. More rendering passes can increase GPU cost even with unchanged material slots.

Use `Examples/Sheer/Source/Editor/FringeData.cs` and `FringeMaterial.cs` for topology and pass order, `Examples/Lashes/Source` for ink and pixel checks, and `Examples/RearView` for the original sampling protocol. The custom Line Boil study in `Examples/LineBoil` is separate. It has no installed menu switch.
