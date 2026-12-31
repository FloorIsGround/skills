# Recovering legacy intelligence/classification projects

## Discovery rules

- Survey both historical and relocated source roots before concluding a project is gone. Distinct historical and relocated roots (e.g., `~/Desktop/servers/<legacy-project>` and `~/projects/servers/<relocated-project>`) may both hold useful code; `~/projects` can be a symlink into a bulk-storage mount (`<bulk-mount>/projects`). A walker that refuses symlink traversal can miss the second tree unless it is supplied as an explicit root.
- Search conceptual source names and design artifacts as well as executable code. An original OSINT architecture can survive as `osint_spec.pdf` even when the classifier directory is empty.
- Treat `~/Backups/<legacy-host>/` as preservation metadata unless a current file inventory proves an archive exists there. Recovered projects are under `~/Recovered/<legacy-host>/projects/`; do not conclude that metadata-only backups mean the projects were lost.
- Inspect unborn repositories and untracked files directly. An empty Git history does not mean an empty implementation. Preserve dirty recovered trees without repairing Git pointers or executing setup scripts.
- Keep remote history searches bounded and read-only. Discover SQLite schema first, join FTS row IDs to original messages, quote hyphenated phrases for FTS, and distinguish real user requests from injected memory/compaction or notification text.

## Implementation versus ambition

- Read entry points and stage dispatch before crediting a specification. A complete classification design, an ingestion CLI, and an empty `classifier-service` can coexist.
- Trace fallback provenance. A dashboard may put seeded examples into its normal feed cache when collection fails; degraded health alone does not make those items safe as evidence.
- Distinguish generic classification, participant-transcript coding and pedagogical relevance scores from an operational OSINT relevance gate. Reuse orchestration patterns without mixing private data or label semantics.
- Inspect stubs explicitly: empty READMEs, a bare FastMCP initializer, `export {}`, zero-valued impact/urgency and placeholder categories do not establish a working service.

## Verify the corpus without waking the system

- Use the existing database client's interpreter without importing project startup code. Set PostgreSQL `default_transaction_read_only=on`, a connect timeout and statement timeout, then verify `SHOW transaction_read_only` before querying counts.
- Compare downloaded metadata with actual file existence and byte sizes. Hash a deterministic sample when proportionate and report precisely: all-file existence/size checks are not all-file integrity verification.
- Query extraction/result stores separately from downloaded assets. Thousands of PDFs can coexist with zero extraction/classification records; raw data is not a labeled benchmark.
- Inspect unit states and timers without starting them. Inactive oneshots alone do not prove a paused schedule; check the timer manager too.

## Reuse decisions

Keep stable identities, raw artifacts, hashes, leases/retries, source policies, taxonomy versions and telemetry. Replace uncalibrated YES-rarity heuristics with measured precision/recall, audit early-NO branch misses, keep uncertain outcomes distinct, and prohibit automatic promotion of source/model text into trusted policies. Use a frozen manually labeled corpus slice before commissioning new web collection. A successful offline pilot does not prove live-web coverage or commercial rights.
