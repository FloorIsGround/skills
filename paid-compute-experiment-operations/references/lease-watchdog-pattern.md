# Lease Watchdog Pattern

This reference gives an implementation-neutral pattern for unattended cleanup of billable remote compute. Adapt provider commands through the provider-specific skill.

## Lease record

Use one JSON record per resource or a small atomic JSON registry:

```json
{
  "provider": "example-provider",
  "resource_id": "<provider-resource-id>",
  "created_at": "2026-07-31T12:00:00Z",
  "stop_at": "2026-07-31T16:00:00Z",
  "destroy_at": "2026-07-31T16:30:00Z",
  "state": "active",
  "run_id": "example-run",
  "expected_results": ["results/report.json", "artifacts/model/"],
  "local_checkpoint_marker": null
}
```

Write updates atomically with a temporary file plus rename. Lock the registry so overlapping timer ticks cannot issue duplicate lifecycle operations.

## Watchdog state machine

```text
active
  | now >= stop_at
  v
stopped_for_grace
  | now >= destroy_at
  v
destroy_requested
  | provider confirms absent
  v
destroyed
```

Branches:

- If the provider already reports the resource absent, mark `destroyed` idempotently.
- If stop fails transiently, retry on the next bounded tick and alert once.
- If destroy fails, retain `destroy_requested`, alert, and retry with a capped backoff.
- Never extend a lease automatically. Extension requires an explicit operator action that writes a new deadline.

## Independent scheduler

Use a provider-native lifetime limit or a scheduler that will run when the orchestrating process exits. Test expiry, transient API errors, and already-released resources against fixtures before relying on it. Give the watchdog only the permissions needed to inspect and release the leased resource. Confirm the target identity and current state before each mutation.

## Data-preservation policy

The normal completion path must retrieve and validate results before destroy. The watchdog is a hard budget ceiling, so long jobs need periodic off-instance replication. A practical two-stage policy is:

1. stop at the hard compute deadline to arrest the dominant charge;
2. retain storage for a short grace period;
3. destroy at the immutable deadline even if the orchestrator remains unavailable.

The grace period is a cost/data-loss tradeoff. Record it before provisioning rather than deciding after failure.

## Verification evidence

Retain:

- provider-native destroy response;
- provider-native active-resource listing after destroy;
- lease state transition timestamps;
- remote checksum manifest captured before normal teardown;
- matching local checksum manifest;
- final archive checksum;
- local artifact validation output.

Do not log API keys, SSH private keys, environment dumps containing secrets, or full account records.
