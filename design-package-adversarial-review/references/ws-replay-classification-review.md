# Reviewing WS frame-classification / replay-merge fixes (streaming telemetry graphs)

Use when the diff under review changes how client-side WS frames are routed or
merged — e.g. "replay replies arrive as `snapshot` frames but with only the gap
tail; the store's authoritative `mergeSnapshot` was wiping older REST history;
fix adds `mergeReplay` and routes snapshot frames through it while a replay is
pending". Worked case: snmp-traffic-monitor replay-preserving history fix
(branch feat/dither-kit-proto, uncommitted at review time). Read-only review,
no edits/commits.

## The core pattern: routing frames by a mutable "pending request" marker

The fix classifies a frame with `isReplay = pendingReplays.has(series_id)` and
routes to mergeReplay vs mergeSnapshot, then unconditionally clears the marker.
This is a boolean, not a request identity — the heart of the adversarial check:

1. **Is the marker consumed by ANY frame of that type, not just the intended
   reply?** `clearPendingReplay` runs after every snapshot frame for the series.
   If two snapshot frames for one series can be in flight, the first consumes
   the marker and the *real* replay reply is misrouted to the authoritative
   merge → **the exact reported bug recurs** (verified by simulation: 402 held
   samples wiped to the 2 replay samples).

2. **Can two frames of the same type be in flight per series?** Enumerate every
   producer of that frame type (server-side): replay replies, explicit
   `requestSnapshot` responses, initial subscribe snapshots, rotation
   re-snapshots. Then determine which pairs can overlap.

3. **Global clears wipe all markers while a reply is in flight?** A
   `buffer_rotated` error carries NO series_id, so the handler clears *every*
   series' marker and re-snapshots all of them. An in-flight replay reply that
   arrives after the clear is misrouted. Before calling this a regression, run
   the convergence argument: the re-snapshot that rotation triggers would wipe
   the same history anyway, so the misroute converges to *by-design* behavior.
   Classify as "the fix's guarantee is narrower than it looks", not as a
   regression — unless a non-rotation producer of the second frame exists.

4. **Check both misrouting directions, they have different severities:**
   - replay reply → authoritative merge = **history wipe** (the original bug;
     severe, but only reachable via the races above);
   - authoritative snapshot → replay merge = stale pre-rotation data kept for
     one frame (self-heals: the marker is consumed by that very frame; minor).
   Always say which direction is reachable and under what interleaving.

## Do the ordered-stream analysis BEFORE claiming a race is reachable

Read the server's write path, don't assume. In this server, all frames go
through one buffered send channel per client → per-connection FIFO, and
`subscribe` does **not** send an initial snapshot (`setSubscriptions` only sets
the subscription map) — the only snapshot frames in the common flow are replay
replies. Conclusion: exactly one snapshot frame per series in flight in the
normal case → the marker classification is sound in practice, and the race
requires the rotation interleaving. State this positively in the report; it
converts a scary-looking race into a bounded, low-probability one.

## Server-side grounding for replay semantics (grep, don't trust the doc)

- Replay replies are **contiguous suffixes**: `ring.After(seq)` returns all
  samples with sequence > afterSeq, or `(nil, maxSeq, rotated=true)` when
  afterSeq < minSeq → server sends `error: buffer_rotated` (no series_id).
  So a non-rotated reply never leaves a partial hole — union-merge is safe.
- Replay replies leave `missing_count`/`start`/`end` as Go zero values (0 and
  year-1 timestamps) while windowed snapshots set them — a *fragile* wire-level
  distinguishing signal. Robust fix directions: server echoes `after_sequence`
  / a request id in the reply; or the client stores the expected reply and only
  consumes the marker on a match (needs a correlation field).

## Merge semantics to verify for replay vs authoritative paths

- Replay merge = **union, keep older history** (the point of the fix).
  Authoritative merge = drop held samples older than the snapshot floor, keep
  held samples newer than lastSequence (live tail). Make sure the fix didn't
  accidentally swap these.
- `lastSequence` must be `Math.max(held, replyLast)` — never regress when a
  live tail flushed while the reply was in flight.
- Dedup by sequence with the reply copy winning is fine (same source sample);
  capacity handled via `slice(-capacity)` keeps newest.

## rAF-batched ingestion interplay

Live samples arriving between gap detection and the reply sit in a pending
queue; after the reply merge advances lastSequence, they flush and are rejected
as duplicates. Benign when replies are contiguous suffixes (reply covers them —
no loss). Note it as verified-correct, don't flag it as a bug.

## Verification technique: temp adversarial test, then delete

Write a throwaway vitest file in-repo (e.g. `adversarial.tmp.test.ts`), run it,
then delete it and confirm `git status` is back to the pre-review baseline.
Shape: (a) merge-semantics cases — replay merge preserves REST history where
authoritative merge wipes it; live-tail-ahead preserved; capacity rotation;
dedup contiguity; empty reply no-op; lastSequence non-regression; (b) routing
cases — simulate the store's exact predicate for both misrouting
interleavings. The store's `onServerFrame` is usually private, so replicate its
inline `isReplay ? mergeReplay : mergeSnapshot` predicate in the test and say
so. This converts "I think a race exists" into a demonstrated finding with
sample counts.

## Reporting shape

SHIP/BLOCK verdict first. Races found this way are usually "moderate, not a
regression — converges to by-design behavior; recommend tying the marker to the
request". Include the verified-correct list (server write-path FIFO, no initial
snapshot on subscribe, `ring.After` suffix semantics, merge functions exercised
by the temp tests). If the working tree changed mid-review (parent iterating on
the findings), re-capture the final diff and re-run tests/typecheck on the final
state before reporting.
