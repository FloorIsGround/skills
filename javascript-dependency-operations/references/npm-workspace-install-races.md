# npm Workspace Install Races

Use this reference when an npm workspace install or Electron build fails with contradictory filesystem-shape errors such as:

- `ENOTDIR` while creating a scoped package directory
- `EEXIST` while creating a workspace symlink
- `ENOTEMPTY` while removing unrelated package directories
- A lifecycle script reporting that its own `install.js` disappeared

A cluster of these errors can indicate two npm Arborist reifiers mutating the same `node_modules` tree concurrently. Do not assume the npm version or deprecation warnings are the cause.

## Diagnose before repairing

1. **Check declared compatibility.** Read the root `package.json` `engines.node` and `engines.npm`, then record the actual Node and npm versions. An in-range version is not proven faulty merely because it appears in the debug log.
2. **Build a process timeline from npm logs.** In `~/.npm/_logs/`, compare nearby logs by timestamp, `verbose title`, `verbose argv`, and `verbose cwd`. Two `npm ci` or `npm install` invocations against the same workspace whose lifetimes overlap are strong evidence of a race.
3. **Look for cross-process mutation evidence.** The strongest signature is one process running a lifecycle script while another cleans, retires, removes, or recreates the same package tree. Multiple failures on unrelated package paths within seconds strengthen the diagnosis.
4. **Distinguish warnings from the terminal error.** Deprecated-package notices are non-fatal. Base the diagnosis on the final stack, errno, exit code, and timeline.
5. **Confirm no installer remains active before repair.** Avoid matching the probe itself: a pattern such as `pgrep -af '[n]pm (ci|install)'` is safer than a literal command line that contains its own search string.

## Minimal recovery

Prefer a generated-state repair over reinstalling the whole application:

1. Record `git status` so source and lockfile changes are visible and preserved.
2. Identify the root and workspace `node_modules` directories from the workspace manifest.
3. Remove only those generated dependency trees. Do not remove config, credentials, sessions, virtual environments, source files, or the lockfile.
4. Run exactly one install from the workspace root using the project's intended runtime:

```bash
npm ci --include=dev --no-audit --no-fund
```

Use an absolute managed npm path or put the managed Node directory first on `PATH` when the application bundles its own runtime. Do not use `--force` to overwrite colliding workspace links.
5. If the single clean install succeeds with the same npm version, that is direct evidence against a version-incompatibility hypothesis.

## Verification

Dependency installation alone is not completion:

1. Run the application's real full build or packaging command.
2. Assert the expected renderer output, Electron main/preload bundles, native staged dependencies, packaged executable, and launcher entry as applicable.
3. Verify package versions by reading package metadata, for example with `node -p "require('./node_modules/electron/package.json').version"`.
4. Do not assume an Electron executable supports `--version`. Many apps consume or ignore it and launch the GUI, which can hang or emit misleading GPU/display errors in a headless tool session.
5. Re-run `git status` and confirm the repair did not alter tracked source beyond changes already present.

## Prevention in update/build tooling

Every entry point that mutates the same workspace tree must share one cross-process lock. The lock scope should cover `npm ci`, any fallback `npm install`, and other dependency-mutating build steps. On contention, wait with a bounded timeout or fail with the lock owner's PID and command. This must cover CLI updates, desktop update buttons, automated rebuilds, and manual build commands - an in-process mutex is insufficient.

A full application reinstall is a last resort. When a clean single-process `npm ci` and full package build pass, replacing unrelated language environments, profile data, or source checkouts adds risk without addressing the race.
