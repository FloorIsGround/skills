# Maintenance worker lifecycle and recovery

## Distinguish the four roles

1. **Native updater invocation:** changes installation code/dependencies/config as documented, writes a receipt, and exits. An optional detached handoff is still part of a bounded update, not a permanent monitoring service.
2. **Independent maintenance supervisor:** owns preparation, service stop/start, updater invocation, post-checks, Desktop relaunch and final reporting. A transient `hermes-local-update-*.service` may use Type=exec while invoking a script that exits; its one-run lifecycle does not require systemd Type=oneshot. After completion, a failed unit can remain loaded only as a retained result.
3. **Application relaunch unit:** a `hermes-desktop-after-update-*.service` can remain active because it supervises the running Desktop app. Its update-related name does not make it obsolete. Do not stop or clear it as updater cleanup while it owns a useful process.
4. **Independent periodic services:** a skill-sync timer is not an application-upgrade timer. Inspect its actual definition and triggered service before describing or changing it. CLI/Desktop passive version notices are also distinct from permission to install updates.

## Read-only state check

Use `terminal` with exact discovered names:

```text
systemctl --user show <maintenance-unit> -p LoadState -p ActiveState -p SubState -p MainPID -p Result -p TriggeredBy -p InvocationID
systemctl --user list-units --all --no-pager '*local-update*' '*desktop-after-update*'
systemctl --user list-timers --all --no-pager '*hermes*'
```

Inspect journals by exact invocation when possible. A failed maintenance result plus healthy applications is not enough to declare success: correlate the native receipt, exact installed target, current build checks and application acceptance first. Conversely, a later independent acceptance does not retroactively change the old systemd exit status.

## Preserve background work across gateway stops

- Inspect the running gateway's process-registry shutdown policy before promising that a transfer will survive maintenance. A separate `hermes-worker-*.scope` does not isolate registered jobs from explicit gateway cleanup: `process_registry.kill_all(source="gateway_shutdown")` can terminate them even with `persist_on_release=true`. Drain or wait for natural completion, or obtain approval for a separately supervised and safely resumable handoff before stopping the gateway. Do not edit registry internals or assume a cgroup boundary defeats an application-level kill.
- Reconcile a vanished scope with its retained `logs/process-results/proc_*.json`, the application's completion/state artifact and the manager's journal `USER_INVOCATION_ID`. Exit 0 plus application completion can establish natural completion; `exit_code=-15`, `completion_reason=killed`, `termination_source=gateway_shutdown` establishes interruption, not successful preservation. Preserve that failure and respect the task's host/data-transfer scope before resuming.
- Inspect receipt `stages` and PM outcomes as well as `steps`: a successful already-current update can have `steps=[]` while dependency/build results live in `stages`. An `environment_rebuild`/`pm_venv_rebuild` value of `ok=false, reason="already in sync"` is not a dependency failure when `pm_exit_code=0` and `pm_sync_outcome="ok"`.
- Validate the assistant answer separately from CLI metadata in inference canaries. `--source tool` can append a `session_id:` trailer after `SMOKE_OK`; retain raw output, strip only the documented metadata trailer, and require the remaining answer to equal the canary exactly.

## Cleanup after acceptance

- Preserve the initial failure record and any corrected verifier result. Keep backups/logs private and separate from a broad disposable scratch sweep.
- If installation, runtime and required interactions are accepted and the maintenance unit has no process, use `terminal` to issue `systemctl --user reset-failed <exact-maintenance-unit>` only when cleanup is authorized.
- Read the exact unit back. Transient-unit garbage collection may yield LoadState=not-found, ActiveState=inactive, MainPID=0; that is expected after clearing a completed failure.
- Verify live Desktop/gateway/dashboard PIDs/invocations did not change as a cleanup side effect. Do not remove the Desktop relaunch unit merely because the supervisor finished.
- Do not install a recurring cleanup job or suppress future failures as part of this action.

Good: clear an independently accepted, completed historical supervisor and retain its evidence.
Bad: restart the updater, reset every failed unit, stop the active Desktop relaunch unit or erase receipts to make an alert disappear.

## Failure reconciliation

- Unknown/active updater outcome: inspect the existing cgroup, logs and correlated receipt; do not replay apply.
- Native receipt failure or unresolved follow-ups: retain failed state and diagnose the actual step before accepting.
- Controller-only verification failure: independently verify with correct managed runtime/tool versions and process topology, record a correction while retaining the initial result, then consider exact-unit cleanup.
- Gateway/dashboard recovery failure: preserve source/runtime facts and restore supervision deliberately. A trap starting services is not proof of functional recovery.
- Desktop relaunch failure: distinguish executable absence, process-detection error, shared-gateway topology and authentication failure. Do not kill unrelated instances or invent display/session credentials.
- Code/database incompatibility: do not promise git-only rollback. Shared profile/session schemas may require a matching runtime and offline data recovery point.
