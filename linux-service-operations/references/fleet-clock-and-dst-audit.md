# Read-only fleet clock and DST audit

## Scope and evidence

1. Verify live hostname, addresses, `date --iso-8601=seconds`, and `timedatectl`. Read `/cluster/resources` from a trusted Proxmox node, save the roster, and reconcile every running QEMU/LXC guest programmatically. Leave stopped guests stopped.
2. Collect all cluster nodes and running guests through existing trusted SSH, `pct exec`, or an already-configured QEMU agent (`qm guest exec`). Use strict host-key checking, batch mode, no agent forwarding, and clear alias port forwards. Read-only guest commands do not authorize installing agents, accepting unknown host keys, or changing guest configuration.
3. Keep UTC clock correctness separate from local display timezone and application scheduling. `Etc/UTC` guests/containers correctly do not shift for DST. Never change them to Central Time merely because other fleet systems use `America/Chicago`.
4. Save guest hostname, addresses, epoch, local/UTC timestamp, `/etc/localtime` target, `/etc/timezone`, and `timedatectl show -p Timezone -p NTPSynchronized -p NTP -p LocalRTC`. Test the installed timezone rules at the UTC instants immediately before/after the relevant transition and the requested future local deadline, without changing the live clock.
5. For Central Time, require the IANA region and expected current abbreviation/offset. A fixed-offset datetime obtained from `datetime.now().astimezone().tzinfo` is not an IANA zone and does not predict a future offset change. Use `ZoneInfo('America/Chicago')` for future wall-clock deadlines.
6. Inspect `chronyc tracking` or `timedatectl timesync-status` for independent nodes/VMs. LXCs share their host's realtime clock, so `NTP=no` inside an LXC is not a fault when the owning host is synchronized. Do not start NTP inside containers to clear that field. Bound optional timesync queries; attempting them in LXCs can time out.
7. Compare each remote epoch with the local interval spanning its collection. This detects a one-hour error, not millisecond accuracy. Use NTP tracking offsets for precision claims and retain network/root-distance uncertainty.

## Schedulers and containers

- Read both system and user timer managers, effective `OnCalendar` definitions, timezone directives, and the next activations. Distinguish elapsed-time jobs from local-wall-clock jobs; a six-hour interval keeps elapsed duration and may shift its displayed wall-clock hour at DST.
- Read only scheduling metadata from Hermes cron stores, never prompts or full secret-bearing configs. Load `hermes-agent` and its background-systems reference before investigating Hermes scheduling. Do not call `get_due_jobs`, resume, trigger, advance, or update jobs during an audit: those paths can persist state or dispatch work.
- A saved `next_run_at` with the old offset is not sufficient proof that a cron job will execute early. Inspect the installed due-scan offset-repair guard and test its pure functions with an isolated in-memory store and frozen clock. Confirm where the guard runs relative to dispatch. Report installed-code verification separately from observing the future live fire; do not claim to have witnessed an event that has not occurred.
- Preserve one-off absolute instants and interval schedules. Rewriting all saved offsets can change intended execution time. Config or schedule changes require separate authorization when the user asked only to check.
- For Docker, emit only container name, timezone-related environment variables, timezone-file mounts, and a bounded `date` result. Never print full inspect/config environments. `TZ=America/Chicago` with native `date` still showing UTC can indicate absent system tzdata, but runtimes may embed their own timezone database. Verify the actual application runtime before calling its scheduling broken. A missing Node/Bun executable in a compiled image is not a reason to launch the production binary in speculative CLI mode.
- If ordinary SSH lacks Docker privilege but an already-configured QEMU agent provides a read-only root inspection route, use that route rather than changing sudo/group access.

## Windows

Use a read-only PowerShell report via UTF-16LE `-EncodedCommand` for a small payload or PowerShell stdin for a larger one. Read `Get-Date`, `Get-TimeZone`, `IsDaylightSavingTime`, `SupportsDaylightSavingTime`, and `DynamicDaylightTimeDisabled` from the timezone registry key. The Windows zone ID `Central Standard Time` covers Central Time's DST rules; its name alone does not imply DST is disabled.

Read W32Time status and `w32tm /query /status`, but do not call a stopped Manual/trigger-start service a sync failure by itself. Inspect enabled Time Synchronization scheduled tasks and recent valid Microsoft-Windows-Time-Service events. Scheduled-task next-run fields can be null; stringify or null-check rather than calling `.ToString()` unconditionally. Verify successful JSON parsing and expected records, not just SSH exit zero.

## Access gaps and closeout

An Omada/controller VM may lack both QEMU agent and existing SSH trust. A read-only HTTP Date header can establish its web clock is current, but cannot prove OS timezone or controller-configured site timezone. Try verified HTTPS first; if its known self-signed certificate blocks collection, label any `-k` header-only retry as a TLS diagnostic, not identity verification. Do not authenticate or change trust just to hide the limitation.

Close with exact node/guest coverage, valid UTC exceptions, meaningful schedule findings, and unverified systems. State whether any live configuration changed. Keep application-specific display/scheduling acceptance distinct from OS clock checks.
