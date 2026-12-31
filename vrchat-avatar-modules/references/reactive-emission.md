# Reactive emission and animated eyes

Two independent features share an iris shading path. For ordinary eyes or fur, start with the existing texture and add only the audio response. For animated eyes without music, swap the iris sample and keep the original downstream controls.

## Music Glow

1. Identify the true base emission for each region. Separate the albedo, steady self-light and the optional music multiplier. Keep the shader property defaults, two-tone branch and ear or tail gates consistent with the [control contract](controls-and-lighting.md).
2. Read the world's global `_AudioTexture` in a supported vertex pass. Adding an ordinary material texture with that name can shadow the global. Exclude shadow, extra-light and meta passes. Include stereo instancing setup. If displacement or geometry stages are present, check the signal survives to the fragments.
3. Check the feed dimensions, version and source. The local implementation targets the [AudioLink 3.1.2 layout](https://github.com/llealloo/audiolink/blob/3.1.2/Packages/com.llealloo.audiolink/Runtime/Shaders/AudioLink.shader). A missing, empty or incompatible feed gives zero boost. Never invent a beat in silence.
4. For this layout, check width 128, height at least 32 and the version at (0,22). Read filtered bass at (12,28) and the slower average at (1,28). In AvatarB the fast and slow envelopes are roughly 129 and 836 ms. Smoothly map the fast value above the noise floor relative to that average. See `Assets/MusicGlow/Music.cginc` for the implementation. Recheck coordinates before using another feed version.
5. Gate the response on Music Glow, positive Pulse, positive per-region Glow and the relevant style and visibility switches. Use one gain for all RGB channels. The example limits extra gain to 1 and the boosted peak to 3 in linear space. If the steady value already exceeds that peak, leave it alone. Keep hue, base lighting and animation speed independent of the beat.
6. Share only the user's settings over the network. Each viewer samples their own world signal. Do not add an avatar audio source, a runtime script or new material slots for this pattern.

### If the avatar seems unresponsive

Use the intended test entry. Turn on **Colors → Music Glow → Music Glow**, raise **Pulse** to 100% and raise **Eyes → Glow** to 40%. Then repeat with **Hair → Glow**. A bright static tip color by itself does not enable audio. For tail tips also enable Two-Tone and Match Glow. Compare the same mirror with the toggle off and on in an AudioLink world playing music. Check shader visibility and the world's feed before changing shader code. Local SDK tests of this project did respond to live music on both eyes and hair.

## Iris animation

- Verify the source license and use only the animation data from the supplied local package. Keep third-party code, textures, metadata and previews out of the reusable toolkit. Do not install an entire unrelated legacy package to obtain a single map.
- Locate the actual iris islands at rest and in the blink, wink and gaze extremes. Read their centers, scale, orientation, texture transform, wrap and mask. Do not assume the two eyes share UVs. Preserve pupil, outline, lashes, sclera, corneal highlights and iris depth.
- Sample the ordinary eyes with the original transform when the pattern switch is off. Otherwise center and scale each island into clamped UVs. Use a single sRGB Texture2DArray with independently generated mip levels per frame. The AvatarB example has 121 BC1 frames at 30 fps. Select the slice by floor of elapsed seconds times rate plus a fixed phase, modulo frame count. Keep stereo eyes on the same clock.
- Pass the selected sample through the shared strength, hue, glow and music code. Preserve the pattern switch through a color reset. Gray input needs strength above neutral to show a hue. A useful teal check is Strength 94%, Hue 49%, Glow 40%.
- A toggle off keeps the array in the bundle. Check for duplicate objects where several materials share it. Compare standard and Full using [the texture accounting recipe](migration-and-performance.md). Changing the face packing can save memory while retaining the same eye sequence.

## Verification

Freeze the animation phase and sample the same controller time for each silent / beat pair. Test missing texture, invalid texture, silence, a sustained low tone, a transient, a higher frequency and decay. Toggle each group independently and test zero Pulse, zero per-region Glow and the opposite body part. Repeat with standard eyes, animation, Two-Tone and ear and tail matching. Changing a time-dependent texture between two frames can look like a fake beat.

Then release the phase and watch the full loop, including the last-to-first transition. Inspect both eyes, stereo variants, brow occlusion, dark-room bloom and a live mirror. Distinguish synthetic feed, reference AudioLink processor, local VRChat wear and actual second-client results. Illustrative entry points are `Examples/MusicGlow/Source/prepare_eyes.py`, `Editor/RingSetup.cs`, `Editor/SoundSetup.cs`, `Editor/SignalProof.cs` and `Assets/SmokeRing/SmokeRing.cginc`.
