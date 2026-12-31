# Read-only Windows space audits over SSH

## Establish identity and collect capacity first

Use the configured strict SSH alias and verify the remote hostname/account. Query Get-Disk, Get-Partition and Get-Volume to map drive letters to physical devices. Get-PhysicalDisk health and Get-StorageReliabilityCounter are reported counters, not a complete SMART or performance diagnosis. Do not interpret missing counters as zero errors or zero wear.

## Inventory without multiplying disk I/O

Prefer a single metadata enumeration per physical disk, saving the result on the controller. Native Python os.scandir with stat(follow_symlinks=False) can collect directory sizes and largest-file metadata without reading file contents. Skip Windows reparse points and offline placeholders, record errors/skips, and report logical sizes rather than guaranteed reclaimable bytes. Bound scans with a deadline, preserve the pending-directory stack, and mark unfinished passes partial. Check the deadline inside large directory iterations as well as between directories. Do not recursively hash every file or unpack archives just to rank storage use.

A discovered Windows Hermes venv python.exe can be a broken uv trampoline. Inspect py -0p and use an already-installed working interpreter; do not install or repair Python merely for a read-only audit.

When tool output is spilled/truncated, parse the full saved output rather than the inline head/tail fragment. Single-line JSON can also exceed read_file's per-line display limit; use a local parser on the exact spilled file and print a bounded summary. Terminal output files may append a footer after JSON, so decode the initial JSON value rather than assuming the whole file is pure JSON.

## Concurrent owner cleanup

Treat snapshots as time-specific. When the owner is deleting files during the audit, refresh volume free space and the changed directory inventory before presenting current totals. Do not reconcile directory sums from different timestamps as one coherent snapshot. Do not attribute the owner's deletions to the agent.

## Existing WinDirStat

Check the installed executable version and existing process before launching another scanner. A running process does not prove a scan completed. Use its existing view as a cross-check when accessible; do not assume modern command-line/export/MFT features exist in an older installation. Do not launch GUI automation on the controller as if it controlled the remote Windows interactive session.

## Delegated classification and parent reconciliation

1. Separate disk collection from semantic analysis: give analysts one shared immutable inventory and bounded copied evidence, with a baseline path-to-SHA-256 manifest. Assign disjoint evidence/report directories and repeat the no-source-access/no-mutation boundary in every child brief. Keep source-host writes, cleanup, transfers, compression, game launches and archive extraction parent-owned; analysis authorization grants none of them.
2. Require exact source paths, measured logical bytes and collection time, purpose/outcome, active references, unique-data/rebuildability assessment, keep/archive/conditional-delete/review disposition, confidence, meaningful evidence references and deletion prerequisites. Require a narrow missing-evidence list rather than permission to fill gaps through fresh scans.
3. Reconcile one nonoverlapping action partition in the parent. Cover every inventoried leaf exactly once, include explicitly excluded/unknown trees, and verify counts and sums programmatically. Inspect the inventory schema first: a flat directory bin may contain only direct files, not its recursive descendants. Keep explanatory parent/case totals outside additive action rows.
4. Independently compare baseline hashes and collected bodies with recorded source hashes where available. Validate each unit's path membership, bytes and duplicate counterpart, not just the reviewer's declared totals. Distinguish these local snapshot checks from current source, heavy payload and restore verification.
5. Resolve missing-evidence requests against all already-collected related snapshots before touching the source again. Cross-reference existing provenance/outcome reports by exact path and fields; request only the remaining evidence that could change a material retention decision. Queue necessary live reads through the parent after the current bulk transfer releases that physical disk, one disk-heavy operation at a time.
6. Treat recommendations as analysis, not approval or proof that an archive exists. Keep original backups and unique reports protected until the owner approves a concrete action list. A finished evidence-limited review may legitimately clear no bytes; state the largest conditional opportunities and their specific missing checks instead of relaunching analysts to manufacture a deletion result.

## Experimental projects and recovery chains

- Partition authored source, frozen harness/probe revisions, successful and failed run records, acquired third-party payloads, runtime binaries, worlds/databases and archives before deciding retention; these have different uniqueness and dependency risks.
- Preserve failure reports alongside fixes and later passes because they explain the changed gates and limitations. Compare adjacent code revisions and same-case source/deployed copies byte-for-byte before calling either redundant; a later version may omit useful work.
- Separate original accessible-root recovery, a selected platform-specific restore, pre-first-run rollback and post-run writes. Case-only aliases, omitted Linux/runtime/history members and configuration changes can make those scopes intentionally different. A pre-run tar cannot recover unique later world or database writes.
- Read outcome fields and raw-log context, not just a top-level pass flag. Startup/save/clean shutdown, database structural checks, native persistence after restart, real-client synchronization and accepted migration are separate milestones. A simulator or stubbed action scheduler does not establish real-client behavior.
- Treat equal-sized server trees, similarly named archives and interrupted partials as comparison targets, not proven duplicates. Verify exact membership/content and completed-counterpart coverage before proposing removal, and retain a usable pinned build plus every unique state delta.
- Separate historical recorded hashes from hashes recomputed now, and distinguish archive-payload hashes from hashes of report files that describe those archives; they identify different objects.
