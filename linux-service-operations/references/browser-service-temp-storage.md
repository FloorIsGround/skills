# Browser-backed service temporary-storage and restart-loop playbook

Use this when a long-running service launches Chromium/Puppeteer/Playwright and leaves profile directories, fills `/tmp`, or enters a restart storm.

## Diagnose the production mechanism

1. **Determine profile cardinality from code.** A shared browser initialized once at service startup normally creates one profile per browser launch, not one profile per document or request. Per-request pages or contexts are a separate lifecycle.
2. **Correlate profile birth time with service start time.** Match filesystem birth timestamps, service `ActiveEnterTimestamp`, and Chrome's `--user-data-dir` argument. This is stronger evidence than directory modification time because Chrome continuously updates profile files.
3. **Inspect shutdown wiring end to end.** Confirm that:
   - a browser-close function exists;
   - the application framework's close hook calls it;
   - SIGTERM/SIGINT reaches the actual application process;
   - the signal handler awaits framework shutdown;
   - systemd kills the whole control group only after the graceful timeout.
4. **Separate the trigger from the amplifier.** The first startup or dependency failure triggers a restart; missing cleanup leaves a profile; an unrestricted restart policy amplifies the leak; ENOSPC then becomes a secondary failure that sustains the loop.
5. **Check startup ordering.** Initialize failure-prone external dependencies before launching heavyweight local resources. If scope registration, database migration, or remote configuration fails after Chrome launches, every retry can leave another profile unless cleanup is guaranteed.
6. **Do not infer disk PDF caching from Puppeteer use.** Trace caching separately. A service may cache rendered PDFs in Redis while its only disk growth comes from Chrome profiles and component data.

## Defense-in-depth remediation

Application cleanup is necessary but not sufficient. Use both layers:

### Application layer

- Reuse one browser when that is the intended architecture.
- Close every page in `finally`.
- Make browser close idempotent by clearing the shared reference before awaiting close.
- Invoke browser close from the framework's shutdown hook.
- Install SIGTERM/SIGINT handlers that await framework close and avoid immediate `process.exit()`.
- On startup failure, invoke framework cleanup before returning a nonzero exit status.

### systemd layer

A user service can isolate browser profiles in a systemd-managed runtime directory:

```ini
[Unit]
StartLimitIntervalSec=300
StartLimitBurst=10

[Service]
Environment=TMPDIR=%t/example-service
RuntimeDirectory=example-service
RuntimeDirectoryMode=0700
KillMode=control-group
TimeoutStopSec=30
Restart=on-failure
RestartSec=5
```

`RuntimeDirectory=` is removed when the unit fully stops, containing abnormal-exit leftovers. It usually resides under `/run/user/<uid>` and therefore protects the root filesystem, but it can consume user-runtime tmpfs; monitor its size and set an alert threshold.

## Production entrypoint migration preflight

Switching from `tsx`, `vite`, or another development loader to compiled `node dist/server.js` is not complete when TypeScript merely compiles. Before changing `ExecStart`:

1. build successfully;
2. enumerate runtime non-code assets referenced relative to `import.meta.url`, `__dirname`, or `dist/`;
3. confirm templates, static files, migrations, schemas, and certificates are copied into the artifact;
4. run the compiled entrypoint manually or on a non-production port;
5. only then reload systemd and restart the live service.

This avoids converting a reliability fix into a bounded but real restart loop caused by missing assets.

## Verification sequence

1. Run unit tests and a production build.
2. Add a real browser lifecycle test using an isolated `TMPDIR`:
   - initialize the browser;
   - assert one profile exists;
   - render multiple documents;
   - assert the same profile remains;
   - close the browser;
   - assert the profile disappears.
3. Simulate an early external-dependency failure with an isolated `TMPDIR`; assert nonzero exit and zero profiles.
4. Record the active profile path, restart the live service, and verify:
   - the journal records graceful SIGTERM handling;
   - restart completes well inside `TimeoutStopSec`;
   - the old profile path disappears;
   - exactly one new runtime profile exists;
   - no global `/tmp` profiles remain;
   - an HTTP probe reaches the listener. A 404 at an undefined root route still proves reachability.
5. Verify effective unit properties with `systemctl --user show` and syntax with `systemd-analyze --user verify`.

## Cleanup safety

Never broadly remove `/tmp/puppeteer*` while browser processes are running. Read active Chrome command lines, preserve every referenced `--user-data-dir`, stop or restart the repaired service, and remove only confirmed stale directories. With a service-specific managed `TMPDIR`, recurring broad cleanup should be unnecessary.

## Monitoring pattern

Alert on state transitions rather than every polling interval. Useful checks are:

- service not active;
- restart-count deltas or start-limit failure;
- root filesystem threshold;
- any stale global browser profiles;
- more than one runtime profile when architecture expects one;
- runtime-profile aggregate size threshold.

A silent-when-healthy script-only scheduler avoids LLM cost and notification noise. Persist the previous problem set so unchanged failures remain silent and recovery emits one message.
