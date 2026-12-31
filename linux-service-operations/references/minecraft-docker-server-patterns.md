# Minecraft Docker Server Patterns

## itzg/minecraft-server Overview

Single Docker image supporting ALL modloaders: Fabric, Forge, NeoForge, Quilt, Paper, Vanilla.

**Key environment variables:**
```yaml
TYPE: "AUTO_CURSEFORGE"           # For CurseForge modpacks
CF_SLUG: "bcg"                    # Modpack slug
CF_PAGE_URL: "https://..."        # Full CurseForge URL
CF_FILE_ID: "6091622"             # Pin specific version
MEMORY: "8G"                      # Java heap allocation
VERSION: "1.20.1"                 # Minecraft version (auto-detected for modpacks)
```

**Image tags for Java versions:**
```
itzg/minecraft-server:stable-java17    # 1.20.1 and earlier
itzg/minecraft-server:stable-java21    # 1.21+
```

## Per-Instance Directory Structure

Each server gets its own directory with persistent bind mounts:
```
servers/<name>/
├── docker-compose.yml
├── data/           # World, server.properties, player data
├── mods/           # Manual mod JARs
├── configs/        # Mod configurations
├── plugins/        # Paper/Spigot plugins
└── backups/        # Timestamped backups
```

## CurseForge Modpack Setup

**Common mistake:** Using `PACK: "https://curseforge.com/..."` does NOT work.

**Correct approach:**
```yaml
services:
  mc:
    image: itzg/minecraft-server:stable-java17
    environment:
      TYPE: "AUTO_CURSEFORGE"
      CF_SLUG: "bcg"                    # From URL: curseforge.com/minecraft/modpacks/<slug>
      MEMORY: "8G"
```

The image includes a CurseForge API key by default. Custom keys via `CF_API_KEY`.

## Java Version Requirements

| Modpack Type | Java Version | Image Tag |
|--------------|--------------|-----------|
| Cobblemon (GraalVM) | Java 17 | `stable-java17` |
| Most 1.20.1 packs | Java 17 | `stable-java17` |
| 1.21+ packs | Java 21 | `stable-java21` |

**Cobblemon specifically requires Java 17** due to GraalVM battle system compatibility. Java 25 causes `NoSuchMethodError: 'void sun.misc.Unsafe.ensureClassInitialized(java.lang.Class)'`.

## Docker Networking with Tailscale Exit Node

**Problem:** Tailscale exit node routes Docker bridge traffic through tailscale0, causing connection timeouts to external services (Mojang, CurseForge).

**Diagnostic:**
```bash
# Test connectivity from Docker
docker run --rm alpine ping -c 2 launchermeta.mojang.com
# If 100% packet loss, Tailscale is routing issue
```

**Workaround:** Use host networking:
```yaml
services:
  mc:
    image: itzg/minecraft-server:stable-java17
    network_mode: host    # Bypass Docker bridge
    # Remove 'ports:' section when using host networking
```

**Alternative fix:** `sudo tailscale set --exit-node-allow-lan-access=true`

## Mod Scanner Integration

Multi-API mod compatibility scanner for detecting:
- Client-side only mods (will crash server)
- Server-side required mods (must install)
- Dependency conflicts
- Version/loader incompatibilities

**API sources:**
1. Modrinth API (free) - Environment tags, versions
2. CurseForge API (optional key) - Detailed dependencies
3. Bad Mod Tags (free) - Crowdsourced mislabeled mods

**Key learning:** Modrinth project endpoint does NOT return dependencies. Combine local JAR metadata with API data to preserve dependency info.

**Removal impact analysis shows:**
- What a mod depends on + who else uses those deps
- What other mods depend on the mod being removed
- Clear "WILL BREAK" warnings

## Common Pitfalls

1. **Wrong CurseForge env var:** `PACK` with URL doesn't work. Use `TYPE: AUTO_CURSEFORGE` + `CF_SLUG`.
2. **Wrong Java version:** Cobblemon needs Java 17, not Java 25. Check modpack docs.
3. **Tailscale networking:** Docker containers can't reach internet. Use `network_mode: host`.
4. **Modrinth dependencies:** Project endpoint returns empty dependencies list. Version endpoint has them.
5. **Missing mods folder:** CurseForge modpacks install to `.fabric/processedMods/`, not just `mods/`.

## Verification Checklist

- [ ] Correct image tag for Java version
- [ ] `TYPE: AUTO_CURSEFORGE` for CurseForge modpacks
- [ ] `network_mode: host` if Tailscale exit node active
- [ ] Server starts without Java version errors
- [ ] Mods loaded count matches modpack size
- [ ] Port 25565 accessible from client
