---
name: source-built-app-updates
description: "Use when updating source-built apps. Back up, test, swap."
version: 0.1.0
author: FloorIsGround
license: MIT
platforms: [linux]
metadata:
  hermes:
    category: devops
    tags: [updates, desktop-apps, rollback, verification]
    related_skills: [linux-desktop-setup, project-checkpoint, practical-shipping]
---

# Source-built app updates

Replace a user-installed application that was built from a local source checkout with a newer upstream release: back up the working install, build the new tag, prove it runs, swap the binary, and leave a rollback. Distro packages, Flatpaks, and publishing an upstream release are out of scope; use `hermes-update-operations` for Hermes itself.

## When to Use

- The user asks to update an app whose binary resolves under `~/.cargo/bin`, `~/.local/bin`, or a project `target/release`.
- A reviewed source checkout is parked on an older version tag and a newer tag exists upstream.
- Rebuilding a local app after vendoring, dependency, or toolchain changes.

## Procedure

1. **Map the install before touching anything.** `which <app>` may return a wrapper script, not the real binary: open it with `read_file` (or `cat` in the terminal) to find the exec target, then record both paths and both versions.
   ```sh
   which <app>; cat "$(which <app>)"        # wrapper: umask/env and the real binary
   <installed-binary> --version
   git -C <repo> remote -v
   git -C <repo> describe --tags --always
   git -C <repo> status --short --branch
   ```
   Note the wrapper's behavior (umask, env vars). Keep invoking the wrapper in normal use so new state files get its protections.
2. **Resolve the latest tag from the real remote.** Fetch tags explicitly; a plain fetch leaves the newest tag invisible.
   ```sh
   git -C <repo> fetch --tags --prune origin
   git -C <repo> tag --sort=-v:refname | head -5
   git -C <repo> checkout vX.Y.Z
   ```
   Install from the tag, not branch HEAD, so the build matches upstream release notes. A checkout parked on a tag is detached: `git pull` is not the update path; check out the new tag directly.
3. **Create the rollback before building.** Find and match any existing backup convention instead of inventing a layout.
   ```sh
   find ~/.local/share -maxdepth 2 -iname '*<app>*backup*'
   BK=~/.local/share/<app>-backups/$(<installed-binary> --version | awk '{print $2}')-$(date +%Y%m%d-%H%M%S)
   install -d -m 700 "$BK"
   install -m 755 <installed-binary> "$BK/<app>"
   install -m 600 ~/.config/<app>/settings.json "$BK/"
   ```
   Back up settings and app-managed state, never credential or token directories: a backup that copies secrets creates a second credential store to protect.
4. **Read the repo's build gates and the release notes.** `AGENTS.md`, `CONTRIBUTING.md`, `README`, and `packaging/release-notes/v<tag>.md` define required asset vendoring, feature flags, exact check commands, and what the release does and does not fix.
5. **Satisfy vendored-asset prerequisites with the repo's own script.** A missing asset usually degrades silently (build warning, feature absent), while a hash mismatch is fatal. Run the vendor step with its require flag before compiling:
   ```sh
   sh third_party/<asset>/vendor.sh --target <host-triple> --require
   ```
   Confirm the manifest hash it reports matches the manifest file.
6. **Build release and run the checks CI runs.** Never accept `--version` from a fresh build as verification.
   ```sh
   cargo build --release --locked
   cargo test --locked --all-targets
   cargo test --locked --all-features
   cargo fmt --all --check
   ```
   Use the project's equivalent commands when it is not Rust. Two feature sets matter when CI runs both.
7. **Install atomically.** Write beside the live binary, then rename, so a half-written file never sits at the live path and a running process keeps its old inode.
   ```sh
   install -m 755 target/release/<app> ~/.cargo/bin/.<app>.new
   mv -f ~/.cargo/bin/.<app>.new ~/.cargo/bin/<app>
   <wrapper> --version
   ```
8. **Verify runtime, not just the install.**
   - `readlink /proc/$(pgrep -x <app>)/exe` shows the new binary; the window should exist (`DISPLAY=:0 wmctrl -l | grep -i <app>`).
   - Take one screenshot (`DISPLAY=:0 gnome-screenshot -f "$TMP/<app>.png"`) and inspect it. This is lower risk than desktop automation and confirms signed-in state, loaded data, and absence of error banners.
   - For a media app, verify the MPRIS control path over D-Bus and read back status/track/position (see `linux-desktop-setup`). Do not assume a `playerctl` binary exists.
   - Hash the settings file before and after: an unchanged hash proves no migration happened. App-managed state files rewriting on launch is normal, not corruption.
   - `strings <binary> | grep -c '<vendored-version>'` proves an embedded asset actually shipped.
9. **Separate pre-existing problems from regressions.** Log warnings that existed under the old version (throttling, quota, auth retries) stay in the report with that framing. Verify with the old logs or the register note before calling anything new.
10. **Checkpoint the project register when the app has a project note.** Load `project-checkpoint`, build the packet with the full note's SHA-256, dry-run, apply, then run `verify`.

## Pitfalls

- `git fetch origin` without `--tags` makes an existing newer tag look absent; always fetch tags before deciding the checkout is current.
- Never write the live binary in place. `install` then `mv` keeps the running process mapped to the old inode and leaves no partial install.
- A missing vendored asset is a warning, not a build failure. Check the build output; a "successful" build without the asset silently ships a degraded feature.
- Check for an old system copy of a vendored tool before trusting it: a PATH binary can be years behind the release, which is exactly why the project embeds its own.
- Do not copy `credentials/`, `session.json`, token files, or keyrings into a rollback folder. Back up settings and app state only.
- The binary size can jump substantially after vendoring (roughly double for an embedded tool); compare functionality, not size.
- A screenshot of a busy desktop may show the app partly covered; read what is visible before raising windows, and do not move or maximize the user's windows merely to inspect.
- Restore the playback state you found when testing a media app. If music was paused before the test, pause it again; if the user was listening, do not stop it.
- The update leaves the app running after verification. Say so explicitly instead of implying a dormant install.
- Newer versions may write new settings fields; a kept old binary is a rollback candidate, but verify a downgrade against the backed-up settings before relying on it.

## Verification

Done means: latest tag identified, rollback saved, repo docs' build gates honored, release build plus CI checks pass, installed binary reports the new version, the app launches signed in with real data, the control path answers, and pre-existing warnings are labeled as such. State the backup path and what was not exercised.

App-specific recipe: [Oxidify](references/oxidify.md).
