# Playtests and the multiplayer matrix

## Prism instance

- Flatpak root: `~/.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher/instances/<id>/minecraft/`.
- Copy in the fresh mod jar and Fabric API, plus a full `config/<modid>.json` containing every key,
  so the user can see what each setting does.
- Move old jars to `backup/` in the instance, not into `mods/`. Two copies of the mod in `mods/`
  will crash the game.
- Renaming the display name in `instance.cfg` is safe. Renaming the folder breaks shortcuts.

## Ready-made worlds

1. **Scout seeds.** Run a dev-server mode that generates chunks in a radius around spawn and
   lists the target feature (Beeings: `-Pscout=<radiusChunks>` counted natural bee nests). Do this
   for several candidate seeds and let the user pick.
2. **Preset the save.** Edit `level.dat` with a small NBT tool on the game's own classpath.
   Set Creative, commands on, Normal difficulty (`Difficulty=2`), `DayTime=1500`,
   `clearWeatherTime=200000`, and set the `advance_time` gamerule (1.21.11's day cycle) to false.
3. Name the saves clearly (for example "<Mod> Flower Forest") and write a short README in the
   instance describing each world.

## Multiplayer matrix

| Server | Client | Expect |
|---|---|---|
| Modded | Modded | Full feature set |
| Modded | Vanilla | Joins cleanly; server-side behaviours visible, no client visuals |
| Vanilla | Modded | Client-only fallback works and is paced like the server |
| Modded | Modded, mod disabled | No receivers registered, no errors |

Dedicated server setup:

- Use a Fabric server launcher jar with `server-ip=127.0.0.1` and `online-mode=true` so the
  user's real account can join.
- Run it in a named tmux session; `start.sh` should run `tmux new -d -s <name> 'java ... nogui'`.
  Stop it with `tmux send-keys -t <name> stop Enter`.
- Only one server can use port 25565 at a time. Stop one before starting the other.
- Copy the playtest world into `world/` so both server types use the same terrain.
- A vanilla server is just Mojang's `server.jar` for the same version, with no mods.

## Recording clips

- Use GPU Screen Recorder app-audio capture (`-a app:java`), so Discord and music are left out.
- Set the audio codec to AAC. Opus or AC-3 in MP4 gets rejected by X/Twitter.
- To convert for X/Twitter (≤512 MB, H.264 and AAC, ≤1920 wide), use:
  `ffmpeg -i IN.mp4 -vf "fps=60,scale=1920:-2:flags=lanczos" -c:v libx264 -preset slow -crf 20 -maxrate 15M -bufsize 30M -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart OUT.mp4`
