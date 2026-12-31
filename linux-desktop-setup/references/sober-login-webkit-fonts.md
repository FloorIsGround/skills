# Sober login challenge hangs before a window appears

## Diagnose before changing graphics

- Verify host identity and `flatpak info org.vinegarhq.Sober`, its installed runtime, `flatpak --gl-drivers`, `nvidia-smi`, and user/system overrides. A working Vulkan RTX renderer does not establish that the GTK/WebKit sign-in helper works.
- Inspect `~/.var/app/org.vinegarhq.Sober/data/sober/sober_logs/latest.log` for `Challenge is required to authorize the request`, `Rendering generic web challenge`, and `UIServicesConduit: will execute ui service binary`. Subsequent 401/missing-token messages are expected while unauthenticated, not proof of bad credentials.
- Ask the user to reproduce sign-in in a terminal-launched Sober. Never handle passwords, OTPs, cookies or CAPTCHA responses. Do not dump full helper command lines or credential files.
- Check `ps` for `sober_services` and `WebKitWebProces`; a live helper without a window can be stuck before display. Coredumps after application closure can reflect teardown, not the original fault.

## Tight non-authentication reproduction

The GNOME runtime ships `/usr/libexec/webkitgtk-6.0/MiniBrowser`. Test a local page:

```bash
timeout --kill-after=2s 15s flatpak run \
  --command=/usr/libexec/webkitgtk-6.0/MiniBrowser \
  org.vinegarhq.Sober --private --exit-after-load \
  'data:text/html,<title>Sober diagnostic</title><h1>Local WebKit test</h1>'
```

Exit 0 means page load completed; exit 124 is timeout, not success. Clean up only test-owned windows/processes; timeout can leave Flatpak helper children. Do not use app-wide `flatpak kill` when it could interrupt the user's active game without approval.

## Font enumeration failure

A WebKit process using a full CPU core can hang in `SkFontMgr_fontconfig::GetFamilyNames` -> `FcPatternGetString`. Inspect a short read-only debugger stack rather than assuming an NVIDIA fault. For Flatpak GDB symbol resolution, use the exact runtime's `files/lib/x86_64-linux-gnu` as `solib-search-path` and `set sysroot /nonexistent`; otherwise GDB may try unreadable target paths or host libraries with different ABIs. Do not disable GDB safe-path protections.

Compare `fc-match --format='%{file} | %{family} | %{style}\n' sans-serif` inside the app sandbox with `fc-scan` of the returned file. An EB Garamond file described as DejaVu Sans with a huge generic-family list indicates inconsistent cached font metadata.

A temporary diagnostic that avoids cache directories is:

```bash
flatpak run --env=FONTCONFIG_FILE=/etc/fonts/conf.d/05-flatpak-fontpath.conf \
  --command=/usr/libexec/webkitgtk-6.0/MiniBrowser \
  org.vinegarhq.Sober --private --exit-after-load \
  'data:text/html,<h1>Font-cache isolation test</h1>'
```

This minimal configuration loses normal font aliases, so prefer a targeted full-rules workaround after a successful test.

## Sober-only cache isolation with nested sandbox compatibility

Create `~/.local/share/fonts/sober-fonts.conf` (non-font XML; selected only by Sober's environment override):

```xml
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <include>/etc/fonts/fonts.conf</include>
  <reset-dirs />
  <dir salt="sober-font-refresh-v1">/usr/share/fonts</dir>
  <dir salt="sober-font-refresh-v1">/run/host/fonts</dir>
  <dir salt="sober-font-refresh-v1">/run/host/local-fonts</dir>
  <dir salt="sober-font-refresh-v1">/run/host/user-fonts</dir>
</fontconfig>
```

- Test with per-invocation `--env=FONTCONFIG_FILE=/run/host/user-fonts/sober-fonts.conf` first. The salt prevents cache-key reuse, preserving normal aliases and installed fonts without editing global caches or immutable runtime files.
- On Flatpak 1.14.6 / GNOME 51 / WebKitGTK 2.54.1, WebKit's nested sandbox did NOT expose arbitrary scratch files or app-local config/data font directories, even though the outer process saw them. Such tests print `Cannot load default config file` and are invalid. The automatically shared host user-fonts directory is visible as `/run/host/user-fonts` in both sandboxes. Preserve the sandbox; do not disable it.
- After a passing local-page test, persist only the app environment setting:
  `flatpak override --user --env=FONTCONFIG_FILE=/run/host/user-fonts/sober-fonts.conf org.vinegarhq.Sober`
- Read back `flatpak override --user --show org.vinegarhq.Sober`, rerun the local-page test WITHOUT a temporary `--env`, then restart only Sober for a user login retry.
- Delete task-created failed diagnostic configs so they do not change outer font selection redundantly. Do not remove user's prior configuration or shared fonts/caches.
- Verify the challenge window actually appears, then ask the user to complete login and join a game. A successful local-page test proves the font-rendering hang is resolved, not account sign-in, CAPTCHA acceptance, or in-game stability.
- Rollback: remove only `FONTCONFIG_FILE` with `flatpak override --user --unset-env=FONTCONFIG_FILE org.vinegarhq.Sober` (restore the previous value instead if one existed), then remove this task's XML after ensuring nothing uses it.

## Qt/Shotcut adaptation: startup core in libfontconfig

The same mismatched cache metadata can crash a Qt app rather than hang WebKit.
A `libfontconfig` -> `libQt6Gui` startup core plus sandbox `fc-match sans-serif`
selecting EB Garamond but reporting DejaVu Sans with a huge alias list is a
strong signal. Confirm with `fc-scan` of the selected file; host `fc-match`
can remain correct.

For apps without a nested WebKit sandbox, place the XML above in the app's own
config directory instead of host user-fonts. For Shotcut, use
`~/.var/app/org.shotcut.Shotcut/config/fontconfig/shotcut-cache-isolation.conf`
and replace all salt values with `shotcut-font-refresh-v1`. Do not name this
file `fonts.conf`, which may be included recursively by the system config.

1. Test with per-invocation `--env=FONTCONFIG_FILE=<absolute-config-path>` and
   `--command=sh org.shotcut.Shotcut -c 'fc-match sans-serif'`. Verify returned
   file/family/style agree with direct `fc-scan` while retaining normal aliases.
2. Launch the actual app with the temporary environment and inspect its log
   for completed main-window initialization. Match `wmctrl -lpGx` by the exact
   WM_CLASS column (`shotcut.Shotcut`), not by title substring: unrelated chat
   windows can mention Shotcut. Verify `xwininfo -id <id>` says
   `Map State: IsViewable` and that the process remains alive.
3. Persist only `FONTCONFIG_FILE` with `flatpak override --user --env=...`
   after the test passes. Read back the override and test `fc-match` in a fresh
   sandbox without a temporary environment flag. Leave the user's successfully
   opened app alone; do not restart it just to verify the equivalent saved env.
4. Keep shared fonts, runtime caches, other apps and graphics settings unchanged.
   Roll back by restoring the previous override value or unsetting just this
   variable, then removing this app-only XML if no longer used.

## Other sign-in failures

If the browser renders but CAPTCHA continuation returns 403/error 529, distinguish it from the font hang. Upstream issues 2282, 2292 and 2413 describe different challenge failures; browser/phone Quick Login is a user-operated fallback, not a verified universal repair. Do not repeatedly retry authentication or change VPN/DNS without evidence.
