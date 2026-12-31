# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML==6.0.4"]
# ///
"""Read an unpacked VRChat avatar's saved expression menu and synced budget.

Unity text scenes and prefabs with direct menu and parameter references only.
Walk referenced .asset files, never write to a project or print a blueprint ID.
"""

import argparse
import json
import math
import re
from pathlib import Path

import yaml

TYPES = ("Int", "Float", "Bool")
# Type, default, saved, synced. Existing values are read from disk, never replaced.
B = ("Bool", 0, True, True)
R = ("Bool", 0, False, False)
F = ("Float", 0, True, True)
HALF = ("Float", 0.5, True, True)
MODULES = {
    "colors": {
        **{
            f"Studio/{part}{dial}": HALF if dial == "Strength" else F
            for part in ("Eye", "Hair")
            for dial in ("Strength", "Hue", "Glow")
        },
        "Studio/ResetColors": R,
    },
    "tips": {"ExampleHairTips": B, "ExampleEarsMatch": ("Bool", 1, True, True)},
    "music": {"MusicGlow": B, "MusicPulse": HALF, "ResetMusic": R},
    "smoke": {"ExampleSmokeRing": B},
    "main": {
        "MainHair/Hue": F,
        "MainHair/Strength": F,
        "MainHair/Brightness": F,
        "MainHair/Reset": R,
    },
    "bangs": {"Studio/Bangs": F},
    "tail": {"TailMatchColor": B, "TailMatchGlow": B},
}
for _prefix in ("AvatarA", "AvatarB"):
    MODULES[_prefix.lower() + "-lighting"] = {
        _prefix + "BakedShadow": B,
        _prefix + "MinLight": F,
        _prefix + "LightResponse": ("Float", 1, True, True),
        "Portrait/ResetLighting": R,
    }


def display_label(label):
    """Remove Unity rich text only in terminal output. Preserve the entire value in JSON."""
    return " ".join(re.sub(r"<[^<>]*>", "", label).split()) or "(icon)"


def index_assets(assets):
    index = {}
    for meta in assets.rglob("*.asset.meta"):
        if meta.is_symlink():
            continue
        with meta.open("rb") as f:
            match = re.search(rb"(?m)^guid: ([a-f0-9]{32})\s*$", f.read(4096))
        if match:
            key = match[1].decode()
            if key in index:
                raise ValueError(f"Duplicate GUID in {meta} and {index[key]}")
            index[key] = meta.with_suffix("")
    return index


def mono(path, anchor=None):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError(f"Expected a small, direct menu or parameters asset at {path}")
    src = path.read_text(encoding="utf-8-sig")
    parts = re.split(r"(?m)^--- !u!\d+ &(-?\d+).*$", src)
    matches = [
        text
        for key, text in zip(parts[1::2], parts[2::2])
        if anchor is None or key == str(anchor)
    ]
    if len(matches) != 1:
        raise ValueError(f"Need an unambiguous YAML object in {path}")
    value = yaml.load(matches[0], Loader=yaml.BaseLoader)
    if not isinstance(value, dict) or "MonoBehaviour" not in value:
        raise ValueError(f"Expected MonoBehaviour at {path}")
    return value["MonoBehaviour"]


def descriptor(scene):
    if scene.suffix not in (".prefab", ".unity") or not scene.is_file():
        raise ValueError("Use an unpacked single-avatar .unity or .prefab file")
    with scene.open("rb") as f:
        text = f.read(32 * 1024 * 1024 + 1)
    if len(text) > 32 * 1024 * 1024:
        raise ValueError("Use direct assets for a scene larger than 32 MiB")
    parts = [
        s
        for s in re.split(r"(?m)^--- !u!", text.decode("utf-8-sig"))
        if s.startswith("114 ")
        and "\n  expressionParameters:" in s
        and "\n  expressionsMenu:" in s
    ]
    if len(parts) != 1 or not re.search(r"(?m)^  customExpressions: 1\s*$", parts[0]):
        raise ValueError(
            "Expected one explicit custom descriptor. Supply --parameters and --menu for a prefab instance"
        )

    def field(name):
        m = re.search(r"(?m)^  " + name + r":\s*(\{[^}]{1,300}\})", parts[0])
        if not m:
            raise ValueError(f"No {name} asset reference")
        return yaml.load(m[1], Loader=yaml.BaseLoader)

    return field("expressionParameters"), field("expressionsMenu")


def summarize(project, scene=None, params=None, menu=None, plan=()):
    project = project.resolve()
    assets = project / "Assets"
    if not assets.is_dir():
        raise ValueError("Point --project at a Unity project containing Assets")
    paths = index_assets(assets)
    errors = []
    warnings = []

    def resolve(ref):
        key = ref.get("guid", "")
        if key not in paths or ref.get("fileID") in (None, "0"):
            raise ValueError(
                "Missing direct asset reference. Check prefab overrides or embedded package assets in Unity"
            )
        path = paths[key]
        return path, ref["fileID"]

    if scene:
        p_ref, m_ref = descriptor(project / scene)
        pp, pi = resolve(p_ref)
        mp, mi = resolve(m_ref)
    elif params and menu:
        pp, pi = project / params, None
        mp, mi = project / menu, None
    else:
        raise ValueError("Pass one scene, or --parameters and --menu")
    raw = mono(pp, pi)
    if not isinstance(raw.get("parameters"), list):
        raise TypeError(f"No parameter list in {pp}")
    rows = {}
    for item in raw["parameters"]:
        key = item["name"]
        if not key:
            continue
        if key in rows:
            errors.append(f"Repeated parameter {key}")
            continue
        kind = item["valueType"]
        if kind not in ("0", "1", "2"):
            raise ValueError(f"Unknown parameter type for {key}")
        kind = TYPES[int(kind)]
        saved = item.get("saved", "0") == "1"
        synced = item.get("networkSynced", "1") == "1"
        width = 1 if kind == "Bool" else int(item.get("bitWidth", "8"))
        if not (1 <= width <= 8):
            raise ValueError(f"Unexpected bit width for {key}. Check current SDK")
        flipped = item.get("flippedRepresentation", "0") == "1"
        signed = (kind == "Float" and not flipped) or (kind == "Int" and flipped)
        default = float(item.get("defaultValue", "0"))
        if not math.isfinite(default):
            raise ValueError(f"Non-finite default for {key}")
        rows[key] = {
            "type": kind,
            "default": default,
            "saved": saved,
            "synced": synced,
            "bits": width if synced else 0,
            "signed": signed,
        }
    pages = []
    visited = set()

    def visit(path, fileid, crumb):
        ref = (path, fileid)
        if ref in visited:
            return
        visited.add(ref)
        if len(visited) > 512:
            raise ValueError("More than 512 reachable menus")
        controls = mono(path, fileid).get("controls")
        if not isinstance(controls, list):
            raise TypeError(f"Expected menu controls in {path}")
        if len(controls) > 8:
            errors.append(f"{crumb} has {len(controls)} items")
        names = []
        pages.append({"page": crumb, "count": len(controls), "controls": names})
        for c in controls:
            label = c.get("name", "")
            refs = [c.get("parameter") or {}] + (c.get("subParameters") or [])
            keys = [p.get("name") for p in refs if p and p.get("name")]
            names.append({"label": label, "parameters": keys})
            for key in keys:
                if key not in rows:
                    errors.append(f"{crumb}/{label} points to undefined {key}")
            if c.get("type") == "103":
                visit(*resolve(c.get("subMenu") or {}), crumb + "/" + label)
            if c.get("type") == "203":
                sub = c.get("subParameters") or []
                if (
                    len(sub) != 1
                    or not sub[0].get("name")
                    or rows.get(sub[0]["name"], {}).get("type") != "Float"
                ):
                    errors.append(f"Check radial subparameter at {crumb}/{label}")

    visit(mp, mi, "Root")
    bits = sum(x["bits"] for x in rows.values())
    add = {}
    existing = []
    for mod in dict.fromkeys(plan):
        for name, spec in MODULES[mod].items():
            if name in rows:
                p = rows[name]
                existing.append(name)
                if spec != (p["type"], p["default"], p["saved"], p["synced"]):
                    errors.append(f"Existing settings conflict for {name}")
                elif p["type"] == "Float" and p["signed"]:
                    warnings.append(
                        f"{name} is signed. Verify the unsigned radial mapping before reusing it"
                    )
                elif p["type"] == "Float" and p["bits"] != 8:
                    warnings.append(
                        f"{name} uses {p['bits']} bits. Check precision and neutral range"
                    )
            elif spec != add.setdefault(name, spec):
                errors.append(f"Conflicting plans for {name}")
    if existing:
        warnings.append(
            "Matching names only. Verify the existing clips, layers, masks and resets before reusing them"
        )
    cost = sum((1 if s[0] == "Bool" else 8) for s in add.values() if s[3])
    if bits + cost > 256:
        errors.append("Over 256 synced bits")
    return {
        "synced_bits": bits,
        "extra_bits": cost,
        "planned_bits": bits + cost,
        "free_bits": 256 - bits - cost,
        "missing": list(add),
        "existing": sorted(set(existing)),
        "pages": pages,
        "parameters": rows,
        "errors": errors,
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene", type=Path, nargs="?")
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--parameters", type=Path)
    ap.add_argument("--menu", type=Path)
    ap.add_argument(
        "--plan",
        nargs="+",
        choices=sorted(MODULES),
        default=[],
        help="Estimate only the selected parameter groups, including local resets",
    )
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.scene and (a.menu or a.parameters):
        ap.error("Choose a scene or two direct assets")
    try:
        r = summarize(a.project, a.scene, a.parameters, a.menu, a.plan)
    except (
        OSError,
        AttributeError,
        ValueError,
        TypeError,
        KeyError,
        yaml.YAMLError,
    ) as e:
        ap.error(str(e))
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        print(
            f"Synced bits {r['synced_bits']} + {r['extra_bits']} proposed = {r['planned_bits']}/256. "
            f"Remaining {r['free_bits']}."
        )
        for m in r["pages"]:
            print(
                f"{display_label(m['page'])} ({m['count']}/8)  "
                + " · ".join(display_label(x["label"]) for x in m["controls"])
            )
        if r["missing"]:
            print("Proposed names: " + ", ".join(r["missing"]))
        if r["existing"]:
            print("Already present: " + ", ".join(r["existing"]))
        for k in r["warnings"]:
            print("Review: " + k)
        for k in r["errors"]:
            print("Error: " + k)
    return int(bool(r["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
