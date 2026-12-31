# Puppeteer/Chromium profile leaks under systemd

Use this when `/tmp/puppeteer_dev_chrome_profile-*` directories accumulate, Chromium fills storage, or a browser-backed service enters an `ENOSPC` restart loop.

## Core distinction

A typical Puppeteer service creates **one temporary Chrome profile per browser launch**, not one per rendered PDF/page. Verify the application lifecycle before blaming document volume:

- Look for a module-global/shared `Browser` instance.
- Confirm `browser.newPage()` is paired with `page.close()` in `finally`.
- Compare the active profile's birth time with the service start time.
- Inspect Chrome command lines for `--user-data-dir=...` and map PIDs to the systemd cgroup.

If the same profile survives many document requests, request volume is not creating profile directories. Repeated browser/service launches are.

## Investigation workflow

1. Record filesystem and inode state:
   - `df -h / /tmp`
   - `df -i / /tmp`
2. Count and size both profile families:
   - `/tmp/puppeteer_dev_chrome_profile-*`
   - `/tmp/.org.chromium.Chromium.*`
3. Capture profile birth/modify times and compare with:
   - `systemctl --user show <unit> -p NRestarts -p ExecMainStartTimestamp -p ActiveEnterTimestamp`
4. Inspect running Chrome processes and cgroups:
   - command line should reveal `--user-data-dir`
   - `/proc/<pid>/cgroup` proves service ownership
5. Inspect deleted-but-open files with `lsof +L1`; these can consume space invisibly.
6. Trace code paths:
   - browser launch and singleton ownership
   - page closure on success and error
   - browser closure on application shutdown
   - startup work performed after browser launch that can still fail
7. Read retained journal history and identify the restart counter at the earliest surviving entry. If the counter is already high, explicitly state that the initiating failure was rotated away; do not mislabel the final `ENOSPC` symptom as the original trigger.
8. Check tmpfiles retention (`systemd-tmpfiles --cat-config`). A 30-day `/tmp` age policy permits restart-generated profiles to accumulate much faster than cleanup removes them.
9. Search other custom service/project roots for `puppeteer.launch` before declaring one application the sole source.

## Common failure chain

```text
service starts
  -> Puppeteer mkdtemp creates a profile
  -> later startup dependency or runtime path fails
  -> process exits without awaited browser.close()
  -> profile remains
  -> systemd restarts quickly
  -> another profile is created
  -> root fills
  -> future mkdtemp calls fail with ENOSPC
  -> restart loop continues
```

Important: failures *after* browser launch are especially dangerous. Examples include external scope registration, database readiness, or another `onReady` task. Reorder failure-prone external initialization before browser launch, or make it retry/degrade without killing the service.

## Code-level remediation

- Export and call `closeBrowser()` from the framework shutdown hook.
- Install `SIGTERM`/`SIGINT` handlers that await the framework's close method.
- Prefer running the compiled Node process directly under systemd rather than a dev watcher/wrapper, so systemd signals the actual server process.
- Keep `page.close()` in `finally` for every render.
- Add lifecycle tests proving:
  - multiple renders reuse one browser;
  - pages close on success and failure;
  - application close invokes browser close;
  - startup failure after launch does not leave a profile.

Puppeteer creates a temporary user data directory with `mkdtemp()` when no `userDataDir` is supplied. Its cleanup is tied to browser-process exit handling. A hard process death can prevent the parent Node process from running the removal callback.

## systemd containment and restart safety

Use defense in depth:

```ini
[Unit]
StartLimitIntervalSec=300
StartLimitBurst=10

[Service]
Restart=on-failure
RestartSec=5
PrivateTmp=true
```

Alternatively, point `TMPDIR` at a systemd-managed service-specific runtime directory. The key properties are isolation, bounded scope, and automatic removal when the unit fully stops.

Attach an `OnFailure` alert and monitor disk thresholds. Restart limits prevent a dependency outage from becoming a storage incident.

## Cleanup safety

Do not broadly remove `/tmp/puppeteer*` while Chromium is running. First enumerate active Chrome `--user-data-dir` paths and preserve them. Stop/fix the service, then remove only confirmed stale profiles. Prefer lifecycle correction and service-specific temp isolation over a recurring broad deletion job.

## Quantifying plausibility

Use real profile sizes and restart counts. Even small profiles become material at high restart counts. For example, 20,000 abandoned profiles at 3 MiB each consume about 58.6 GiB (decimal/IEC presentation may vary). A mature Chrome profile can be much larger due to certificate, component, metrics, and shader caches.

## Reporting confidence

Separate findings into:

- **Confirmed:** service owns Chrome cgroup; profile birth matches service start; browser close is not called; PDF cache is not filesystem-backed.
- **Strong inference:** repeated crashes leaked profiles and caused the fill event.
- **Unknown:** the first crash trigger when early journal records were rotated.

This avoids overstating causality while still identifying the durable lifecycle defect.