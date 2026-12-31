# Host adaptation and prior worker reuse

## Rediscover, do not replay a dated worker

A prior maintenance directory can demonstrate a verified method but contains transaction-specific guards. Inspect it as evidence, then prepare a new manifest/controller for the current install and requested target. Never run a historical --apply merely because its name sounds reusable.

Review at least: hostname/IP; active Hermes home/profile; installed old and intended target commits; selected channel; executable paths; distribution owner; unit managers/drop-ins; shared-venv consumers; Desktop executable/backend topology; active work/queue gates; original sync timer state; backup opt-out and recovery scope; free-space threshold; build outputs/verifier; PM-selected Node; required auth/interaction checks; timeout/recovery behavior.

Keep source install updates on their selected channel. Official source installs normally resolve stable releases, whereas forks or explicitly selected main tracking can differ. Verify the exact target and ancestry rules from current updater output/docs. A stable-channel check is not authorization to downgrade or change channels.

## Concrete implementation lessons

- Discover the absolute noninteractive uv path. When a remote uv command needs interpreter selection, pass the command too: `<uv> run --no-project --python <python-path> python -c <code>`. Capture stderr and resolve startup errors before retrying; reconcile ambiguous apply outcomes first.
- Use the installation-published `~/.local/bin/hermes` or other verified managed launcher. Old service entries using `venv/bin/python -m hermes_cli.main` can select a stale interpreter even after the managed runtime advances. An approved launcher migration belongs in the transaction manifest and recovery material.
- The current Linux source build locations are `hermes_cli/web_dist`, `apps/desktop/dist`, and packaged Desktop `resources/app.asar.unpacked/dist`; the executable is under `apps/desktop/release`. Recheck these paths against the installed release before verification. A dashboard using --skip-build needs valid refreshed web output.
- Build-freshness receipts can bind the exact Node version. Resolve Node via PM's current selection API/facts and use that executable for the verifier. Do not edit PM facts, PATH shims or build receipts to force success.
- Electron may rewrite the process title into argv[0], hiding normally separate --type flags. Identify the main process by matching the exact packaged executable and ancestry. Keep pure observational predicates separate from shutdown/restart controllers so mocked detector tests do not import lifecycle actions into the live gateway.
- Do not require a per-app `hermes serve` child when the release intentionally uses the shared host gateway. Verify the actual gateway code stamp, process, health and app interaction.
- A service stop can legitimately produce failed rather than inactive state. Verify MainPID=0 and closed listeners instead of rejecting that state alone. Capture intentional failures rather than broadly resetting unrelated failed services.
- Restore the sync timer's original state, not an assumed active state. Its current oneshot must finish before changing skills.
- Native update backup is best-effort; a custom --no-backup worker needs a successful independent recovery gate first. Archive validation and offline quick_check are not a proven end-to-end restore. Use contextlib.closing for SQLite checks so transient WAL/SHM sidecars are not mistaken for recovery artifacts.
- An update can fast-forward code before handing dependency/runtime/frontend work to PM. Inspect its exact running cgroup when output is quiet; do not run a competing updater.

## Safe staging examples

Good: use `terminal` to inspect a historical worker, prepare fresh expected facts for the current host/target, test a no-side-effect --preflight independently, and obtain approval before --apply.
Bad: copy an old target SHA into a generic skill command, import a shutdown controller into the gateway for a test, or launch --apply while the current agent/queue remains active.

Keep newly prepared scripts and recovery state private under the active profile's maintenance area. Keep temporary probes in the configured scratch directory. Do not copy `.env`, auth files, databases or private recovery archives into the skill itself.
