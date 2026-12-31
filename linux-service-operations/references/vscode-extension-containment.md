# VS Code-family extension incident containment

## Establish the incident and authorization

- Read the vendor's full advisory. A screenshot can identify a package/version but omit key material, persistence paths, update-window details, and affected marketplace. Distinguish Cursor's marketplace from Microsoft's official distribution; the same extension ID is not proof of the same package bytes.
- Translate the user's request into explicit mutation scope: removal, persistence cleanup, update controls, isolation, credential rotation, and service interruption are separate actions. Do not execute vendor remediation scripts merely because an advisory links them. Read them first and preserve legitimate SSH access.
- Do not launch the GUI or extension code to identify installed versions. Read package.json as data using a trusted interpreter with isolated/no-site flags where available.

## Inventory and remove safely

1. Verify each host identity and SSH trust. Inventory desktop and remote stores: `.vscode/extensions`, `.vscode-server/extensions`, Insiders/OSS/Cursor variants, code-server stores, and any custom `--extensions-dir` from running editor processes.
2. Enumerate **all extension subdirectories**, including hidden UUID staging directories, and identify packages by manifest publisher/name. A directory-name glob can miss a complete staged copy of the target.
3. Inspect default and named-profile `extensions.json` indexes and CachedExtensionVSIXs. Preserve evidence timestamps, manifest/entrypoint hashes, and exact original locations without dumping credentials or personal log content.
4. Use each account's own configured SSH context. Readable home-directory metadata does not prove its descendants are accessible. A permission failure must not abort the entire host inventory or become a zero-match result.
5. For authorized removal, quickly move exact, hash-validated package directories and cached VSIXs outside editor-scanned stores, then remove only the target's profile/index entries. Keep quarantine and backups private. Say 'removed from installed locations and quarantined', not 'deleted', if bytes remain preserved.
6. Read back the exact source paths, quarantine destinations, and indexes in a separate operation. Ensure no target package remains under an unexpected staged directory. Do not mistake an unrelated similarly named extension or a standalone CLI for the target.

## Check persistence without damaging authentication

- Search the advisory's exact public-key blob, label, and fingerprints in authorized_keys, including Windows `C:\ProgramData\ssh\administrators_authorized_keys`. Compare public-key fingerprints internally; report matches and hashes, not key-file contents.
- Check the specified files, per-session temp locations, scheduled tasks/LaunchAgents or Linux startup locations, process command lines, and active network connections. Inspect task actions before calling a generic task name malicious.
- Do not contact the attacker endpoint as a test. Inspect local connection tables and retained editor/server installation logs instead. Label bounded log coverage, inaccessible roots, and lack of historical network telemetry.
- No key match is not proof of no compromise. Preserve the distinction between package presence, execution evidence, installed persistence, and credential exposure.
- Preserve original authentication bytes unless an exact authorized malicious-key removal is required. Malicious keys can be concatenated to legitimate lines; deleting the whole matching line can destroy legitimate access.

## Disable automatic extension updates correctly

1. Inspect the installed build's configuration schema/runtime rather than assuming a historical setting type. Older VS Code builds use `extensions.autoUpdate: false`; newer builds use `"off"` with an on/off enum. Check `extensions.autoCheckUpdates: false` separately.
2. Account for Windows version-hashed installation subdirectories: `Microsoft VS Code/<hash>/resources/app`, not only `Microsoft VS Code/resources/app`. Read JavaScript/JSON explicitly as UTF-8.
3. Preserve JSONC comments, trailing commas, encodings, and all unrelated settings. Test the editor on comments, nested objects, strings containing comment-like text, duplicate target keys, BOM/CRLF, and idempotence before fleet mutation. Back up originals and read back parsed values and hashes.
4. Inspect explicit per-extension/publisher auto-update opt-ins. In relevant builds these are stored in the application state.vscdb ItemTable under `extensions.autoUpdate` as a list, distinct from the configuration setting. Global off can still permit explicit opt-ins. Do not blindly edit a live state database and claim the running editor picked it up.
5. Apply client settings across the default and actual named profiles, excluding internal builtin-agent profiles. Protect the intended settings from Settings Sync overrides and exclude a removed extension from sync reinstall when authorized; preserve existing ignore entries.
6. Remote extension updating is client-driven. Application-scoped settings in remote Machine/settings.json are not reliable enforcement. For authorized remote protection, pin remaining user extensions using generated `__metadata.pinned: true` and keep any index `metadata.pinned` consistent. Verify metadata, and use a safe fresh scanner/runtime check when available. Do not claim an in-memory extension host changed merely from a disk write.
7. Leave VS Code application updates, OS patching, unrelated extensions, and legitimate SSH services untouched unless separately authorized. Explain that extension updates are now manual and can still be explicitly enabled by the user.

## Remote execution and verification pitfalls

- Feed PowerShell or Python source via subprocess stdin over SSH. Avoid nested shell one-liners; local shell single quotes can strip PowerShell string quotes before SSH even sees them. Require parseable expected JSON and empty/understood stderr, not exit code 0 alone.
- Verify scheduled-task enumeration itself succeeded and returned a plausible nonzero roster before accepting no task-name match.
- Never format UnicodeDecodeError with repr in reports: it can embed an entire large source file's byte buffer. Use explicit UTF-8 and bounded `type(error).__name__ + str(error)` messages.
- Aggregate host/account coverage and counts in code. Keep durable sanitized evidence outside idle-pruned scratch caches, separate observed negatives from privileged coverage gaps, and avoid declaring hosts universally clean.
