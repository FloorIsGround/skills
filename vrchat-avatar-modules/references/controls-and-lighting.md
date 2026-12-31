# Native controls, baked light and two-tone fur

## Start with the descriptor

Use [expressions.py](../scripts/expressions.py) and inspect the real [VRChat menu](https://creators.vrchat.com/avatars/expression-menu-and-controls/) and [parameter assets](https://creators.vrchat.com/avatars/animator-parameters/). A page holds eight controls. Synced parameters share a 256-bit budget. Keep the original order, types, names, precision, signedness, saved flags and children. Match indices and types between platform variants. Never label a feature supported because its menu item exists.

- **Preserve GoGo Loco.** Check the installed version and rights. Capture which Base, Gesture, Action, FX and Sitting controllers are active. Keep existing menus, subparameters, layers, masks and tracking controls. On a new avatar only import compatible layers from a licensed local source. Test sitting, desktop, VR, hand gestures and locomotion separately. Existing AvatarB uses Write Defaults on for the added layers. AvatarA uses off. Inspect each target's conventions.
- **Choose one control.** Duplicate the parameter asset, FX controller, root menu and each menu along the edited path. Duplicate clips, meshes, materials, drivers or shader includes before editing them. Keep unrelated references intact. Check for external clips and nested blend trees. Change the copies in an isolated project.
- **Bind a radial.** Use one saved synced unsigned float, an FX float with the same default, a Radial Puppet with one matching subparameter, and one FX layer at weight 1. Drive a bounded clip's normalized time with this parameter. Use linear curves on `material._Property` at time 0 and 1, binding only intended renderers. Renderer-wide property animation may reach several material slots. Isolate the feature in the shader.
- **Bind a switch.** Use a saved synced bool and two constant clips writing 0 or 1. Start in the default state. Use both transition directions without exit time or blend delay. A second switch for the same choice can share the parameter.
- **Bind a reset.** Use an unsaved, unsynced local button. A local-only [Parameter Driver](https://creators.vrchat.com/avatars/state-behaviors/) sets the existing synced values. Release the button back to idle. Test that the puppet reopens at the restored value, that other groups remain unchanged and that the remote copy gets the saved floats.

## Pick only the needed groups

The costs below reflect these actual 8-bit floats and one-bit bools. Local reset buttons add no synced bits. New avatars need their own defaults.

| Feature | Parameters and defaults | Additional bits | Prerequisites |
| --- | --- | ---: | --- |
| Eyes and Hair | `Studio/{Eye,Hair}{Strength,Hue,Glow}` at .5, 0, 0 respectively | 48 | Region masks and shader bindings |
| Lighting | `{AvatarA,AvatarB}BakedShadow` off, `MinLight` 0, `LightResponse` 1 with same prefix | 17 | Free data channel, lighting hooks |
| Tips and matching ears | `ExampleHairTips` off, `ExampleEarsMatch` on | 2 | Hair dials, dark fur sample, region masks |
| Music | `MusicGlow` off, `MusicPulse` .5 | 9 | [Reactive emission](reactive-emission.md) |
| Animated iris | `ExampleSmokeRing` off | 1 | Eye region and licensed array |
| Main Color | `MainHair/{Hue,Strength,Brightness}` all 0 | 24 | Two-Tone root and tip separation |
| Bangs | `Studio/Bangs` 0 | 8 | [Feature-only fringe](fringe-and-ink.md) |
| Tail Match | `TailMatchColor` and `TailMatchGlow` off | 2 | Tagged tail and existing hair dials |

`Studio/ResetColors` restores the six color values, disables Two-Tone, enables Ears Match and returns Bangs to 0 where installed. It preserves Main values, the eye pattern and the two tail switches. `MainHair/Reset` restores only the three main values. `ResetMusic` and `Portrait/ResetLighting` reset only their own groups. A reset must only target controls present on this avatar.

## Shader contracts

**Color.** Use linear samples. At Color Strength .5 preserve original RGB. The project treats a ±.004 interval as neutral so the two nearest quantized values agree. Below neutral desaturate. Above neutral add chroma at the sampled brightness. Rotating hue alone has little effect on gray hair or smoke. Preserve pupils, dark strand contrast and highlights. Separate albedo from emission and apply the glow once in the base light pass.

**Baked portrait lighting.** This is self-shading on a skinned character. Build a rest-pose surface and exclude removable occluders from permanent shadows. The example uses 128 deterministic cosine-weighted samples over about 12.4 cm. Inspect the shader's actual vertex color usage first. Two four-bit values share blue, decoded in the vertex stage before interpolation. Protect the other channels. `_PortraitShade` controls the bake, `_PortraitMin` lifts a dark scene, `_PortraitResponse` blends a studio response at 0 with world light at 1. Keep emission separate. Test default equality, toggled clothing, a dark room, strong colored key and extra lights. No scene Light is required on the avatar.

**Two-Tone.** Keep the older Black + Tips parameter and rename the label if upgrading. Use a consistent dark root sample. `_MainHairBrightness` scales the root value, `_MainHairStrength` controls saturation and `_MainHairHue` sets the hue. With brightness zero retain the black textured root. Use the original Hair controls for the secondary tip gradient. Ears Match follows this rule only when Two-Tone is on. Verify the cap-off and cap-on shape keys, including lining and tip clearance.

**Tail.** Keep visibility separate. Match Color selects the main root with Two-Tone on and the normal hair tint with it off. Match Glow adds independent secondary emission. For two-tone fur, align the falloff with each UV island's tip and multiply by a rest-pose weight so short root tufts stay dark. For single-color fur, use the whole tail. On AvatarB the red/green byte pair 247/249 identifies tail vertices. Only their spare alpha changes. The last section uses local Z .675 through .575 and the UV gradient. Those numbers belong to this mesh. Plot another mesh’s UVs, segments and bones before choosing its mask. Check the alpha channel survives the build. At zero Hair Glow use zero tail light even if the existing hair has a visible baseline.

**Test all combinations.** Cross Two-Tone with both switches. Change ears, hide and show the tail, change the base while tips are active, mute glow under simulated music and reload saved parameters. Compare the head, roots and hidden state to unchanged reference frames. Illustrative project examples live under `Examples/{Studio,Portrait,TwoTone,Tail}/Source`.
