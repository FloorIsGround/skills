# Remote desktop access and download verification

## 1. Resolve the host and access path

Consult your host inventory, verify `hostname` and `ip -brief address`, then inspect configured SSH aliases before connecting to a bare IP. An alias may supply a different username and identity; a default-user authentication failure does not establish that the configured connection is unavailable.

Separate a host's own Tailscale membership from access through a subnet router. Inspect only relevant fields from `tailscale status --json` rather than dumping the full tailnet. A stopped endpoint cannot receive connections on its own Tailscale IP, but its LAN address may remain reachable through another node's advertised route. Do not change VPN configuration merely to investigate an application licensing error.

## 2. Diagnose NoMachine edition before networking changes

Run these read-only probes on the target:

```sh
dpkg-query -W -f='${db:Status-Abbrev} ${Package} ${Version}\n' 'nomachine*'
/usr/NX/bin/nxserver --version
/usr/NX/bin/nxserver --subscription
/usr/NX/bin/nxserver --status
ss -ltn '( sport = :4000 )'
```

Use the package status and exact edition, not just the major version. Dpkg wildcard results can contain uninstalled package names. A live listener and enabled internal services do not override an explicit missing-subscription error.

Distinguish the server software subscription from the optional NoMachine Network connection service. Tailscale provides routing; it does not satisfy a paid server edition's license. Check the vendor's current product documentation rather than assuming historical free-edition terms still apply.

### Downgrade preparation, not an unverified install recipe

1. Check `sudo -n true` before promising an installation. If elevation is unavailable, report the blocker without asking for credentials in chat.
2. Locate a genuinely free older edition from an official source or the user's retained installer. Check Downloads and package caches on known hosts before spending time guessing obsolete download URLs.
3. Inspect the final download URL and content type, then run `dpkg-deb -f <file> Package Version Architecture Description`. A vendor URL can redirect to its home page with HTTP 200; a `.deb` filename and successful HTTP response do not establish a package.
4. Compute `sha256sum <file>` for transfer integrity and compare with a trusted published checksum when available. A locally computed hash alone does not authenticate provenance.
5. Before an authorized replacement, back up configuration and credentials with restrictive permissions, ensure an independent management path exists, and disclose the remote-desktop interruption. Determine the vendor-supported edition-replacement procedure before removing anything.
6. Report staging separately from installation. After replacement, verify package identity, license status, internal services, listener, and an actual client connection. Do not claim a downgrade works solely because its installer parses.
7. Treat an older release as a maintenance tradeoff: check support/security status and avoid direct public exposure. Do not silently pin updates or change unrelated firewall/VPN settings.

## NoMachine resolution versus viewer scaling

- Diagnose physical display geometry with read-only `xrandr --query`/`--listmonitors` under the verified desktop DISPLAY and XAUTHORITY before changing desktop scaling. NoMachine can resize both physical outputs to a low resolution while desktop text/scaling preferences remain normal.
- On Cinnamon, inspect `~/.config/cinnamon-monitors.xml` and its `~` backup, not only `monitors.xml`. Match saved monitor identity AND current connector: connectors can change after GPU/driver topology changes. Restore the matching saved modes, refresh rates, primary flag and coordinates together, backing up the XML and live xrandr state first. Do not flatten an intentional vertical offset or reset another display to an arbitrary refresh rate.
- Apply an authorized live restoration using one xrandr transaction; avoid desktop/display-manager restarts or CUA for a mode-only fix. Read back active geometry/rates, then recheck after several seconds to detect a connected client's resize reassertion. Existing persisted settings may already be correct, requiring no file edits.
- For small laptops, recommend client-side **Scale to window** or viewport/panning and selecting only the desired monitor. Disable **Resize remote display** if the owner wants the physical monitors unchanged: that mode changes host geometry whenever the viewer window resizes. The laptop's connection preference cannot be confirmed or changed from the server alone. Official reference: https://kb.nomachine.com/AR02M00835 .

## Secondary Cinnamon panel for single-monitor remote use

- Inspect `org.cinnamon panels-enabled`, `enabled-applets`, and `next-applet-id` before adding anything. An existing secondary panel may contain only `cornerbar@cinnamon.org`; reuse it rather than adding another panel. Back up these keys and relevant `~/.config/cinnamon/spices/` instance settings.
- Add independent `menu@cinnamon.org` and `grouped-window-list@cinnamon.org` instances with unused IDs and explicit `panelN:left:position:uuid:instance` entries. Advance `next-applet-id`. Clone the main grouped-list instance settings first if matching pinned launchers and appearance is desired. This is an initial copy, not ongoing synchronization of every preference or pinned-app edit.
- Set each grouped list's `window-display-settings` to `2` (From all monitors). Default `1` partitions monitor coverage when multiple lists exist; `show-all-workspaces` is a separate choice and should remain unchanged unless requested. Prefer a live instance's `settings.setValue(...)` and `reloadAllAppsMonitor()` through `org.Cinnamon.Eval` instead of restarting the shell or silently editing an active JSON file.
- Verify settings readback AND live applet actors using `imports.ui.appletManager.getRunningInstancesForUuid(uuid)`: both lists should have `state.settings.windowDisplaySettings===2`, `state.monitorWatchList` covering both monitor indices, visible actors and nonzero dimensions. `imports.ui.main.panelManager.getPanels()` maps panel IDs to monitor indices and may include null entries. Recheck xrandr to prove resolutions/layout were not changed.
- `org.Cinnamon.Eval` JSON-encodes its return value; evaluating `JSON.stringify(...)` consequently needs two JSON-decoding layers after parsing the outer GVariant tuple. A malformed JS expression returns `(false, '{}')`; fix the expression before assuming Eval is unavailable. Avoid screenshot/CUA for configuration-only panel changes.

## 3. Use an already-paired Moonlight client

Discover the installed client with `command -v moonlight` and `flatpak list --app --columns=application,name`. For Flatpak, inspect the live CLI help and use the actual X11 DISPLAY:

```sh
DISPLAY=<display> flatpak run com.moonlight_stream.Moonlight list <host>
DISPLAY=<display> flatpak run com.moonlight_stream.Moonlight stream <host> Desktop \
  --720 --fps 30 --display-mode windowed --no-quit-after --video-codec H.264
```

Use the app names returned by `list`. A Steam Big Picture launch failure does not establish that desktop streaming is unavailable; try the advertised Desktop entry and inspect a fresh screenshot. Keep pairing, OS authentication, and Steam authentication as separate gates. Follow the active desktop-control rules for credential prompts; never retain a supplied PIN in a skill, script, or memory.

Launch the long-lived client as a tracked background process. When finished, disconnect that specific client without issuing Moonlight's remote `quit` action or enabling `--quit-after`; those may terminate the host application. Read back disconnect/process state instead of assuming the client closed.

For X11 window discovery, inspect WM_CLASS as well as the title: a streaming window can have a blank title while still identifying as Moonlight. Capture the matching window rather than the entire multi-monitor desktop. A missing screenshot is a capture/discovery problem, not evidence that the vision model failed; test a real captured image before changing model routing.

## 4. Verify Steam remotely

On Windows, inspect `Get-Process steam | Select-Object Id,SessionId,StartTime`, `quser`, and the Steam ActiveProcess registry fields. Session 0 means noninteractive execution, not absence of a background process or proof that downloads are impossible.

After an SSH launch, let startup settle, end the launching connection, then check again through a fresh SSH connection. Use current-startup log timestamps, not a historical successful login. Read narrow login/status fields and redact account identifiers or token-bearing log lines before returning output.

For an install request, verify the exact game and edition, account entitlement, target library, and free space before queueing. Prove actual download progress through Steam content state or the app manifest, then check it again after disconnecting the viewer. A process PID, successful launch command, or open remote desktop is not the requested game installation.
