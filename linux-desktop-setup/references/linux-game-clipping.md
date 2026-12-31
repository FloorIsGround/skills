# Linux game-clipping application trials

## Discover and constrain

- Query `xrandr --listmonitors` and the live desktop process environment before selecting capture geometry. A display called 4K conversationally may currently be 1440p; do not change resolution merely to match a guessed test target.
- Inspect installer, Cargo manifest, daemon, recorder control and hotkey paths before invoking third-party build scripts. Avoid installers that enable login autostart as an incidental side effect of a trial.
- Build Rust GUI applications with dependencies fetched separately and an offline non-root container: read-only source, dedicated writable Cargo/target directories, no home/credentials/display sockets, dropped capabilities and resource limits. Match container runtime ABI to the host before launching.
- Prefer an explicitly selected monitor, a bounded test duration, local-only output and microphone disabled. Stop recording even on test failure; a launcher exit does not prove capture stopped.

## GPU Screen Recorder backend integration

- The official Flatpak exposes the CLI via `flatpak run --command=gpu-screen-recorder com.dec05eba.gpu_screen_recorder`. Query `--list-monitors` or `--list-capture-options` and `--info` before recording.
- Do not assume Unix signals sent to the Flatpak launcher reach the nested recorder. A tested launcher SIGUSR1 terminated the launcher without saving replay and left the recorder running. Identify the actual recorder descendant by executable basename and ancestry, not its truncated process comm alone.
- If a frontend needs native-style signals, use an owned adapter with a parent-death supervisor: relay SIGUSR1 to the actual recorder, and SIGINT plus a bounded wait for graceful finalization on shutdown. Test supervisor cleanup after the frontend sends SIGKILL to its direct child. SIGKILL cannot be trapped in that direct child.
- Use exact owned PIDs/instance handles for cleanup, not global pkill patterns. Check both backend processes and `flatpak ps` after each test.

## Match encoding settings and size the buffer

1. Inspect the frontend's actual recorder arguments before interpreting its settings UI. In the inspected Lapse source, `quality` was saved but never passed to GSR; distinguish the visible preset from the backend's effective defaults and recheck the installed revision before assuming this persists.
2. To reuse Windows OBS preferences, inspect existing profiles read-only over the configured trusted SSH connection without launching OBS. Read `%APPDATA%\\obs-studio\\user.ini` and `global.ini` for profile selection; inspect the relevant `basic\\profiles\\<profile>\\basic.ini` and `recordEncoder.json`. Restrict INI output to video/audio/output sections and avoid `service.json` or authentication files. Compare recording settings, not unrelated streaming presets or inactive SimpleOutput defaults when Output.Mode is Advanced. If selectors disagree, report that ambiguity instead of asserting an active profile.
3. Extract resolution/FPS, codec, rate control, bitrate or quantizer, encoder preset, lookahead/AQ, color format/range, and audio codec/rate. Treat saved settings as user preferences, not evidence that the old host successfully supported the selected encoder.
4. Query the installed GSR `--help` and its bundled manual before mapping OBS settings. Locate the deployment with `flatpak info --show-location com.dec05eba.gpu_screen_recorder`. In the inspected CLI, `-k` selects codec, `-bm cbr` makes `-q` a bitrate in kbps, `-ab` sets audio kbps, and `-tune` selects performance/quality. Do not equate an OBS P-preset with a GSR quality label or invent a lookahead depth from a boolean. Document unmatched controls; a backend override is a separate change requiring verification.
5. Estimate encoded buffer payload as `bitrate_bits_per_second * duration_seconds / 8`, using a calculation tool. Add application, encoder-surface, audio and save-time overhead separately. Longer replay duration mainly increases encoded-buffer storage and save size, not capture/encoding throughput at unchanged resolution/FPS. Quality-based output varies with scene complexity; a short desktop clip is not a gaming-memory estimate. Inspect `-replay-storage` before claiming the buffer lives in RAM rather than disk.
6. Treat a replay-duration edit as configured, not fully exercised, until an actual hotkey save demonstrates the requested history length. Preserve a stopped engine when requested rather than starting capture just to validate a file edit. Inspect reset-on-save behavior before promising overlapping full-length clips.

## Verify real behavior

- Verify GUI mapping, daemon status, an actual global-hotkey replay, saved clip metadata, and full decoding. A success notification or IPC Ok reply can exist without a successful recording.
- Inspect hotkey event dispatch, not just registration. In Lapse commit `1a9918a07d2554e33d20b80503afa6a4556a4fc4`, `src/daemon.rs` handles SaveReplay but discards ToggleRecord; the manual-record hotkey was nonfunctional even though StartRecording IPC worked. Recheck current upstream before assuming this persists.
- For variable-rate capture, null-muxer DTS warnings can arise from an output timebase that rounds distinct source timestamps together. Check packet DTS directly and repeat strict decode with `-fps_mode passthrough -enc_time_base 1:1000000` before calling the source corrupt. Keep frame-rate variability separate from decoding validity.
- Report per-process CPU percentages as fractions of ONE logical CPU unless explicitly normalized. Include adapter processes if claiming whole-pipeline overhead, and never label a short moving-desktop test as an in-game FPS/frametime benchmark.
- End a trial with capture stopped and login autostart disabled unless the user requested otherwise. Say whether the GUI/idle daemon remain and how to restart the replay buffer.
