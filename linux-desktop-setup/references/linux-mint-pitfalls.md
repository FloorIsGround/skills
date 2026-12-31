# Linux Mint Setup Pitfalls

Collected from session 2026-08-19 (Linux Mint desktop setup for Ryzen 9 9900x + RTX 4070 Ti).

## Package Issues

### ArctisSonarGUI
- **Correct repo**: `Michael-Adu/ArctisSonarGUI` (NOT `tleboulch/ArctisSonarGUI` - 404)
- **Dependency**: Requires HeadsetControl
- **Install script**: `installArctisSonar.sh` (not `install.sh`)

### EasyEffects Presets
- AutoEq provides `.txt` files (parametric EQ text format)
- EasyEffects uses its own JSON format
- **Solution**: Use community presets from `JackHack96/EasyEffects-Presets` or built-in presets
- Do NOT download AutoEq .txt directly to EasyEffects config dirs

### PipeWire/EasyEffects Order
- Install PipeWire BEFORE EasyEffects
- EasyEffects depends on PipeWire being present

## NVIDIA/CUDA

### Driver Installation
- `ubuntu-drivers autoinstall` handles kernel driver + nvidia-settings
- Do NOT install CUDA toolkit by default
- Let vLLM/llama.cpp manage their own CUDA deps via pip wheels
- Avoids nvcc version conflicts
- Install specific CUDA toolkit versions only when needed for custom builds

## Linux Mint Specifics

### SSH
- NOT installed by default (unlike Ubuntu Server)
- Must install: `sudo apt install openssh-server && sudo systemctl enable ssh`

### Git
- Likely pre-installed (part of default Mint packages)
- Script includes it anyway as safety net

## Gaming

### Prism Launcher
- Recommended over CurseForge (buggy on Linux)
- Available via apt: `sudo apt install prismlauncher`
- Supports both Modrinth and CurseForge mod sources

### Vulkan
- Required for Proton/Wine gaming
- Install: `sudo apt install libvulkan1 vulkan-tools`

### Proton/Steam Game Paths
- Steam installs to `~/.steam/debian-installation/` (not `~/.local/share/Steam/`)
- Proton prefix for each game: `~/.steam/debian-installation/steamapps/compatdata/<game_id>/`
- Game data inside prefix: `pfx/drive_c/` (Windows-like structure)
- Paradox games (EU5, Vic3) store mods in the Documents folder inside the prefix:
  ```
  ~/.steam/debian-installation/steamapps/compatdata/<game_id>/pfx/drive_c/users/steamuser/Documents/Paradox Interactive/<Game Name>/mod/
  ```
- Game IDs: EU5 = `3450310`, Vic3 = `1347030`
- See `paradox-mod-compatibility` skill for detailed mod installation workflow