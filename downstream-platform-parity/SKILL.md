---
name: downstream-platform-parity
description: "Maintain a downstream platform port with strict upstream/release-archive parity and custom SSH key routing."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  tags: [downstream, fork, parity, release-archive, packaging, ssh, github]
---

# Downstream Platform Parity

Maintain small platform adaptations (such as Linux/Proton ports or packaging shims) of an upstream project without losing behavioral parity, corrupting parity guards, or getting tripped up by release-archive source streams or custom SSH keys.

## When to Use

- Maintaining a downstream fork or platform port against an `upstream` remote while keeping shared core behavior intact.
- Reconciling upstream releases when source code ships inside downloadable release archives rather than on the default Git branch.
- Reconstructing or auditing published binary artifacts and frozen packages to prevent accidental secret/config bundling.
- Verifying native Tk/GUI ports under isolated headless namespaces.
- Fixing `git@github.com: Permission denied (publickey)` when a registered GitHub key uses a non-default filename.

## Core Workflow

1. **Separate upstream tracking from downstream integration.** Keep the original repository as `upstream` (disable its local push URL when unauthorized) and isolate platform adaptations (path discovery, process handling, launch wrappers, packaging) on a downstream branch behind a narrow boundary.
2. **Pin and verify the real source baseline.** Check downloadable release assets separately from Git tags/branches. Hash archives with SHA-256, reject path traversal/absolute paths/symlinks before extraction, and exclude embedded `.git`, binaries, runtimes, credentials, logs, and user saves.
3. **Reconcile explicitly rather than masking divergence.** Import raw release source onto an auditable branch descended from the previous import, then merge/reconcile on an isolated update branch. Never present a downstream-authored reconciliation commit as byte-identical upstream source.
4. **Enforce strict worktree and index parity guards.** Check both working files and the Git index independently (deletions, untracked additions, mode changes, staged symlinks, unresolved merge stages). Keep exception lists narrow and advance the baseline with each reviewed upstream update.
5. **Test exact parity and functional parity separately.** Run parity-tool fixture tests, platform integration tests, mocked cross-platform tests, isolated packaging checks (including verifying exclusion of `*.bak`/credential variants), and live GUI/scenario checks independently.
6. **Route custom SSH keys explicitly when pushing.** Confirm whether failure is authentication vs routing with `ssh -T -o BatchMode=yes -o IdentitiesOnly=yes -i ~/.ssh/<custom-key> git@github.com`, then configure `~/.ssh/config` or repo-local `core.sshCommand`.

## Verification

- Worktree and index parity guards pass cleanly against the pinned baseline ref.
- Unit, mocked cross-platform, packaging, and isolated GUI results are reported separately with exact caveats.
- Packaging manifest excludes credentials, backups (`config.json.pre-migration.bak`), logs, and user saves; required static/schema assets are verified inside the frozen artifact.
- Remote refs match local `HEAD` (`git ls-remote --heads origin <branch>`), with unauthorized upstream push URLs disabled.

## References

- [Downstream platform parity, release-archive reconciliation, and Tk verification](references/downstream-platform-parity.md) — full workflow for maintaining platform ports, reconstructing binary releases, reconciling release-archive source streams, and testing native Tk GUIs safely.
- [GitHub SSH with a custom-named key](references/github-custom-ssh-key-routing.md) — diagnosing and fixing `Permission denied (publickey)` using `~/.ssh/config`, repo-local `core.sshCommand`, or `ssh-agent`.
