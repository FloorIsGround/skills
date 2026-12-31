# Migration and performance

Use this order when bringing a legacy avatar into a supported Unity project or targeting a better rank. Keep one baseline per platform. The project's working examples are Windows builds. Check the [current Unity version](https://creators.vrchat.com/sdk/upgrade/current-unity-version/) and [performance table](https://creators.vrchat.com/avatars/avatar-performance-ranking-system/) when starting another project.

## Recover a trustworthy baseline

1. Inventory the licensed inputs and archive them read-only. Prefer the supplied Unity prefab when it carries controllers, contacts, dynamics and materials. A Blender file can recover meshes, weights, UVs and shapes. Treat missing menus, physics and textures as reconstruction work and label substitutes.
2. Use a clean project at the supported Unity version with compatible Base and Avatars packages. Keep embedded older SDK copies out. Check package dependencies, shader includes, pipeline and the target build module before importing. Pin the actual versions used. Save clean editable and experimental scenes separately.
3. Check that the Humanoid is valid, has a sensible eye view point, tracks, blinks, and has no missing shader, script, material or mesh. Record the actual viseme indices. Test every mouth pose on the correct skinned renderer. For a joined face, retain relative transforms, shape deltas, normals, tangents and skin bind poses. Record any silent or unsupported shapes deliberately mapped to neutral.
4. Save the complete gameplay baseline. Include parameters in order, menus, FX, Base, Gesture, Action, Sitting, locomotion, contacts and collider graphs. Reopen the scene to catch broken references. Do a Windows SDK build and log every rank category. Toggled-off components can still count.

## Choose the least invasive change that meets the target

| Work | Preserve | Measure |
| --- | --- | --- |
| Merge identical opaque submeshes | One shared material, same renderer, order-independent passes, no material-index animations | Original triangle counts, slot savings and pixel differences |
| Trim unused renderer bone references | Weighted bones, bind poses, retargeting, constraint and PhysBone references, transform paths | Remapped weights and all sampled deformed positions |
| Reduce dense geometry on a copy | Face, iris, lashes, all speech vertices, silhouette, UV seams, weight boundaries, cap fit, hidden surfaces exposed by toggles | Six views, bent poses, close-ups, per-shape errors and garment intersections |
| Combine wardrobe renderers | Source UVs, per-part visibility identifiers, bone order, blend shapes, animated material bindings and independent controls | Rendered toggles, hidden-state physics and fallbacks under shader blocking |
| Reduce rig or effect cost | Hand and knee contacts, grabbing, solver roots, ignore lists, constraint order, particle lifetime, bounds and trail behavior | Extreme poses, fast turns, repeated toggles, marker drawing and erasing, particle caps, CPU jobs |

A renamed transform breaks a clip by path. A changed slot breaks index-based material curves. Enumerate clip bindings including controller overrides before making either change. Rebuild the bindings or keep the renderer separate. Keep a comparable full-resolution reference with the same allowed removals. Never assume jewelry, accessories or interior faces can be removed on a different avatar.

The AvatarA/AvatarB example layout separates stages under `Examples/Medium/Source` and `Examples/AvatarBGood/Source`. Read the stage's README before using its tools. The first geometry pass pins protected regions before simplifying. The later rig pass trades some independent strap motion for lower solver cost. Rebuild pin files and bone mappings for a new topology. Silhouette overlap at rest says little about mouth or knee quality.

## Texture storage

Start from the built file with [texture_budget.py](../scripts/texture_budget.py). Check its largest bindings in the actual material and shader variants. Count each resident texture object once. For a 4 × 4 block format, each mip costs `ceil(width/4) × ceil(height/4) × bytesPerBlock`. Halve the dimensions down to one and count every stored level, all slices and all six cube faces. BC1 and BC4 use eight bytes per block. BC3, BC5, BC6H and BC7 use sixteen. Keep download size, uncompressed bundle size and resident texture storage separate. Crunch reduces file size while the shader samples the underlying GPU format.

1. Drop genuinely unused references on copies after checking all features and swaps. Reuse identical texture objects. Choose formats for the data's channels, sRGB interpretation, normal decoding and alpha precision. Preserve mip filters at all distances.
2. For dense repeated data, a custom shader can look up a smaller representation built from supported GPU formats. Budget lookup textures, extra reads, derivatives, filtering, overdraw and shader fallback behavior. Keep an ordinary material path for comparison.
3. Example from `Examples/Tail/Source/pack_face.py` and `FaceAlpha.cginc`. The Full face used 4096px BC3. Keep RGB endpoints and remap selectors to a four-color BC1 palette, handling equal endpoints. Preserve the original alpha blocks in a linear BC4 atlas. Deduplicate 32px interiors with 4px wrap gutters at **each** source mip. Use a point-sampled, linear address table and explicit sampling in the base, additional-light and shadow passes. The streamed RGB texture selects the effective mip. This specific layout saved 6,857,400 bytes and retained the 512px eye animation. It adds two texture reads where the cutout is sampled. Decoded data and rendered edges demand separate tests.
4. Stop if a map's compression, packing, dimensions, mip policy, UV wrap or shader inputs differ. A new asset may have few duplicate tiles. Compare the actual packed sizes before committing. For blank or ineffective savings, prefer the simpler shader.

For a 121-slice 512px BC1 animation with ten mips the full cost is 21,147,896 bytes. A base-only estimate misses about 5.04 MiB. A 128px BC6H cube with eight mips adds about 0.10 MiB beyond one face. This explained the measured gap on one AvatarB upload. Recompute each build and compare the avatar details in the client. Do not apply a fixed correction to unrelated avatars.

## Acceptance

Report the limiting category and remaining headroom. A PC Good target currently allows 70,000 triangles and 75 MB of textures. Check the rest of the [platform limits](https://creators.vrchat.com/avatars/avatar-performance-ranking-system/) too. Rank is a category budget. For performance claims, run repeatable timings and report CPU, GPU, frame count, variance and device. Keep Windows, Android and any impostor tests distinct.
