# r2modman Client Install on Linux (Mint/Ubuntu)

Verified Aug 2026 on Linux Mint 22 (x86_64), native .deb Steam, RoR2 already
installed. r2modman auto-detects native Steam - no manual game path needed.

## Detect Steam + game first

Native .deb Steam (NOT flatpak) library locations:
- `~/.steam/debian-installation/steamapps/libraryfolders.vdf` - real install path
- `~/.steam/steam/steamapps/libraryfolders.vdf` - symlinked view (also valid)
- `~/.local/share/Steam/steamapps/...` - alt native path on some distros
- Flatpak Steam: `~/.var/app/com.valvesoftware.Steam/data/Steam/steamapps/`

Confirm appid 632360 (Risk of Rain 2) in `libraryfolders.vdf` and that
`steamapps/common/Risk of Rain 2` exists before installing the manager.
Quick check: `ls ~/.steam/steam/steamapps/common/`.

## Get latest release

```bash
curl -sL https://api.github.com/repos/ebkr/r2modmanPlus/releases/latest | \
  python3 -c "import json,sys; d=json.load(sys.stdin); print(d['tag_name'])"
# Asset: r2modman-<ver>.AppImage
```

## Install (works without libfuse2)

Mint 22 / Ubuntu 24.04+ ship libfuse3 only; mounting a plain AppImage needs
libfuse2. Two options:

A) `sudo apt install libfuse2` - simplest, plain AppImage then runs directly.
B) No-sudo fallback - AppImage built-in extraction (verified this session):

```bash
mkdir -p ~/Applications
curl -sL -o ~/Applications/r2modman.AppImage \
  https://github.com/ebkr/r2modmanPlus/releases/download/v3.2.19/r2modman-3.2.19.AppImage
chmod +x ~/Applications/r2modman.AppImage
```

Launcher script `~/Applications/r2modman` (chmod +x):
```bash
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec ./r2modman.AppImage --appimage-extract-and-run --no-sandbox "$@"
```

`--no-sandbox` avoids chrome-sandbox SUID errors on some setups.

## Desktop entry + icon

```bash
cd ~/Applications && ./r2modman.AppImage --appimage-extract \
  usr/share/icons/hicolor/256x256/apps/r2modman.png >/dev/null 2>&1
cp squashfs-root/usr/share/icons/hicolor/256x256/apps/r2modman.png ~/Applications/r2modman.png
rm -rf squashfs-root
```

`~/.local/share/applications/r2modman.desktop`:
```
[Desktop Entry]
Type=Application
Name=r2modman
Comment=Mod manager for Risk of Rain 2 and other Thunderstore games
Exec=/home/<user>/Applications/r2modman
Icon=/home/<user>/Applications/r2modman.png
Terminal=false
Categories=Game;Utility;
StartupWMClass=r2modman
```
Register: `update-desktop-database ~/.local/share/applications`

## Verification (headless-agent friendly)

Electron AppImages do NOT support `--version` - it exits 127 and dumps the
extracted file list instead. That is a probe artifact, NOT a broken binary.
Verify by launching the real GUI:

```bash
DISPLAY=:0 ~/Applications/r2modman > /tmp/r2modman.log 2>&1 &
sleep 8
pgrep -f 'appimage_extracted.*r2modman --no-sandbox'  # process alive
grep 'Checking for update' /tmp/r2modman.log          # GUI initialized
# "Update for version X is not available (latest version: X)" = on latest
```

"Missing X server or $DISPLAY" in a headless shell is expected - the app needs
a real desktop session. Kill test instances with `pkill -f appimage_extracted`.

## Notes

- First launch: it auto-detects native Steam; select Risk of Rain 2, create a
  profile, browse Thunderstore mods.
- Mods install into r2modman's own profile folder; the vanilla game install
  stays untouched (manager launches through Steam with mods injected).
- Same AppImage + extract-and-run + desktop entry pattern applies to any
  Electron AppImage on Mint/Ubuntu (OpenRGB, etc.).