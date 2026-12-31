---
name: javascript-dependency-operations
description: Use when JavaScript dependency installs or builds fail.
version: 1.0.0
author: FloorIsGround
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [javascript, dependencies, npm, pnpm, yarn, bun, workspaces, lockfiles, builds]

---

# JavaScript Dependency Operations

## Overview

Class-level workflow for installing, updating, repairing, and verifying JavaScript dependency trees across npm, pnpm, Yarn, and Bun projects. Use it for failed installs, workspace corruption, lockfile drift, runtime/package-manager mismatches, native lifecycle scripts, and application builds that depend on generated package state.

The governing rule is: diagnose from manifests, lockfiles, process timelines, and terminal errors before deleting state or changing tool versions.

## Routing

- **Normal install/update**: identify the declared package manager and use its lockfile-preserving command.
- **Version or engine error**: compare actual runtime versions against manifest declarations before changing versions.
- **Workspace filesystem errors**: inspect concurrent installers and package-manager logs before treating the tree as ordinary corruption. See `references/npm-workspace-install-races.md`.
- **Native/Electron build**: verify lifecycle scripts, native staging, renderer/main bundles, and packaged artifacts, not just dependency installation.
- **Lockfile drift**: determine whether manifests or the lockfile are authoritative for the current branch; do not silently rewrite a committed lockfile during diagnosis.

## Standard Workflow

### 1. Discover project authority

1. Read the root manifest and workspace declarations.
2. Identify `packageManager`, engine ranges, lockfile type, workspace roots, install scripts, and build scripts.
3. Record the actual Node/runtime and package-manager versions.
4. Check repository status before any operation that may rewrite a lockfile or generated files.
5. Use the project-managed runtime when one exists. Put its binary directory first on `PATH` for lifecycle scripts that invoke bare `node`, `npm`, or related tools.

Never infer the intended manager from whichever executable happens to be first on `PATH` when the repository declares one.

### 2. Classify the failure

Separate:

- Registry/network/download failures
- Engine incompatibility (`EBADENGINE` or explicit range failure)
- Manifest-lockfile disagreement
- Permission/ownership failures
- Native toolchain or lifecycle-script failures
- Workspace reification races or interrupted generated state
- Application compile/package failures after a successful install

Treat deprecation, funding, and audit notices as context unless they are the terminal error. Base the diagnosis on the final stack, errno, exit code, and process timeline.

### 3. Choose the smallest safe action

- Prefer immutable/lockfile-preserving installs in reproducible environments: `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, or the project's Bun equivalent.
- Do not use `--force` to overwrite unexplained workspace links or bypass engine checks.
- Do not delete the whole application, source checkout, user profile, credentials, or language environment to repair generated JavaScript dependencies.
- If cleanup is justified, remove only generated dependency/store/build state identified for that package manager, then perform one isolated install.
- Preserve and report any tracked modifications that existed before cleanup.

### 4. Control concurrency

Only one process may mutate a given dependency tree at a time. Before repair, verify there is no active install. Update buttons, CLI updates, CI jobs, editor tasks, desktop rebuilds, and manual commands can target the same workspace.

When implementing tooling, use a shared cross-process lock around the entire mutating sequence, including strict install, fallback install, native rebuild, and any packaging step that can alter dependencies. An in-process mutex does not protect against a second CLI or GUI process.

### 5. Verify at the requested layer

A successful install proves only dependency installation.

1. Run the real application build/package command.
2. Check the exact expected artifacts and executable bits.
3. Verify resolved package versions through metadata or manager queries.
4. Run targeted tests or startup probes appropriate to the artifact.
5. Re-check repository status for unintended tracked changes.
6. Report warnings separately from failures.

For Electron applications, do not assume the packaged executable supports a conventional `--version` flag. It may launch the GUI and produce misleading display/GPU errors in a headless session. Prefer package metadata and artifact assertions unless the app documents a non-launching version command.

## Package-Manager Notes

- **npm**: `npm ci` removes and recreates the installed tree from the lockfile. Workspace symlink errors can be caused by overlapping Arborist reification, not merely stale files.
- **pnpm**: distinguish the content-addressable store from project links; avoid deleting the global store unless its integrity is actually implicated.
- **Yarn**: inspect whether the project uses Plug'n'Play, zero-installs, or `node_modules` linking before removing generated state.
- **Bun**: verify the repository's expected lockfile format and Bun version before allowing lockfile conversion or rewrite.

## Pitfalls

1. Downgrading npm because its version appears in a failure log, without checking `engines` or reproducing with one isolated install.
2. Treating multiple unrelated `ENOTDIR`, `EEXIST`, and `ENOTEMPTY` paths as independent corruption instead of building a process timeline.
3. Running a fallback install immediately after a failed strict install while another installer is still active.
4. Using a broad recursive delete that removes source, profile data, credentials, caches needed by other projects, or virtual environments.
5. Declaring success after `npm ci` without exercising the real frontend/Electron/package build.
6. Launching a GUI artifact from a headless verification session and misclassifying display/GPU startup errors as build failures.

## Verification Checklist

- [ ] Declared and actual manager/runtime versions compared
- [ ] Manifest, lockfile, workspaces, scripts, and git state inspected
- [ ] Terminal error classified from stack/errno/exit code
- [ ] Concurrent installer hypothesis checked where filesystem errors conflict
- [ ] Cleanup limited to justified generated state
- [ ] Exactly one repair install completed successfully
- [ ] Full requested build/package path completed
- [ ] Expected artifacts and resolved versions verified
- [ ] Tracked source changes preserved and reported
