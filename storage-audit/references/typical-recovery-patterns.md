# Typical storage recovery patterns

Use this decision guide after establishing the owning host, exact filesystem and current capacity. Historical cleanup figures are not forecasts for another machine.

## Choose a low-disruption candidate

| Candidate | Check first | Preferred action |
|---|---|---|
| Python package cache | Link sharing with installed environments; active cache locks | Use the package manager's prune/clean operation, and estimate actual reclaimable blocks rather than standalone directory size. |
| Downloaded model weights | Service/config references, open handles and memory maps, exact re-download availability | Keep active fast-storage models; propose deletion or cold preservation only for explicitly approved unused weights. |
| Editor/toolchain versions | Current process, extension/runtime dependencies, last-use metadata | Retain the active version and remove only proven obsolete versions after approval. |
| Docker data | Exact daemon/context, container references, Compose image requirements, shared-layer accounting | Separate application data from engine storage; choose exact unused objects rather than blanket system/volume pruning. |
| Game/project experiments | Authored code, failure evidence, pinned runtimes, unique world/database state and recovery relationships | Preserve useful evidence; investigate large duplicate runtime payloads before small text duplicates. |
| Migration or maintenance backups | Operation completion, archive role, retained independent recovery and restore coverage | Remove only specifically approved superseded copies after verification. |

Do not label these operations universally zero-risk. A cache can share blocks with a virtual environment, model weights can be actively mapped, and an apparently unused image can still be required by a dormant service.

## Execute and measure

1. Show exact candidate paths, current sizes, dependencies and risk; distinguish delete/rebuild, preserve/move and keep-fast/local.
2. Obtain concrete authorization for non-cache changes. Keep explicit exclusions unchanged; a request to leave Docker alone is not permission to reinterpret unused images or volumes as outside that exclusion.
3. Apply the relevant verification gate from SKILL.md and its topical references. Do not use recursive deletion of an entire mixed project tree to remove a few proven duplicates.
4. Read back exact target state, then measure filesystem free space on the same mount used for the baseline. Report concurrent owner changes separately.
5. Report logical bytes selected, bytes actually removed and observed free-space gain as distinct values. Shared links, compression, allocation and unrelated writes can make them differ.

For inode-safe estimates and Docker attribution, use `references/reclaimable-block-accounting.md`. For Windows folder preservation and guarded source removal, use `references/windows-curated-drive-migration.md`. For report-driven experiment retention, use the classification procedure in `references/windows-readonly-space-audit.md`.
