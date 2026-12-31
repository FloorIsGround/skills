---
name: linux-desktop-setup
description: Configure Linux desktop for gaming and development.
author: FloorIsGround
---

# Linux Desktop Setup

Covers post-install setup, gaming compatibility, peripherals, and remote access for Linux desktops.

## Guiding Principles

- **Read-ahead is better than ask**: for game install/mod manager tasks on a
  Linux desktop, use `search_files` / `terminal` to discover where Steam lives
  (native `.deb` at `~/.steam/debian-installation/` vs flatpak at
  `~/.var/app/com.valvesoftware.Steam/`) and whether the game is present before
  committing to an install path.
- **Prefer no-sudo solutions** when the user hasn't established passwordless
  sudo (`sudo -n true` check). If a package needs sudo and a fallback exists,
  use the fallback (see r2modman AppImage without libfuse2 below).
- **Verify GUI apps by launching, not by `--version`**: Electron AppImages
  exit 127 on `--version`; that is a probe artifact, not a broken binary.
  Launch the real GUI under the user's `DISPLAY`, check the process is alive,
  and read its startup log. For SSH-launched desktop apps, reconnect after the
  launching SSH session ends and verify the process again; a startup PID does
  not prove persistence, account login, or readiness to download. Honor explicit
  no-launch requests: verify installed package metadata, executable/desktop
  entry presence, and absence of app processes without executing the app,
  including `--version`; report installation as verified, not GUI readiness.
- **Separate remote-access gates**: verify network reachability, server edition
  and license, remote-client pairing, OS sign-in, and application sign-in
  independently. A paired streaming client does not unlock Windows, and a
  running Steam process does not prove an authenticated download session.
- **Preserve the session when disconnecting**: when the user requests a remote
  download followed by closing the remote client, disconnect the viewer rather
  than signing out of the host or quitting Steam. Verify download progress again
  from a fresh connection before claiming it continues unattended.

For NoMachine edition/license diagnosis, safe downgrade preparation, and paired
Moonlight access from Linux, use `references/remote-desktop-access.md`.

## Sunshine Windows host / Moonlight Linux client

- Verify Sunshine's encoder initialization log, not just service health. `NV_ENC_ERR_INVALID_VERSION` can mean an obsolete host NVIDIA driver; software fallback does not satisfy low-latency hardware-encoding setup.
- For an authorized Windows driver-only update, obtain the official supported WHQL package over HTTPS, extract `Display.Driver` with 7z, verify its catalog signature on Windows, and match the GPU hardware/subsystem ID to the INF. Export the existing OEM INF with `pnputil /export-driver` before `pnputil /add-driver <matched.inf> /install`. Omit `/reboot` unless approved. Verify device status, the live driver version, and Sunshine's H.264/HEVC NVENC discovery afterward.
- Query `%WINDIR%\System32\nvidia-smi.exe` explicitly after a driver-only update: PATH may still select an obsolete NVIDIA NVSMI executable that reports `Failed to initialize NVML` despite the new driver working.
- Write Sunshine configuration as UTF-8 without BOM; Windows PowerShell `Set-Content -Encoding utf8` emits a BOM that corrupts the first config key. Use `System.IO.File.WriteAllText` with `UTF8Encoding(false)`.
- Use PowerShell UTF-16LE encoded commands over Windows OpenSSH to avoid cmd.exe misinterpreting nested quotes and pipes. Keep scripts inspectable and never print credentials.
- Set Sunshine `csrf_allowed_origins` as plain comma-separated URLs, e.g. `csrf_allowed_origins = https://192.0.2.15:47990`, not a bracketed list. Brackets become part of the origin and cause welcome/login form CSRF rejection. Do not disable CSRF protection to repair an origin typo. An unknown-route POST is not a valid CSRF test because it may bypass middleware.
- Restrict installer-created Sunshine firewall rules to the intended client address and disable UPnP for LAN-only setups. Leave existing remote maintenance access intact. Credentials and pairing remain separate acceptance gates from installation.

## Flatpak Minecraft: GLFW 65542 / No GLXFBConfigs returned

- Compare host `glxinfo -B`, `flatpak --gl-drivers`, `flatpak info org.prismlauncher.PrismLauncher`, and `flatpak list --runtime --columns=application,arch,branch,installation` before changing NVIDIA or Java. A healthy host can coexist with a sandbox missing its exact NVIDIA extension; a VAAPI NVIDIA runtime is not the OpenGL runtime.
- Inspect a fresh diagnostic sandbox without launching the game: `flatpak run --command=sh org.prismlauncher.PrismLauncher -c 'cat /.flatpak-info; ldconfig -p'`. Confirm the active extensions and availability of `libGLX_nvidia.so.0`, not merely the generic GLX dispatcher or Mesa libraries. Inspect only graphics-related live Java environment variables and library mappings; avoid dumping authentication arguments or unrelated environment secrets.
- For a tight read-only reproduction, run the same Python ctypes probe on the host with `uv run --no-project python` and in the app using `flatpak run --command=python3 org.prismlauncher.PrismLauncher - < probe.py`. Open the existing X display with `XOpenDisplay`, call `glXGetFBConfigs` for `XDefaultScreen`, then free the returned array and close the display. This creates no window and does not launch Minecraft. Host configs greater than zero versus sandbox zero, together with a missing NVIDIA GLX library, isolates the runtime failure independently of Java and the instance.
- Check exact extension availability with `flatpak remote-info --system flathub org.freedesktop.Platform.GL.nvidia-<driver-with-hyphens>//1.4`, matching the observed installation scope. After authorization, install that exact extension in the appropriate installation, fully exit/reopen Prism, and rerun the probe in a fresh sandbox. Verify actual Minecraft startup separately with permission; do not claim a game fix from library installation alone. Do not update host drivers, alter PRIME settings, or delete instance files for this signature when host OpenGL is healthy.

## Flatpak Qt startup crashes in fontconfig

- If a Qt app such as Shotcut cores in `libfontconfig` during startup, compare
  sandbox `fc-match` metadata with `fc-scan` of the returned file before changing
  graphics drivers or reinstalling. See the cache-isolation procedure and Qt
  adaptation in `references/sober-login-webkit-fonts.md`; keep the workaround
  app-scoped and verify a mapped application window, not merely a live process.

## Native OpenGL black screen with working audio

- Inspect Steam launch options and the live game's `/proc/<pid>/environ` and `maps` before changing drivers. Test overlays and GPU-selection overrides separately, retaining a known baseline.
- Check `glxinfo -B` without PRIME overrides. If the desktop already renders on NVIDIA, do not prescribe `__NV_PRIME_RENDER_OFFLOAD=1` by default: unnecessary offloading can cause native-game black screens. Project Zomboid on Mint/NVIDIA had user-confirmed recovery after removing PRIME settings; removing MangoHud alone and switching to windowed did not resolve it. This implicates the offload configuration, not a proven internal driver mechanism or MangoHud incompatibility.
- Use `~/Zomboid/console.txt`, `projectzomboid.sh.log`, and `Logs/` for native Zomboid diagnostics. Successful audio/OpenGL initialization and a live process do not establish visible, responsive rendering; obtain user confirmation. Back up `options.ini` before display changes and do not delete saves.

## Linux game stutter and overlay telemetry

1. Identify the live game process and whether it is a client or dedicated server before proposing a restart; preserve a baseline of PID, elapsed time, RSS, swap, GPU process memory, and log error counts. A client restart is not permission to restart the server or alter its mods.
2. Compare `ps -p <pid> -o etime,rss,%cpu`, `/proc/<pid>/status` (`VmRSS`, `VmHWM`, `VmSwap`), `free -h`, `vmstat 1 5`, and `/proc/pressure/{memory,io}` over time. Report **available** RAM and active `si/so`/PSI separately from occupied swap: swapped-out cold pages can remain after pressure subsides. A rise during startup or world streaming alone does not prove a leak. If Java-based, inspect the live launcher JSON/VM args before recommending heap changes; native allocations can dwarf `-Xmx`.
3. Check `nvidia-smi` process accounting and VRAM headroom as well as GPU utilization/thermal limits. A compute worker sharing the display GPU may exhaust VRAM even when GPU compute utilization is modest; if the user authorizes a temporary stop, identify its exact system/user unit from the PID cgroup, stop only that unit, then read back unit state, process, listener, and GPU memory. Do not disable it or invent an automatic restart time.
4. Quantify recurring runtime errors by signature and timestamps, but distinguish a broken mod from a proved frame-time cause. For Project Zomboid, `~/Zomboid/console.txt` is recreated on launch and the active multiplayer mod set may differ from `~/Zomboid/mods/default.txt`; use the running session's log before attributing a preset. When a mod appears to need last place in load order, inspect its actual `mod.info`, Lua event hooks, default activation switch/key and live load log first: an event-hooked client mod can already be last and loaded yet start OFF in manual mode. On multiplayer, local startup loading does not prove the server distributed it; verify the server WorkshopItems/Mods list and an in-game activation signal before changing order.
5. For MangoHud, verify the game actually maps `libMangoHud.so` and inspect `MANGOHUD_CONFIG`, `MANGOHUD_CONFIGFILE`, per-app/global config, and existing logs before claiming access to FPS/frametime history. An on-screen overlay does not imply a saved log. GameMode (`gamemoderun`) changes performance policy; it is not a telemetry recorder. The packaged MangoHud example documents `toggle_logging=Shift_L+F2`, `log_interval=100`, and a required `output_folder`; setting a log destination or sending a hotkey changes the live session, so get permission when the task is read-only. For persistent per-game logging, use `~/.config/MangoHud/<game-executable>.conf` with `output_folder`, bounded `log_duration`, and optional delayed `autostart_log`; `Shift_L+F4` reloads a running game's config and `Shift_L+F2` toggles capture. Verify a real CSV after the next launch or hotkeys before claiming recording works. A 100 ms CSV interval samples FPS/frametime rather than tracing every frame, so its p99 and maximum can miss isolated hitches; compare matched routes, zoom, cap, GPU/VRAM and swap instead of treating a capped steady sample as proof of no stutter.
6. Before recommending a Workshop performance mod, inspect its downloaded payload and installation method: some ship loose `.class` overrides requiring manual installation, so subscription or a Mods-menu entry does nothing. Compare exact game revision and JAR hash, installer status/rollback, classpath collisions and single-player-vs-multiplayer test coverage; do not run an installer into a live game or compare a capped local capture directly with an uncapped author benchmark.

## Sober / Roblox sign-in failures

For a missing challenge window, WebKit font-enumeration hangs, a local-page reproduction, and a Sober-only font-cache workaround that preserves sandboxing, follow `references/sober-login-webkit-fonts.md`. Verify the actual challenge and user sign-in separately from renderer startup.

## Steam anti-cheat launcher errors

- Treat “download or install failed; check VPN/firewall” as a generic message, not proof of a network fault. Locate the app ID via appmanifest files and inspect `steamapps/compatdata/<appid>/pfx/drive_c/users/steamuser/AppData/Local/` for launcher logs and last-error JSON. For Wardogs, these are under `Wardogs/ElytraLauncher.log` and `ElytraLauncher.last-error.json`.
- If a module downloads and its signature verifies before `InstallModule` fails with RPC `Failed to open input file` / `File not found (os error 2)`, identify an install/service file-access failure; do not recommend DNS/VPN changes or apply Windows ACL fixes intended for `Access is denied (os error 5)`.
- Compare dated, build-specific player reports against ProtonDB's aggregate rating. Historical successful playtests do not establish compatibility with a newer anti-cheat build. Do not claim a confirmed fix without a successful normal-launch test.

## Discord stream error 2012 after updates

- Treat 2012 as Discord's video-viewer timeout, not proof of a driver fault. Compare the loaded `/proc/driver/nvidia/version`, `modinfo -F version nvidia`, installed NVIDIA library versions, boot time versus apt transactions, `glxinfo -B`, and current-boot NVIDIA Xid/API-mismatch logs before recommending driver changes.
- Verify video hardware with a short generated fixture and real `h264_cuvid` decode; test NVENC with the distribution `/usr/bin/ffmpeg` when a bundled/newer FFmpeg requires a newer NVENC API. A probe binary demanding API 13.1 from a driver exposing 13.0 is a tool/driver compatibility mismatch, not proof the installed driver is broken.
- Inspect only media-relevant lines from `~/.config/discord{,ptb}/logs/discord-webrtc_0` and `renderer_js.log`, sanitize participant IDs/endpoints, and bound the output. Received video packets/keyframes with zero decoded frames plus repeated `h264_decoder_impl.cpp: avcodec_open2 error` isolate decoding rather than absent network delivery.
- Compare the running renderer's `--openh264-library-path` with actual `discord_asset_cache/openh264/` files. Discord can download a new codec and delete the old file while live renderer/native media initialization still references the old path. The signature is a missing requested codec, cleanup logs deleting it, and a newer codec that successfully `dlopen`s and creates a decoder. Do not rename or symlink a different major OpenH264 ABI into the old filename. Prefer a fully closed/reopened affected client as the first controlled test, with permission because it disconnects calls; verify the relaunched path and an actual stream afterward. A restart is not proven sufficient until those checks pass. If fresh processes still request the deleted version, do not repeat restarts: restore the exact requested ABI/version from Cisco's official HTTPS binary distribution (e.g. `https://ciscobinary.openh264.org/libopenh264-2.5.1-linux64.7.so.bz2`). Download/decompress to scratch first, validate ELF and `ctypes.CDLL`/`WelsCreateDecoder`, then add only the absent exact-version file to each affected codec cache; preserve newer files and refuse unexpected overwrites. Rejoining a stream may be needed because failed library loads can remain cached. Cleanup can also run on renderer reload/rejoin, not just full startup: read the timestamped deletion logs after each attempt. Inspect the installed `app.asar` header/bundle read-only when necessary to distinguish a hardcoded old `openh264-library-path` from stale process state. If the app bundle hardcodes 2.5.1 while the remote asset manager keeps only 2.7.0, restoration alone is not durable; do not repeat restore/restart cycles without controlling deletion. A controlled cold start with the exact 2.5.1 library present and codec-directory cleanup temporarily blocked has restored real H264 playback at 1920x1080/60fps after hot-restoration failed. Use this as a diagnostic workaround, not an upstream fix. With user authorization, record the directory's original mode, restore the authentic exact-version library, remove only directory write bits, arrange an automatic bounded permission rollback, and restart only the affected client. Verify the expected cleanup EACCES, the renderer mapping the exact library, zero new avcodec initialization errors, and increasing decoded-frame counters. Restore original directory permissions immediately after successful decoder initialization, cancel the fallback rollback timer, and check continued decoding. Any temporary codec-directory write protection must be narrowly scoped, explicitly disclosed (it blocks codec downloads/cleanup), reversible with the original mode recorded, and followed by real playback verification. Prefer an upstream client fix or an exact-version library outside the managed cleanup directory with a verified supported path override for a lasting repair; do not fake the new codec's ABI. Verify live decoding before claiming success.

For official bootstrap staging, byte-identical build comparisons, private profile backups, stable-only replacement, and authenticated login verification, follow `references/discord-fresh-client.md`.

## Native music-player diagnostics

1. Identify whether launch, library loading, or playback fails before reading broad source areas. Inspect the desktop entry/launcher and running executable; an update notice does not mean an update was installed.
2. Read sanitized current logs and only allowlisted configuration fields. Check saved-grant existence and permissions without opening token or credential contents; file existence does not establish a usable authenticated session.
3. Inspect native media controls before using desktop automation. Discover the application's MPRIS bus with `busctl --user list --no-pager`, then inspect it with `gdbus introspect --session --dest "$BUS" --object-path /org/mpris/MediaPlayer2`. Read `org.mpris.MediaPlayer2.Player` with `org.freedesktop.DBus.Properties.GetAll` to distinguish stopped/no-track from active playback.
4. Check app-owned audio streams using `pactl --format=json list sink-inputs`, filtered to the verified PID/name before printing. No stream while stopped is not proof of a broken audio backend; a Spotify access-point connection is not proof of audible playback.
5. For an authorized brief playback test, prefer a user-selected track or a validated existing cached URI. Use `org.mpris.MediaPlayer2.Player.OpenUri` on the introspected interface, then read back track identity, advancing position and playback status; confirm an audio stream or obtain user confirmation. Direct-URI playback tests the playback path, not necessarily playlist loading.
6. Preserve the user's session: do not raise windows merely to inspect D-Bus state, and do not automatically pause a test track after the user has taken over listening. Report spontaneous recovery as recovery rather than claiming an unperformed repair.

## Linux game-clipping application trials

- When the user asks to stop capture and sleep, stop the engine and quit the GUI/daemon first, verify owned recorder processes and Flatpak instances are gone, then run `xset dpms force off` under the verified desktop environment and confirm `Monitor is Off` with `xset q`. Continue only quiet file/source inspection; do not relaunch a capture app or wake the display to validate deferred settings.

For Rust clipping frontends, safe GPU Screen Recorder setup, Flatpak signal forwarding, OBS profile comparison, replay-buffer sizing, bounded live tests and honest performance reporting, follow `references/linux-game-clipping.md`.

## AppImages on Mint/Ubuntu (no libfuse2)

Mint 22 / Ubuntu 24.04+ ship libfuse3 only; mounting a plain AppImage needs
libfuse2. Options:
- `sudo apt install libfuse2` - simplest, if sudo is available.
- No-sudo fallback: run the AppImage with `--appimage-extract-and-run`
  (extracts to `/tmp/appimage_extracted_*` and runs). Wrap it in a small
  launcher script that passes `--no-sandbox` for Electron apps.

A full worked example (r2modman client for Risk of Rain 2, including Steam
game-path detection and desktop entry) is in
`references/r2modman-linux-client-install.md`.

## RGB lighting control (OpenRGB)

- Separate **device detection, command success, controller readback and physical
  LED confirmation**. `Connection attempt failed` can be benign SDK autoconnect
  noise when standalone OpenRGB subsequently detects hardware and exits
  successfully; inspect the full result rather than treating that line alone
  as failure. Do not start or kill a server merely to suppress it. An exit-zero
  color command is not proof that the intended physical lights changed.
- Discover each target's motherboard/controller and existing RGB apps, processes
  and scheduled jobs before selecting an integration. Vendor RGB support is a
  compatibility lead, not proof OpenRGB supports that board or its connected
  lights. Do not copy MSI device names, zone sizes or Linux timer commands onto
  a different board or Windows host.
- Preserve existing timers when adding dashboard controls. Expose their actual
  enabled state, timezone and next transition, and specify override expiry and
  return-to-schedule instead of adding competing automation. If physical
  feedback is unavailable, defer that acceptance check and continue authorized
  independent work; do not interpret absence from home as installation/test
  approval. Keep newly proposed automation disabled until control is confirmed.
- **A systemd timer that was never enabled fires nothing and looks healthy.**
  A disabled timer shows `Active: inactive (dead)` with `Trigger: n/a`; the
  journal's last real trigger may be weeks old. Check with
  `systemctl --user is-enabled <timer>`, `systemctl --user list-timers --all`,
  and `systemctl --user show <timer> -p TimersCalendar -p NextElapseUSecRealtime`
  (expect one entry per `OnCalendar=` line). Fix: `systemctl --user enable --now
  <timer>`. User timers also need `loginctl show-user <user> -p Linger` = `yes`
  to run without an active login session.
- Flag order matters: `-d <device>` must precede `-z <zone>`, and `-z` must
  precede `-c <color>`/`-sz`. Reversing them errors with "Invalid zone ID".
- To kill LEDs set `-c 000000` (direct mode). If a zone errors "New size is
  out of range" when you pass a size, the zone is fixed-size: omit `-sz` and
  just set the color.
- Remote discovery checklist, CLI flag details, and day/night schedule setup:
  `references/rgb-openrgb-control.md`.

## Temperature checks on Windows over SSH

- Check existing sensor interfaces first: `root/LibreHardwareMonitor` and `root/OpenHardwareMonitor` WMI `Sensor` classes. Missing namespaces mean those providers are unavailable, not that CPU temperature cannot be measured. ACPI thermal zones and thermal performance counters may be unsupported or describe a zone rather than the CPU package; do not relabel them as Ryzen Tctl/Tdie.
- Before declaring CPU temperature unavailable, inspect running monitoring processes, uninstall registry entries, and known tool directories for HWiNFO, Ryzen Master, Core Temp, or similar utilities. Installed utilities may not be running or exporting readings. Check for fresh existing logs; historical logs are not a current measurement.
- Ask before launching/configuring remote sensor utilities or installing a monitor/driver when scope is read-only. Do not infer CPU temperature from GPU temperature, CPU utilization, or an installed Ryzen Master driver.
- For a burning/electrical smell, prioritize safe shutdown/disconnection; normal CPU/GPU readings cannot clear PSU internals or power connectors. Never initiate a stress test to investigate a suspected electrical fault.

## Intermittent USB keyboard/mouse stalls

Use `references/usb-input-stalls.md` to map physical USB paths, distinguish hub/transaction faults from manual replug and HID rebind chatter, inspect actual autosuspend state, and choose safe owner-assisted isolation tests without capturing keystrokes or resetting hardware during an audit.

## Abrupt shutdown / unexpected reboot investigation

- Verify hostname, addresses, current time and uptime before selecting the previous boot. Correlate `journalctl --list-boots`, `last -x`, the previous boot's final entries, and current-boot journal recovery messages. Missing shutdown records plus an unclean journal establish an unclean stop, not whether the cause was PSU, firmware protection, reset, or kernel lockup; the final persisted timestamp may precede the actual failure.
- Read previous-boot kernel logs for panic/Oops, MCE/EDAC, NVIDIA Xid, thermal shutdown, OOM kills, watchdog lockups and storage errors. Filter repetitive split/bus-lock or HID messages programmatically before printing bounded results. Recurring warnings and application exceptions are not proof they caused the stop; compare their onset and earlier occurrences.
- Check `systemd-pstore` boot logs, `/var/lib/systemd/pstore`, crash-dump availability, panic sysctls, and historical telemetry. If `/sys/fs/pstore` is unreadable, a systemd condition-skip can still establish it was empty at boot. Report permissions and missing capture facilities honestly.
- Current sensor readings cannot rule out pre-shutdown overheating. Memory-pressure warnings without an OOM kill do not establish a memory-caused power-off. Ask whether fans/lights stopped, whether power returned automatically or required the button, and what workload was active before choosing hardware versus software follow-up. Do not start stress tests, change drivers, or reboot during a read-only investigation.

## Stuck Cinnamon Modal / Frozen Desktop Recovery

When a Cinnamon extension drops a full-screen modal (Clutter overlay) that
grabs all input and won't clear — clicks and keystrokes do nothing, the desktop
behind it is dimmed — the reliable fix is a clean shell restart:

```bash
DISPLAY=<n> cinnamon --replace >"$HOME/.hermes/cache/scratch/cinnamon-restart.log" 2>&1 &
# then verify:
DISPLAY=<n> xwininfo -root -tree | grep -c "<the-stuck-window-hex>"  # expect 0
```

**Key facts:**
- The stuck overlay is an **in-process Cinnamon modal grab**, NOT a standalone
  window and NOT a separate process. There is no `kill <pid>` target — it lives
  inside `cinnamon --replace`'s memory.
- When finding the stuck surface, `wmctrl -l` will NOT list it (it's not a
  normal managed window). Use `xwininfo -root -tree` and look for a fullscreen
  child geometry (e.g. `2560x1400+1920+0`) on the active monitor.
- **Synthetic XTEST input (Escape or a click via `python-xlib` / `xtest`) does
  NOT dismiss a Clutter modal grab** — the overlay captures input below the
  grab, so fake events never reach its buttons. This is why "press Esc" and
  "click Close" both fail. Do not burn time retrying them; go straight to the
  shell restart.
- `cinnamon --replace` **restarts only the desktop shell** (panel, wallpaper,
  window manager / Muffin). It does NOT close other running apps — Minecraft,
  Firefox, Discord, Chrome, Steam, VSCode, LibreOffice, etc. are separate X
  clients and survive perfectly. Reassure the user of this if they worry about
  data/process loss; the shell auto-restarts via the session manager.

**Diagnostic sequence (fast):**
1. `DISPLAY=<n> xwininfo -root -tree | grep -iE 'screenshot|stuck|overlay'` —
   find the offending surface. A Cinnamon extension that opened a modal will
   show as a large fullscreen child geometry, not a titled window.
2. Confirm it's a shell-modal, not an app: `ps -eo pid,comm | grep -i screenshot`
   returns nothing (no dedicated process).
3. `cinnamon --replace` under the user's `DISPLAY`, backgrounded.
4. Verify: the stuck window hex no longer appears in `xwininfo -root -tree` and
   the shell is back (`pgrep -af 'cinnamon --replace'`).

A worked example (Cinnamon-Screenshot extension v1.3.2, Ctrl+Q hotkey) is in
`references/cinnamon-modal-recovery.md`.

### Repeated crashes after shell recovery

- Do not equate a startup PID or one successful D-Bus ping with sustained recovery. A replacement can initialize normally and segfault about twenty seconds later. Verify the same PID and `org.Cinnamon` responsiveness over at least 60-120 seconds, exercise one benign notification through `notify-send`, and check for new coredumps before reporting recovery.
- Read `coredumpctl info <exact-pid>` and the bounded background launch log before disabling notifications. The MATE **notification-area-applet is a legacy system tray**, not Cinnamon's notification-bubble service. Identical GTK/X11 crashes in it and Cinnamon support tray-path isolation, not a claim that all notifications are broken.
- If evidence implicates the legacy tray, save the exact `org.cinnamon enabled-applets` GVariant to an owner-only rollback file under `~/.local/state/cinnamon-recovery/`, then remove only entries containing `:systray@cinnamon.org:`. Preserve `xapp-status@cinnamon.org` and `notifications@cinnamon.org`, and read back the setting. Treat sustained recovery as a workaround, not proof of the original defect; legacy-only icons may disappear.
- Check for and remove only verified leftover fallback `mate-panel --replace` processes after Cinnamon stabilizes. Starting Cinnamon replaces Metacity's WM role but does not automatically stop the MATE panel. Do not restart LightDM or kill unrelated applications to clean up a fallback panel.
- Distinguish crash signatures. An original `_clutter_input_device_reset_scroll_info` / `meta_seat_x11_translate_event` failure concurrent with USB mouse disconnect/re-enumeration differs from a later GTK event-filter failure. Correlate exact timestamps with kernel USB records, but do not claim the USB cause is proved or reset devices during recovery.
- Launch the shell as a persistent background process with the discovered `DISPLAY`, `XAUTHORITY`, session bus and Cinnamon desktop environment. Keep logs bounded when inspecting; coredump reports contain many unrelated thread stacks.
