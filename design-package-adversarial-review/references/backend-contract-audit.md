# Backend Contract Audit (worked case: snmp-traffic-monitor Go REST/WS vs frozen docs + TS)

Full read-only audit of a Go REST/WebSocket collector against its frozen protocol docs
(`docs/schemas/*.md`, PLAN §6.3/6.4/7.2/11) and the TypeScript client contracts
(`web/src/lib/types.ts`, ws store/buffer/client, rest client). Commit `b816a1d`
(feat/dither-kit-proto). This is the companion to `adaptive-window-history-review.md`
(client-side window/history) and `ws-replay-classification-review.md` (replay frame
classification) — here the whole server surface is the target.

## Methodology that found the most

- **Read order matters: normative docs first, then TS types, then implementation.**
  Docs are the checklist; TS types show what consumers actually rely on (incl. optional
  `response_to` fallback that masks server omissions); implementation is the evidence.
- **Grep for every documented error code / param / field.** A code present in docs AND
  TS types but never emitted by the server (`not_found`) is a dead claim. Confirm each
  WS request type is handled and each REST route exists.
- **Echoed-but-ignored params.** A response field built as `q.Get("resolution")`
  round-trips garbage verbatim (`resolution=banana` → `"resolution":"banana"`) and proves
  the param is decorative. Grep the response-construction sites.
- **Method validation.** Go `http.ServeMux` patterns match ANY method: every handler
  without an `r.Method` check returns 200 for POST/DELETE on GET endpoints.
- **Route catch-alls swallow documented endpoints.** `/api/v1/series/` handler treats any
  suffix as a series ID, so the documented-but-unimplemented `/series/{id}/annotations`
  silently returned an empty HISTORY 200 for a bogus series id.
- **Zero-value serialization.** `time.Time{}` encodes as `"0001-01-01T00:00:00Z"`; a bare
  `int` field encodes 0 unconditionally. Partial frames (replay replies) leak both when
  the struct lacks `omitempty` on `start`/`end`/`missing_count`.
- **Trace the data producer before trusting a counter's meaning.** The collector
  increments `seq` and emits a sample EVERY poll, including timeouts. Ring sequences are
  therefore contiguous, and `missing_count` (a sequence-gap counter) is ~always 0 — while
  quality.md:35-36 claims history reports timeout/stale intervals via `missing_count`.
  Doc-vs-behavior mismatch only visible by reading the producer.
- **Numeric type-precision cross-check.** uint64 → JSON number → JS `number` silently
  rounds above 2^53. `raw_counter` (ifHCInOctets) crosses 2^53 in DAYS at ≥40 Gb/s
  (~9 days at 40 Gb/s, ~3.5 at 100). `sequence` is safe (~2^53 s ≈ 285M yr at 1 Hz).
- **WS hub concurrency.** `close(c.send)` in broadcast/unregister racing reader-goroutine
  blocking sends (`c.send <-`) is a send-on-closed-channel panic that kills the process.
  Reader sends must be non-blocking with a `select` on `stopCh`.
- **Comment-vs-code.** "returns a sorted snapshot" with no `sort` → map-iteration order
  feeds first-run panel adoption non-deterministically.

## Findings snapshot (evidence lines, commit b816a1d)

- HIGH: `internal/api/ws.go:56,79` close(c.send) races readLoop sends at `:189,201,216,219,225` → panic.
- HIGH: `internal/api/server.go:112` resolution echoed, never validated/applied; ring cap 900
  (`cmd/collector/main.go:29`) → 24h history returns ≤900 raw samples, no coverage/truncation
  flag, while `docs/schemas/sample.md:114` claims server-side resolution selection; TS
  `types.ts:187-189` picks `1m` for >2h but `history-loader.ts:19` forces `1s`.
- MED: `internal/ring/ring.go:98-100` missing_count = sequence gaps only; producer always
  emits (`internal/collector/device.go:171-173,187-227`) → ~always 0 vs quality.md:35-36.
- MED: `internal/api/ws.go:219-225` replay replies emit zero `start`/`end` +
  `missing_count:0` (`schemas.go:80-82` no omitempty).
- MED: uint64 `raw_counter` → TS `number` (`types.ts:28-29`) → precision loss.
- MED: no method checks in `server.go:91-93,98-118,121-131,134-139`; `parseTime`
  (`:154-163`) silently defaults on garbage instead of 400.
- MED: unknown series → REST 200 empty + `next_sequence:1` (`ring/registry.go:63-69`),
  WS empty snapshot; documented `not_found` (websocket.md:84, types.ts:108) never emitted.
- MED: `/series/{id}/annotations` served as empty history 200 (`server.go:98-118`).
- LOW: `ring/registry.go:51` comment claims sorted Series(), no sort.
- LOW: `ring/ring.go:116-118` replay `after_sequence:0` on a live ring → spurious `buffer_rotated`.
- LOW: server `to` inclusive (`ring.go:95-96`) vs client `trimToWindow` half-open
  (`buffer.ts:170-171`).
- LOW: server implements `/api/v1/collector/stats` (`server.go:134-139`) but TS stubs it
  501 "not implemented yet" (`rest/client.ts:113-116`) — implemented-surface mismatch.

## Backward-compatible fix patterns

- Add `omitempty` to partial-frame fields (start/end/missing_count) + relax TS to optional.
- String mirror for uint64→JS: keep `raw_counter` numeric, add `raw_counter_exact: string`
  when > 2^53; TS prefers the exact string.
- Add a `truncated`/coverage flag instead of changing data shape or dropping samples.
- 405 + `Allow` header on read endpoints; 404 for unknown REST series; `not_found` error
  frame on WS (matching the documented code); explicitly route `/annotations`.
- WS reader loops: non-blocking send + `select` on `stopCh`; never close the channel while
  a reader goroutine can write.
- Remediation order for such audits: crash risks first, then contract-semantics (resolution/
  missing_count), then serialization/unknown-series, then polish (sorting, edge params).

## Reuse

Any "audit implementation X against frozen contracts + client types" task: use the
checklist in SKILL.md §"Backend contract audits" plus this worked case as the template.
