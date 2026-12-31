# /// script
# requires-python = ">=3.10"
# dependencies = ["UnityPy==1.25.4"]
# ///
"""Estimate material texture storage in a trusted, locally built Windows VRCA.

No texture extraction, writes or API requests. The estimate counts material references
in the bundle, not VRChat's live state. Unknown formats and missing resources fail closed.
"""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

MIB = 1 << 20
BLOCK_BYTES = {
    "DXT1": 8,
    "DXT1Crunched": 8,
    "BC4": 8,
    "DXT3": 16,
    "DXT5": 16,
    "DXT5Crunched": 16,
    "BC5": 16,
    "BC6H": 16,
    "BC7": 16,
}
# Limit estimates to formats with an unambiguous texel or 4x4 block size on Windows.
PIXEL_BYTES = {
    "Alpha8": 1,
    "R8": 1,
    "R16": 2,
    "RG16": 2,
    "RG32": 4,
    "RGBA32": 4,
    "ARGB32": 4,
    "BGRA32": 4,
    "RGB9e5Float": 4,
    "RHalf": 2,
    "RGHalf": 4,
    "RGBAHalf": 8,
    "RFloat": 4,
    "RGFloat": 8,
    "RGBAFloat": 16,
    "RGBA64": 8,
}
ARRAY_FORMATS = {
    "RGB_DXT1": "DXT1",
    "RGBA_DXT3": "DXT3",
    "RGBA_DXT5": "DXT5",
    "R_BC4": "BC4",
    "RG_BC5": "BC5",
    "RGB_BC6H": "BC6H",
    "RGBA_BC7": "BC7",
    "R8G8B8A8": "RGBA32",
    "R8": "R8",
    "R8G8": "RG16",
    "R16G16B16A16": "RGBAHalf",
    "R32G32B32A32": "RGBAFloat",
}


def mip_bytes(width, height, fmt, levels, layers=1):
    """Count every stored level for every slice, including sub-4x4 tail blocks."""
    if (
        min(width, height, levels, layers) < 1
        or levels > max(width, height).bit_length()
    ):
        raise ValueError("Invalid texture dimensions or mip count")
    total = 0
    for _ in range(levels):
        if fmt in BLOCK_BYTES:
            total += ((width + 3) // 4) * ((height + 3) // 4) * BLOCK_BYTES[fmt]
        elif fmt in PIXEL_BYTES:
            total += width * height * PIXEL_BYTES[fmt]
        else:
            raise ValueError(f"Unsupported Windows texture format {fmt}")
        width, height = max(1, width // 2), max(1, height // 2)
    return total * layers


def inspect(path):
    import UnityPy
    from UnityPy.enums import GraphicsFormat, TextureFormat

    if not path.is_file() or path.suffix.lower() != ".vrca":
        raise ValueError("Pass a trusted local .vrca file")
    # Reading bytes limits the input to this bundle. Never search its parent directory.
    archive = UnityPy.load(path.read_bytes())
    objects = list(archive.objects)
    refs, images = defaultdict(set), {}
    for obj in objects:
        key = (id(obj.assets_file), obj.path_id)
        kind = obj.type.name
        if kind == "Material":
            mat = obj.read()
            for prop, env in mat.m_SavedProperties.m_TexEnvs:
                ptr = env.m_Texture
                if not ptr.m_PathID:
                    continue
                if ptr.m_FileID:
                    raise ValueError(
                        f"External texture reference at {mat.m_Name} {prop}"
                    )
                refs[key[0], ptr.m_PathID].add((mat.m_Name, prop))
        elif kind in {"Texture2D", "Texture2DArray", "Cubemap"}:
            images[key] = obj
        elif kind in {
            "Texture3D",
            "CubemapArray",
            "RenderTexture",
            "CustomRenderTexture",
            "Texture2DArraySparse",
            "SparseTexture",
        }:
            raise ValueError(f"{kind} requires separate accounting")
    if not refs or refs.keys() - images.keys():
        raise ValueError("No complete set of local material textures found")
    rows = []
    for key, obj in images.items():
        image = obj.read()
        kind = obj.type.name
        w, h, levels = image.m_Width, image.m_Height, image.m_MipCount
        if kind == "Texture2DArray":
            layers = image.m_Depth
            name = GraphicsFormat(image.m_Format).name.rsplit("_", 1)[0]
            fmt = ARRAY_FORMATS.get(name, name)
        else:
            layers = 6 if kind == "Cubemap" else 1
            fmt = TextureFormat(image.m_TextureFormat).name
        size = mip_bytes(w, h, fmt, levels, layers)
        if kind == "Texture2DArray" and size != image.m_DataSize:
            raise ValueError(f"Unexpected array byte layout for {image.m_Name}")
        if kind != "Texture2DArray":
            if image.m_ImageCount != layers:
                raise ValueError(f"Unexpected face or image count for {image.m_Name}")
            if (
                not fmt.endswith("Crunched")
                and image.m_CompleteImageSize * layers != size
            ):
                raise ValueError(f"Unexpected byte layout for {image.m_Name}")
        rows.append(
            {
                "name": image.m_Name,
                "kind": kind,
                "width": w,
                "height": h,
                "format": fmt,
                "levels": levels,
                "layers": layers,
                "bytes": size,
                "base_bytes": mip_bytes(w, h, fmt, 1, layers),
                "bindings": sorted(refs.get(key, ())),
            }
        )
    rows.sort(key=lambda x: (-x["bytes"], x["kind"], x["name"]))
    total = sum(x["bytes"] for x in rows if x["bindings"])
    other = sum(x["bytes"] for x in rows if not x["bindings"])
    return {
        "material_bytes": total,
        "other_bytes": other,
        "material_mib": total / MIB,
        "unique_material_textures": sum(bool(x["bindings"]) for x in rows),
        "textures": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument(
        "--limit",
        type=float,
        metavar="MIB",
        help="Exit 1 above a chosen texture budget, e.g. 75 for PC Good",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Include names and bindings for local review",
    )
    args = parser.parse_args()
    if args.limit is not None and (not math.isfinite(args.limit) or args.limit <= 0):
        parser.error("Supply a positive, finite limit")
    try:
        data = inspect(args.bundle)
    except (
        OSError,
        ValueError,
        AttributeError,
        KeyError,
        TypeError,
        ImportError,
    ) as exc:
        parser.error(str(exc))
    total = data["material_mib"]
    if args.limit is not None:
        data.update(limit_mib=args.limit, headroom_mib=args.limit - total)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(
            f"{data['unique_material_textures']} distinct material textures, "
            f"{data['material_bytes']:,} bytes, {total:.4f} MiB"
        )
        print(f"Other bundled textures excluded: {data['other_bytes'] / MIB:.4f} MiB")
        if args.limit is not None:
            print(f"Space left at {args.limit:g} MiB: {args.limit - total:+.4f} MiB")
        print("MiB      Dimensions      Mips  Format          Texture")
        for row in data["textures"]:
            if not row["bindings"]:
                continue
            dims = f"{row['width']}x{row['height']}x{row['layers']}"
            print(
                f"{row['bytes'] / MIB:7.3f}  {dims:<15} {row['levels']:>3}  "
                f"{row['format']:<15} {row['name']!r}"
            )
        print("Estimate only. Confirm the overall rank and texture memory in VRChat.")
    return int(args.limit is not None and total > args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
