# RimWorld / RimSort on Linux

## Scope and preservation

- Discover the actual host, Steam libraryfolders.vdf, appmanifest_294100.acf, game Version.txt, official Data modules, native/Proton config location, and Workshop manifest before configuring paths. Game and manager versions are independent; installing a manager does not authorize updating RimWorld, subscriptions, or mod content.
- Back up existing user data with a file/hash manifest and verify every archive member before first launch. Record whether Config/ModsConfig.xml was originally absent: RimSort automatically creates a Core-only file when it is missing. Do not claim that first launch writes no game configuration. Existing cloud-restored saves can be present without a local Config directory.
- Keep Workshop mods inactive and avoid Sort/Save/Run unless a modlist operation was requested. Steam may independently download subscribed mods during setup, so folder counts can change between observations; distinguish the manager's parsed rows from raw folders and date any reported count.

## Install and configure

- Query the official RimSort/RimSort latest stable release, select Linux x86_64, and verify the downloaded AppImage against its GitHub asset SHA256 digest. Install under a user-writable app directory with a stable launcher and desktop entry; preserve the launcher path when the updater replaces the AppImage.
- Read the exact release's app/models/settings.py, app/models/instance.py, and metadata path resolution before scripting settings. Settings uses an instances mapping (Default by default), not legacy top-level game paths. Steam client integration must be enabled for a valid Workshop folder; the settings validator can clear it otherwise. launch_via_steam_protocol also requires integration. steamcmd_ignore suppresses optional SteamCMD prompts when the installed Steam client is sufficient.
- Prefer the manager's own Settings.save/load validation over inventing JSON keys. Releases with the source-verified `--steamcmd-helper SCRIPT` entry point can execute a controlled local script using the bundle's Python dependencies; initialize QApplication before creating Settings. This is an internal entry point, so verify it in the installed release before relying on it.
- Preserve default topological sorting and enable dependency checks. Save backups on launch and modlist history are useful safety options; do not automatically run texture conversion or DDS cleanup during initial setup.

## Database layout

Default Configured URL sources resolve under `~/.local/share/RimSort/dbs/<repository-name>/`, not the settings model's fallback file paths. Maintain that layout so the built-in updater can replace preloaded data.

- RimSort/Community-Rules-Database: communityRules.json
- RimSort/Steam-Workshop-Database: steamDB.json
- emipa606/UseThisInstead: replacements.json.gz
- emipa606/NoVersionWarning: `<game-major.minor>/ModIdsToFix.xml`

No Version Warning's version-specific directory is important: the metadata loader falls back from the absent repository-root XML to the current game's versioned file. Do not use a newer game's tiny placeholder XML for an older installed game. Enable update_databases_on_startup for standard sources, and verify all four databases actually load. Use This Instead may index duplicate oldWorkshopId records into fewer unique entries than its raw rule count.

## Qt/X11 launch failures

The AppImage may still depend on the host's libxcb-cursor.so.0. A generic Qt xcb plugin error is not enough: rerun once with QT_DEBUG_PLUGINS=1 (disable new core dumps for the probe) and inspect the actual missing-library diagnostic. Confirm X access separately.

If sudo is unavailable, use `/usr/bin/apt-get download libxcb-cursor0`, verify apt's normal repository download succeeds, extract the .deb into the application's private runtime directory with dpkg-deb --extract, and check ldd for missing dependencies. On Mint, `apt download` can be a wrapper that tries sudo and packages an offline tarball; use the explicit apt-get binary for a plain .deb download. Prefix only the app launcher's LD_LIBRARY_PATH with the extracted usr/lib/x86_64-linux-gnu. Never copy private libraries into system paths or disable browser sandboxing to repair an XCB dependency.

## Verification

- Launch the real GUI, not just --version. Verify game version, populated lists, database entry counts, no blocking dialogs, and normal window rendering. A controlled helper can use AppController/QTimer to report model state and `main_window.grab()` its own window without starting a desktop-overlay driver.
- Verify a separate ordinary desktop-entry launch and process/window survival. Avoid CUA overlay startup on the owner's Cinnamon/NVIDIA desktop when native app instrumentation suffices.
- Read back saved settings, the exact active ModsConfig package IDs, and the original user-data hashes. Missing optional SteamCMD ACF warnings are expected when using only Steam client integration; they do not prove Workshop discovery failed.
- Sorting checks declared metadata and community rules, not every possible gameplay incompatibility. Manager installation and a clean UI are not modpack or save compatibility verification.
