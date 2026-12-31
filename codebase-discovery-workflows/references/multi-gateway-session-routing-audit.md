# Multi-Gateway Session Routing Audit

Use this reference when a desktop/chat client can create sessions but follow-up turns return `404 Session not found`, particularly when several gateways expose the same profile name.

## Identity invariant

A profile name is only unique within one gateway. A durable session route therefore needs:

```text
(connection_id, profile, stored_session_id)
```

An explicit local source such as `connection_id: "local"` is ownership metadata, not the absence of a connection.

## Discovery workflow

1. Separate build diagnostics from runtime evidence. Ineffective-dynamic-import and plugin-timing warnings describe chunking or build cost unless runtime evidence shows the imported module failed to load.
2. Trace the successful create request and failing follow-up request through renderer state, REST helpers, IPC, connection router, gateway RPC, backend session lookup, and storage.
3. Compare the source used for `session.create` with metadata lookup, transcript fetch, resume, activation, usage, and prompt submission.
4. Inventory every path that seeds a session row:
   - optimistic insertion after create;
   - sidebar/list responses;
   - direct by-id lookup;
   - search and recovery paths.
5. At each boundary, record whether the row carries both `profile` and `connection_id`. If it carries only `profile`, test whether the profile-only router selects a legacy primary or another same-named backend.

A gateway restart cannot reconstruct ownership metadata discarded by the client.

## Root-cause pattern

A common failure sequence is:

```text
create on explicit local/default
  -> optimistic or decoded row keeps only profile=default
  -> next-turn resolver builds a profile-only route
  -> router chooses legacy remote/default
  -> remote store does not contain the session
  -> 404 Session not found
```

The missing owner originates when rows are created or decoded, not in the final resume RPC.

## Implementation pattern

Capture the request's connection scope before awaiting the response, then stamp it onto returned session rows when the backend did not already provide an owner. Preserve backend-provided ownership because aggregated responses may already contain per-row routes.

Apply the same rule to optimistic rows. The immediate second turn must route through the same source that created the session before any list refresh occurs.

Centralize decoding in session API helpers so list, sidebar, and by-id paths agree. Do not infer ownership later from ambient mutable connection state; it may have changed.

## Regression matrix

Use two sources with the same profile:

```text
legacy primary: remote-a / default
active source:  local    / default
```

Assert that:

1. local sidebar/list rows carry `connection_id: "local"`;
2. local direct by-id rows carry the same owner;
3. a new optimistic row captures the local owner;
4. resolving that row for a second turn avoids profile-only fallback;
5. metadata, transcript, resume, activation, usage, and prompt requests use the connection-qualified route.

Run the focused tests red first, then targeted tests, typecheck/lint, the broad UI suite, a production package build, and a real two-message continuation against the packaged app.

## Pitfalls

- Do not patch a build warning unless the reproduction identifies chunk loading as the failing boundary.
- Do not normalize explicit `local` to null in a connection registry.
- Do not patch only resume: ownership may already be missing from cached rows.
- Capture connection scope before dispatch, not after `await`, to avoid connection-switch races.
- A successful build/package is not a live continuation test. Keep the two-message runtime check as an explicit acceptance criterion.
