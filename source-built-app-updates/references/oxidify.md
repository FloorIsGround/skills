# Oxidify update recipe

Oxidify is a Rust/egui Spotify client built from the `Master0fFate/oxidify` checkout and installed into the user's cargo bin.

## Paths

- Repo: `~/oxidify`
- Launcher (use this): `~/.local/bin/oxidify` - sets `umask 077`, then execs `~/.cargo/bin/oxidify`
- Installed binary: `~/.cargo/bin/oxidify`
- Settings: `~/.config/oxidify/settings.json`
- App state: `~/.local/share/oxidify/app.ron`
- Runtime state and logs: `~/.local/state/oxidify/` (`oxidify.log`, `session.json`, `credentials/`, tokens; do not copy the secret files)
- Rollbacks: `~/.local/share/oxidify-backups/<version>-<YYYYmmdd-HHMMSS>/`
- Desktop entries: `~/Desktop/oxidify.desktop` and `~/.local/share/applications/oxidify.desktop`, both pointing at the launcher; no change needed on update

## Update

```sh
cd ~/oxidify
git fetch --tags --prune origin
git tag --sort=-v:refname | head -1
git checkout vX.Y.Z
sh third_party/yt-dlp/vendor.sh --target x86_64-unknown-linux-gnu --require
cargo build --release --locked
cargo test --locked --all-targets
cargo test --locked --all-features
cargo fmt --all --check
```

Back up first, matching the existing convention:

```sh
BK=~/.local/share/oxidify-backups/$("$HOME/.cargo/bin/oxidify" --version | awk '{print $2}')-$(date +%Y%m%d-%H%M%S)
install -d -m 700 "$BK"
install -m 755 "$HOME/.cargo/bin/oxidify" "$BK/oxidify"
install -m 600 ~/.config/oxidify/settings.json "$BK/"
install -m 600 ~/.local/share/oxidify/app.ron "$BK/"
```

Install atomically, then launch through the wrapper:

```sh
install -m 755 target/release/oxidify "$HOME/.cargo/bin/.oxidify.new"
mv -f "$HOME/.cargo/bin/.oxidify.new" "$HOME/.cargo/bin/oxidify"
setsid nohup "$HOME/.local/bin/oxidify" >/dev/null 2>&1 &
sleep 8; pgrep -x oxidify; DISPLAY=:0 wmctrl -l | grep -i oxidify
tail -25 ~/.local/state/oxidify/oxidify.log
```

## Vendored yt-dlp

`AGENTS.md` requires checking for a newer yt-dlp before every build: bump `third_party/yt-dlp/manifest` (tag, version, per-target sha256), then run `vendor.sh --target <triple> --require`.

`build.rs` embeds `third_party/yt-dlp/bin/<triple>/<asset>`. A missing file is only a build warning and the app falls back to Piped or an external yt-dlp; a hash mismatch is a hard build failure. The embedded asset roughly doubles the binary (about 33 MB to 74 MB) and that is expected. `strings target/release/oxidify | grep -c '<yt-dlp version>'` proves it shipped.

## Control and verification on Linux

The CLI control verbs (`play-pause`, `now-playing`, `devices`, ...) are Windows-only; on Linux the app answers "the running instance speaks MPRIS instead". Use D-Bus directly, since `playerctl` may not be installed:

```sh
gdbus call -e -d org.mpris.MediaPlayer2.oxidify -o /org/mpris/MediaPlayer2 \
  -m org.freedesktop.DBus.Properties.Get org.mpris.MediaPlayer2.Player PlaybackStatus
gdbus call -e -d org.mpris.MediaPlayer2.oxidify -o /org/mpris/MediaPlayer2 \
  -m org.mpris.MediaPlayer2.Player.PlayPause
```

Also on the bus: `rocks.oxidify.Instance` (single-instance control). The log names product classification and rate-limit cooldowns.

## Known behaviour

- `Spotify rate limit source=shared wait=<n>s` cooldowns appear at startup with the shared Spotify application. They existed before 0.8.3 and are not fixed by updating; report them as pre-existing rather than a regression.
- `app.ron` is rewritten on launch (window/session state), so its hash changing after a test launch is normal. `settings.json` should keep its hash.
- Release notes for each version live in `packaging/release-notes/v<tag>.md` and name known platform coverage gaps.

## Rollback

Quit the running app (`pkill -x oxidify` or the app's quit action), then:

```sh
install -m 755 "$BK/oxidify" "$HOME/.cargo/bin/oxidify"
```

Restore `settings.json` or `app.ron` from the backup only if the newer version migrated them and the old version refuses to start.
