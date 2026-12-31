#!/usr/bin/env python3
"""Resolve a Modrinth mod's versions + dependency pins (stdlib only, no API key).

Usage:
  python3 modrinth_deps.py <slug> [mc-version-filter]

Example:
  python3 modrinth_deps.py create-relics-plus 1.21.1

Prints each release with MC versions, loaders, and dependencies resolved to
names + pinned versions. Used to verify which dependency version an addon
actually requires (authoritative — better than web scraping).

Requires network access to api.modrinth.com.
"""
import json
import sys
import urllib.request

API = "https://api.modrinth.com/v2"


def get(path: str):
    with urllib.request.urlopen(API + path, timeout=30) as resp:
        return json.load(resp)


def slug_of(project_id: str) -> str:
    if not project_id:
        return "?"
    try:
        return get(f"/project/{project_id}").get("slug", project_id)
    except Exception:
        return project_id


def version_of(version_id: str) -> str:
    if not version_id or version_id == "None":
        return "ANY"
    try:
        v = get(f"/version/{version_id}")
        return str(v.get("version_number", version_id))
    except Exception:
        return version_id


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    slug = sys.argv[1]
    mc_filter = sys.argv[2] if len(sys.argv) > 2 else None
    versions = get(f"/project/{slug}/version")
    printed = 0
    for v in versions:
        if mc_filter and mc_filter not in v.get("game_versions", []):
            continue
        deps = []
        for d in v.get("dependencies", []):
            dtype = d.get("dependency_type", "?")
            if dtype not in ("required", "optional", "incompatible"):
                continue
            name = slug_of(d.get("project_id", ""))
            pin = version_of(d.get("version_id"))
            deps.append(f"{name}={pin}({dtype})")
        print(f"{v['version_number']:14} mc={v.get('game_versions')} "
              f"loaders={v.get('loaders')} deps={', '.join(deps)}")
        printed += 1
    if printed == 0:
        print(f"no versions found for {slug} (mc filter: {mc_filter})")
        sys.exit(1)


if __name__ == "__main__":
    main()
