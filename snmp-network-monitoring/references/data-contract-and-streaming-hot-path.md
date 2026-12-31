# Data-contract and streaming-hot-path review

Use this reference when changing the Go collector → REST/WebSocket → browser dashboard boundary while preserving graph/replay behavior.

## Contract reconciliation checklist

1. **Inventory only implemented routes.** Provide a machine-readable API root (for this project, `GET /api/v1`) and keep future target endpoints clearly labeled as planned. Do not let a roadmap masquerade as callable API documentation.
2. **Use typed success and error envelopes.** Prefer named Go/TypeScript response types over `map[string]any`; REST errors should have stable `code` and `message` fields.
3. **Make interval semantics explicit.** Use half-open history windows `[from,to)` and sequence-based replay (`sequence > after_sequence`). Test the upper boundary.
4. **Treat series IDs as opaque.** They contain `/`; parse history IDs from a known path prefix/suffix. Sort discovery lists for deterministic UI/storage behavior.
5. **Separate snapshot and replay semantics.** A full snapshot is authoritative retained-window state and carries `start`, `end`, and `missing_count`; a replay is a mergeable sequence tail and omits window metadata. Include `response_to` and `series_id` on scoped errors.
6. **Reject false capabilities.** If downsampling is not implemented, accept only raw history instead of echoing a requested `1m` token over unaggregated data. Unknown series, malformed timestamps, unsupported resolution, and wrong HTTP methods need deterministic status/error responses.
7. **Preserve exact counters across Go→JSON→browser.** Go `uint64` counters are not exactly representable as JavaScript numbers above `Number.MAX_SAFE_INTEGER`. For backward-compatible JSON, retain the numeric field and emit an optional decimal-string companion (for example, `raw_counter_exact`) only when unsafe; TypeScript consumers requiring integer identity prefer the string. Native/binary durable stores may keep 64-bit integers directly.
8. **Validate startup identity hazards.** Reject duplicate effective stable keys, invalid interface indexes/ports, unsupported SNMP modes, and enabled devices with no active interfaces before pollers start.
9. **Expose bounded-retention coverage.** A raw history response can contain fewer samples because collection started recently or because the ring dropped old data. Additive `retained_from`, `retained_to`, `ring_size`, `ring_capacity`, and `truncated_before` metadata lets clients distinguish those cases without changing sample semantics. For snapshots, include retained coverage only on authoritative full-window replies, never replay tails.
10. **Define replay rotation by the next requested sample.** `after_sequence=N` asks for `N+1...`; report `buffer_rotated` only when `N+1` predates the oldest retained sequence. Thus `after_sequence=0` is valid when sequence 1 is still retained.

## Measurement-time semantics

For a canonical sample:

- `scheduled_at`: monotonic scheduler deadline represented as wall time;
- `sampled_at`: time immediately after the SNMP operation completed or timed out;
- `received_at`: time sample construction completed;
- `interval_ms`: difference between successful measurement timestamps, not configured cadence.

Do not timestamp the observation at request start if rate math claims to use actual observation time.

Keep **sample quality** separate from **sequence absence**. A timeout sample still occupies a sequence slot and is unusable because of `quality: timeout`; `missing_count` counts only absent sequence numbers between retained samples. Consumer-side staleness is elapsed time since delivery and does not rewrite retained samples. Document only quality states the current collector emits, while clearly marking reserved schema values.

## Low-risk hot-path reductions

### Browser ingestion

WebSocket frames may arrive in a burst before one `requestAnimationFrame` flush. Group pending samples by `series_id`, then append each ordered group with one backing-array copy and one shared store update. Preserve duplicate rejection, gap detection, replay requests, and capacity trimming.

Canonical decoded samples are immutable. Cache repeated RFC3339 parsing by object identity (for example, a `WeakMap<object, number>`) rather than reparsing the same `sampled_at` in graph arrays, cadence discovery, ticks, and statistics.

Do not optimize blindly: benchmark realistic 400–520-point panel buffers separately from stress-sized 7k+ buffers and multi-panel flushes.

### Go WebSocket fan-out

The collector sink must never block on a client. Marshal a frame once, attempt bounded non-blocking enqueue per subscribed client, remove slow clients under the hub lock, and close sockets after releasing that lock.

Do **not** close a producer-visible send channel while snapshot/replay/read-loop goroutines can enqueue. Use an idempotent `stopCh` plus a non-blocking `enqueue` helper; leave the send channel unclosed so concurrent producers observe stop state instead of panicking. Close the network connection to wake blocked reads. Verify with `go test -race` and a full-queue slow-client test.

## Dev mock parity requirements

A mock is a protocol implementation, not decorative sample data:

- Use RFC 6455 length-127 framing for server payloads above 65,535 bytes.
- Advance each series sequence exactly once per simulated collector tick, then fan the same frame to every subscribed client.
- REST history, snapshots, and replay must be pure reads; they must not increment live sequence/counter state.
- A deliberately dropped broadcast still consumes a sequence, making replay testable.
- Return the same `response_to`, scoped error, method, route inventory, and history-boundary semantics as the Go server.
- Exercise a large multi-panel snapshot; small frames do not test length-127 encoding.

## Storage-neutral 400-observation seam

Do not bind the collector contract to a key-value vendor or model tensor. Add a collector-side fan-out sink:

```text
canonical Sample -> live WS + bounded ring
                 -> 400-observation window builder -> replaceable KV sink
```

A graph's 400-point cap is a lossy render budget, not an analysis contract. An anomaly window must contain 400 raw, sequence-addressed slots. Because collector sequences may restart at 1 after process restart, durable identity must include a collector `generation_id` (boot UUID/epoch) in addition to opaque `series_id` and window ordinal/end sequence; `series_id + end_sequence` alone collides across restarts. Escape the opaque series ID in keys.

Windows should be sequence ordered, idempotent within a generation, revision-aware until finalization, and immutable once finalized. Represent partial windows, missing sequences, and low-quality-but-present samples separately. Do not silently pad, zero-impute, normalize, or discard quality in storage; JSON cannot encode NaN, so tensor masks/imputation belong to a versioned Tesseract/model adapter. Record window stride (400 for non-overlap or smaller for rolling windows) with training metadata. Build windows from the raw collector sink, never browser state, graph decimation, REST ring retention, or future downsampled history.

## Verification gates

- Go unit tests plus `go test -race` for API/ring fan-out.
- Contract tests for machine-readable route inventory, slash-containing IDs, half-open history, structured errors, retention/truncation metadata, exact-counter companions above `2^53-1`, full-snapshot/replay field differences, next-requested replay rotation, and scoped `buffer_rotated` errors.
- Frontend tests for batch append parity, replay preserving REST history, malformed-frame rejection, and targeted re-snapshot fallback.
- Typecheck, zero-warning lint, production build.
- Live mock smoke with multiple clients and a >65,535-byte snapshot; confirm all clients see identical per-series sequences and history reads do not advance them.
- Remove temporary benchmark/audit artifacts before final lint/commit; read-only reviewers should not write into the active checkout.
