# SNMP Traffic Monitor project state (2026-08-10)

Ongoing open-source replacement for SNMP Traffic Grapher: centralized SNMP collection, live/historical multi-panel monitoring, explicit quality/gaps, and optional anomaly processing. Working name: SNMP-AGG.

## Repository and workflow

- Repo: `<repo>/snmp-traffic-monitor`
- Remote: `git@github.com:FloorIsGround/SNMP-AGG.git`
- Active branch: `feat/dither-kit-proto`
- Privacy-preserving Git identity: use a GitHub noreply address (`<name> <<id>+<user>@users.noreply.github.com>`).
- Real addresses/communities/tokens stay in ignored `.local/` state; tracked files use loopback/documentation placeholders.
- Dither renderer consolidation was committed/pushed through the review-fix commit. The later data-contract/hot-path once-over described below was still **uncommitted and awaiting final verification** when this reference was updated; inspect live Git state before resuming or claiming green.

## Implemented architecture

- **Collector:** Go + gosnmp v2c, one goroutine per device, absolute-deadline polling, canonical per-interface samples, actual elapsed-time rate math, bounded per-series rings, collector self-metrics.
- **API:** read-only REST plus sequence-numbered WebSocket stream. Implemented routes are documented separately from the target roadmap.
- **Dashboard:** React 19/Vite 5/shadcn preset `b1s9bqiDQ`; Dither Kit is the sole Canvas graph renderer. uPlot, dual-renderer selection, and renderer preference were intentionally removed.
- **Streaming behavior:** panel-driven subscriptions, bounded per-series browser buffers, full snapshots, sequence-gap replay, buffer-rotation re-snapshot, REST-history preservation across replay, pause/resume/refresh and hover inspection.
- **Durability/anomaly:** no durable metric KV is selected or implemented. A storage-neutral 400-observation window seam is designed for later evaluation of simple KV candidates and NVIDIA Tesseract AD preprocessing.

## Canonical contracts

Current implemented documentation under `docs/schemas/`:

- `http-api.md` — callable route inventory, statuses, structured errors, half-open history, explicit exclusions
- `websocket.md` — subscribe/unsubscribe, full snapshot vs replay response semantics, live samples, health, scoped errors, recovery/backpressure
- `sample.md` — canonical observation, sequence identity, timestamp/rate meaning, numeric precision limits
- `quality.md` — emitted vs reserved quality values and consumer masking rules
- `config.md` — actual startup JSON shape and known per-interface cadence limitation
- `analysis-window.md` — design-only vendor-neutral 400-observation envelope

Go types in `internal/schemas` and TypeScript types in `web/src/lib/types.ts` mirror the implemented wire contract. `GET /api/v1` is intended as the machine-readable implemented route inventory. `PROJECT_PLAN.md` contains target endpoints and must not be treated as proof that a route exists.

Important invariants:

- series IDs are opaque and contain `/`; current identity is `{device_id}/{stable_key}`, falling back to `if_index`
- history uses `[from,to)`; replay uses `sequence > after_sequence`
- full snapshots are authoritative; replay tails merge and deduplicate
- timeout samples consume a sequence and carry explicit quality; `missing_count` counts absent retained sequences, not low-quality observations
- browser consumers cannot exactly represent arbitrary Go `uint64` raw counters
- Dither Kit currently does not draw stale-band/annotation overlays; do not claim otherwise

## Recent completed renderer state

- Dither Kit owns `web/src/features/graph/traffic-graph.tsx`.
- Legacy uPlot component/dependency/theme CSS, renderer store/tests, runtime selector, and dead shadcn Select/Radix dependency are gone.
- Behavior retained: adaptive ~400-point history, replay/history continuity, gap recovery, statistics footer, hover point readout, per-card pause/resume/refresh.
- Consolidation verification reached 98 frontend tests plus typecheck/lint/build, Go tests, and live browser smokes before the later contract work added more tests.

## Current uncommitted contract/hot-path once-over

Changes made during the latest session included:

- typed REST success/error shapes and `GET /api/v1` inventory
- deterministic sorted series discovery
- structured method/query/unknown-series validation
- raw-only history truthfulness and half-open window tests
- full snapshot metadata separated from replay tails; series-scoped WS errors
- targeted `buffer_rotated` recovery with legacy fallback
- sample measurement timestamp moved from request start to SNMP completion
- startup config validation for executable v2c identity/profile hazards
- per-animation-frame browser samples grouped by series for one buffer copy per series
- immutable sample timestamp parse caching
- minimal untrusted WS frame validation and safe sequence checks
- race-safe non-blocking Go WS fan-out using stop-aware enqueue rather than closing a producer-visible channel
- mock server length-127 framing, pure history/snapshot/replay reads, one sequence advance per series/tick, same-frame fan-out to all clients, and route/error parity
- new contract and analysis-window documentation

Intermediate evidence reached 108 frontend tests, frontend typecheck, Go package tests, and Go race tests. A final full pass after the last mock/fan-out edits had **not** completed, and temporary benchmark files created by a supposedly read-only reviewer still needed removal. Do not commit/push until the cleanup, final gates, live >65,535-byte mock smoke, and adversarial review finish.

Detailed review workflow: `references/data-contract-and-streaming-hot-path.md`.

## 400-observation anomaly seam

Preferred future topology:

```text
SNMP poller -> canonical Sample -> live WS + bounded history ring
                                -> 400-observation window builder -> replaceable KV sink
                                                                   -> Tesseract adapter
```

Store windows idempotently by opaque series identity plus end sequence. Preserve canonical samples, quality masks, missing-sequence metadata, cadence, and schema/preprocessor version. Do not bake imputation, normalization, model tensor layout, or a provider-specific API into the collector contract before selecting and testing the storage backend.

## Resume checklist

1. Inspect Git status/diff; distinguish intended changes from temporary `.audit-bench`, `zz_bench_audit_test.go`, and `web/src/__audit` reviewer artifacts.
2. Remove only confirmed temporary benchmark artifacts.
3. Run Go formatting, all Go tests, and API/ring race tests.
4. Run all frontend tests, both TypeScript checks, zero-warning ESLint, and production build.
5. Start repaired mock + Vite; verify `/api/v1`, history bounds/errors, two-client sequence identity, snapshot/replay shapes, targeted rotation recovery, and a >65,535-byte snapshot.
6. Browser-smoke multiple Dither panels for preserved history, no console errors, and no frame-processing regressions.
7. Adversarially review actual diff; fix findings.
8. Confirm privacy-preserving Git identity, commit, push, and verify clean/synced state.
