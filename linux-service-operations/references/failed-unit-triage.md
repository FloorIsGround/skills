# Targeted failed-unit triage

## Preserve scope and evidence

- Enumerate every requested `(host, unit)` pair in a JSON manifest, collect both system and user managers, and reconcile coverage programmatically before reporting. A unit missing from one manager is not proof of recovery in the other.
- Collect `LoadState`, `ActiveState`, `Result`, `ExecMainStatus`, activation/exit timestamps, `NRestarts`, `TriggeredBy`, `Transient`, definitions and bounded journals. An active timer can repeatedly run a failed oneshot even when `Restart=no` and `NRestarts=0`.
- Keep remote probes read-only, with configured SSH trust, `BatchMode=yes`, `StrictHostKeyChecking=yes`, `ClearAllForwardings=yes` and `ForwardAgent=no`. Use `python -B` or `PYTHONDONTWRITEBYTECODE=1` when importing inspected code so an observational probe does not create bytecode. Never call a collector's run/main path merely to test parsing if it persists records.
- For explicitly authorized cleanup without passwordless guest sudo, use the existing Proxmox root/QEMU guest-agent administration path only after verifying exact VM ownership and guest interfaces/hostname; pass a narrowly scoped command and inspect its guest `exitcode`, not just SSH status. On the local desktop, check exact sudo policy rather than assuming `sudo -n true` covers every command. If root authentication is needed, use `pkexec --disable-internal-agent` and the native graphical authorization flow; never solicit a password in chat or capture terminal password input. Verify disabled/inactive state from a fresh read and preserve unrelated unit PIDs/invocations.
- Print environment-file paths rather than values. Summarize payload keys/types/counts instead of player names, positions or credentials.

## Distinguish failure classes

- A failed transient maintenance supervisor is historical state, not necessarily a failed application update. Correlate its native updater receipt, later acceptance/correction record, exact installed commit, real runtime health and build receipts. A later successful verification does not change the old unit's exit status. Preserve its evidence and clear only the exact historical unit after verification; do not rerun an updater to clear an alert. Local maintenance records may live under `~/.hermes/maintenance/local-update-*/`; the build check must use PM-selected Node and Desktop may use the shared gateway.
- Headless Chromium can D-Bus-activate desktop portals in a lingering user manager. `xdg-desktop-portal-gtk` then reports `cannot open display`, while the front portal times out waiting for its backend. Check `graphical-session.target`, selected display/session environment variables and the D-Bus activation requester. Do not invent a DISPLAY or mask portals wholesale when NoMachine or future graphical sessions are used; scope remediation to headless callers/session startup and verify graphical workflows separately.
- For a Tailscale daemon inside LXC, `/dev/net/tun does not exist` is a container device-passthrough problem, not proof that the host lacks TUN support. Compare the container device and owning hypervisor's device/config. Establish cluster ownership before using `pct`; the dedicated VPN CT may live on a different node from the proxy CT. If the old client is superseded, verify the dedicated node's `BackendState`, `Health` and `Self.Online` plus proxy dependencies before recommending retirement. Preserve Caddy and quorum-witness services on a shared CT.
- Disable unused snap daemons through snap's lifecycle management rather than editing generated systemd units. For an obsolete DNS updater, verify the operational DDNS container/timer/latest oneshot result before recommending retirement; never add credentials merely to silence an unused daemon.
- Installed-system `casper-md5check` failures with missing `/cdrom/md5sum.txt` are ISO-verifier remnants, not filesystem-integrity failures. Disable only that unit after approval, not the whole Casper package family.

## Validate collector input without falsifying health

- A JSON `200 {}` response is neither transport failure nor proof of zero entities. Exercise the actual parsing function against a single bounded live response without invoking database writes. Distinguish valid `{"players": []}` from a missing `players` contract.
- Check last-success state separately for each feed and distinguish poll-success timestamps from the latest nonempty sample timestamp. Read the latter only if making a database-freshness claim.
- Do not replace malformed/unavailable feeds with an empty list to make monitoring green. First establish the source contract; then support a documented empty sentinel or retain an explicit upstream-unavailable state with bounded backoff and last-good data. Never bypass disabled upstream tracking or rate-limit responses.
- Synthetic fixtures that always include `players` do not establish live schema compatibility. Retain focused cases for a populated list, valid empty list, missing key, malformed JSON, rate limits and transport failures.

## Host-specific access and retirement checks

- Resolve current SSH aliases from your host inventory (for example `<workstation>`, `<server-host>`, `<proxy-host>`) rather than hardcoding LAN IPs.
- Verify the exact unit's `LoadState` before calling an inactive guessed name an application outage. A collector unit can exist even when a guessed API unit name does not.
- An extra `mnt-shared.mount` failure may be an fstab-generated CIFS automount targeting a retired fileserver. Inspect `What`, `Where`, `FragmentPath`, automount dependency and logs without traversing the mount. Retire the stale fstab/automount entry after approval rather than waking the retired fileserver.
