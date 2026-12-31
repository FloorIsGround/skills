# OpenRGB control and remote discovery

OpenRGB 0.9+ is typically installed at `/usr/bin/openrgb`. Always discover
attached devices and zone capabilities on the target host with `openrgb -l`
rather than reusing device names, zone counts, or LED sizes from another host.

## Remote discovery and acceptance

1. Verify the target identity and OS through existing trusted SSH. On Windows,
   query `Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product`
   and `Get-TimeZone`; use an inspectable UTF-16LE encoded PowerShell command
   over OpenSSH when nested quoting is needed.
2. Inspect existing control paths before installing anything: matching RGB
   processes, installed-app registry entries, RGB scheduled-task actions,
   `Get-Command OpenRGB.exe`, known portable-tool directories and any SDK
   listener on TCP 6742. Keep searches bounded. A negative targeted search does
   not prove no portable copy exists elsewhere; an absent SDK listener does
   not exclude standalone CLI control.
3. Read existing scripts and scheduler definitions without running their apply
   actions. On Linux, use `systemctl --user cat openrgb-schedule.timer
   openrgb-schedule.service`, `systemctl --user list-timers --all`,
   `systemctl --user show openrgb-schedule.timer -p TimersCalendar
   -p NextElapseUSecRealtime`, and `loginctl show-user "$USER" -p Linger`.
   Check recent service outcomes separately from future triggers.
4. Verify model/controller compatibility before promising control. A vendor's
   Polychrome/Mystic Light support does not establish OpenRGB compatibility,
   header wiring or case-hub controllability. Enumerate actual OpenRGB devices
   only within the approved setup scope; do not reuse another host's indices.
5. Keep detection, command exit status, reported controller state and visible
   LED behavior as separate evidence. With no visual observer, leave physical
   acceptance pending and do not enable new schedules on an unconfirmed path.
   Continue other authorized dashboard work instead of blocking on that check.
6. When controls are approved, retain one authoritative schedule and expose
   on/off times, colors, timezone, enabled state and next change. Make manual
   override duration and return-to-schedule explicit. Test changes with a fake
   runner/disposable paths before touching the real timer; do not silently
   replace existing automation with a second scheduler.

## Windows OpenRGB CLI and SMBus driver boundary

- Use an isolated portable directory and `--config` directory for an authorized Windows RGB test; verify official release provenance, advertised archive size and the transferred archive hash before extraction. Do not mistake a transfer hash for an independent vendor signature. Read the executable's actual Authenticode status separately.
- Treat blank CLI stdout or exit 0 as inconclusive on Windows. OpenRGB's Windows startup can reopen `CONOUT$`, bypassing SSH/PowerShell redirected stdout. Read task-scoped `<config>/logs/` after a bounded `--list-devices --noautoconnect --loglevel 6` run instead of repeatedly relaunching or claiming successful detection. `ProcessStartInfo` with a bounded wait is more dependable than a PowerShell `Start-Process` object's nullable exit code.
- Treat an explicit missing-PawnIO/no-SMBus log as a hardware-access blocker, not proof of unsupported board hardware. Obtain separate approval before installing a kernel driver. Use only the official signed PawnIO edition if approved; never use unrestricted editions, disable Windows security, load unverified drivers or flash controller firmware merely to make RGB discovery work.
- Stop at a cancelled driver-approval prompt and leave hardware/schedules unchanged. Keep the portable diagnostics if useful and record the exact remaining gate; do not re-prompt on your own. Never copy one motherboard vendor's controller indices, zones, or LED sizes onto a different board.
- Record a user's physical test confirmation as user-provided acceptance, independently of controller-reported colors or optical readback. A later command's exit code is not new visual confirmation.

## Turn all RGB off

The following commands are hardware-changing actions and require an approved
lighting test or control request. No SDK server is required for this known
standalone path. Interpret "Connection attempt failed" alongside detection and
exit status, and obtain physical confirmation before calling the result visible.

```bash
# Discover exact device names and zone IDs on the target host first:
/usr/bin/openrgb -l

# Example (fixed-size zone; omit -sz):
/usr/bin/openrgb -d "<device-name>" -z 0 -c 000000

# Example (looping multiple zones on a controller):
for z in 0 1 2 3; do /usr/bin/openrgb -d "<device-name>" -z $z -c 000000; done
```

Re-enable by setting the color back to e.g. `80FFFF`. A wrapper script such as
`~/.local/bin/apply-openrgb-schedule` can select day or night colors from the clock.

## Current Home Panel bridge and temporary overrides

Inspect the entry point before using legacy commands. When `~/.local/bin/apply-openrgb-schedule` delegates to `~/.local/lib/home-panel/rgb_helper.py --apply-schedule`, that helper and `~/.local/state/home-panel-rgb/config.json` are the authoritative schedule. Verify which devices/zones the helper actually targets (for example, motherboard zones only, excluding GPU or mouse peripherals) and do not claim other peripherals changed.

- Read the installed helper before mutation. Its JSON stdin API supports `{"action":"status"}`, temporary `{"action":"override","color":"000000","minutes":N}` (currently 1-240 minutes), and `{"action":"resume"}`. Invoke the script through a subprocess with JSON stdin; use `uv run --no-project python` for orchestration.
- Preserve `openrgb-schedule.timer`; the helper adds expiry to `~/.config/systemd/user/openrgb-schedule.timer.d/home-panel.conf` and restarts the existing timer. Do not add a competing cron job or disable the normal schedule for an override.
- For an owner-authorized exact expiry beyond the JSON API duration range, do not silently shorten it or expand the remote API. Locally import the installed `Helper`, acquire its existing `directory/lock` with `fcntl.flock(LOCK_EX)`, require `writable`, `enabled` and `timer_active` status, and compute the next requested local wall-clock expiry with the helper's timezone. Load config, set `override_until` to an aware UTC ISO timestamp and `override_color` to `000000`, then call `save`, `timer`, and `apply` under that lock. Preserve on/off times, colors, and all unrelated fields.
- Read back using a separate status invocation and verify persisted override color, exact expiry, next timer activation, enablement and schedule consistency. Command success and requested state are not optical confirmation. `openrgb --list-devices` enumerates hardware but does not show current LED colors; filter out its huge LED inventory before printing.

## Legacy day/night schedule

The following describes the pre-bridge shell implementation. Do not apply its `exec` quirk to the current Python helper.

A user systemd timer (`openrgb-schedule.timer`) + oneshot
(`apply-openrgb-schedule`, `~/.local/bin/`) applies `80FFFF` (cyan)
07:30-21:00 and `000000` (black) 21:00-07:30, looping configured device zones
(plus `OnBootSec=30s`). No server is needed - the script's
"Connection attempt failed" stderr line is benign (see SKILL.md).

**Root cause when lights stay on (2026-09-20):** the timer was *disabled*, so
nothing ever fired - last real trigger in the journal was 2026-09-06 07:30.
Fix and verify:

```bash
systemctl --user enable --now openrgb-schedule.timer
systemctl --user list-timers --all openrgb-schedule.timer   # NEXT must be a real time
systemctl --user start openrgb-schedule.service             # live end-to-end test
journalctl --user -u openrgb-schedule.service -n 5 --no-pager
```

`loginctl show-user "$USER" -p Linger` must be `yes` so the timer survives
without a login session. To disable lighting automation entirely: `systemctl
--user disable --now openrgb-schedule.timer`.

Script quirk: `apply_color` uses `exec`, so the night branch replaces the shell
and the trailing day-color call is never reached - correct behaviour, but the
day apply only works because it is the fall-through. Keep that ordering in mind
when editing.

Persistent config lives at `~/.config/OpenRGB/` (`OpenRGB.json`, `sizes.ors`,
`daytime.orp`); per-run logs at `~/.config/OpenRGB/logs/`.
