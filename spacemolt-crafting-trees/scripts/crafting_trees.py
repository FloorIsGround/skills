#!/usr/bin/env python3
"""Generate a self-contained visual flowchart of every downstream catalog path."""

from __future__ import annotations

import argparse
import base64
from collections import defaultdict, deque
from decimal import Decimal
import gzip
import hashlib
import json
from pathlib import Path
import sys


TEMPLATE = Path(__file__).with_suffix(".html")


def entities(catalog: dict, kind: str) -> dict[str, dict]:
    rows = catalog.get(kind, [])
    if not isinstance(rows, list):
        raise ValueError(f"{kind} must be a list")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError(f"Every {kind} entry needs a nonempty string id")
        if row["id"] in result:
            raise ValueError(f"Duplicate {kind} id: {row['id']}")
        result[row["id"]] = row
    return result


def amounts(row: dict, field: str) -> list[list[str]]:
    rows = row.get(field, [])
    if not isinstance(rows, list):
        raise ValueError(f"{row['id']}.{field} must be a list")
    result = []
    for amount in rows:
        if not isinstance(amount, dict):
            raise ValueError(f"Invalid amount in {row['id']}.{field}")
        item, quantity = amount.get("item_id"), amount.get("quantity")
        if not isinstance(item, str) or not item:
            raise ValueError(f"Invalid item id in {row['id']}.{field}")
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float, Decimal)):
            raise ValueError(f"Invalid quantity in {row['id']}.{field}: {item}")
        if not Decimal(str(quantity)).is_finite() or quantity <= 0:
            raise ValueError(f"Quantity must be finite and positive: {row['id']}.{field}")
        # Quantities are labels, never JS numbers: preserve large catalog integers.
        result.append([item, str(quantity)])
    return result


def downstream(roots: list[str], consumers: dict, recipes: dict) -> dict:
    """Any-input reachability; visit items once while retaining EVERY recipe edge."""
    depths = dict.fromkeys(roots, 0)
    used = set()
    queue = deque(roots)
    while queue:
        item = queue.popleft()
        for recipe_id in consumers.get(item, []):
            used.add(recipe_id)
            for output, _ in recipes[recipe_id]["outputs"]:
                if output not in depths:
                    depths[output] = depths[item] + 1
                    queue.append(output)
    return {"items": sorted(depths), "recipes": sorted(used), "depths": depths}


def build_graph(catalog: dict, roots: list[str], *, include_construction: bool = True) -> dict:
    if not isinstance(catalog, dict):
        raise ValueError("Catalog must be a JSON object")
    items = entities(catalog, "items")
    source_recipes = entities(catalog, "recipes")
    ships = entities(catalog, "ships")
    facilities = entities(catalog, "facilities")
    consumers = defaultdict(list)
    recipes = {}
    names = {id_: row.get("name", id_) for id_, row in items.items()}
    for id_, row in source_recipes.items():
        inputs, outputs = amounts(row, "inputs"), amounts(row, "outputs")
        venues = row.get("produced_by_facility_ids", [])
        if not isinstance(venues, list) or any(not isinstance(v, str) for v in venues):
            raise ValueError(f"Invalid facility IDs in {id_}")
        recipes[id_] = {
            "name": row.get("name", id_), "inputs": inputs, "outputs": outputs,
            "workshop": bool(row.get("hand_craftable")) and not row.get("facility_only", False),
            "venues": venues, "passive": [],
        }
        if row.get("fuel_output"):
            recipes[id_]["fuel_output"] = str(row["fuel_output"])
        for item, _ in inputs:
            if id_ not in consumers[item]:
                consumers[item].append(id_)
        for item, _ in inputs + outputs:
            names.setdefault(item, item)
    for kind, rows, field in [("module", items, "passive_recipe"), ("ship", ships, "passive_recipes")]:
        for id_, row in rows.items():
            ids = row.get(field, [])
            if isinstance(ids, str):
                ids = [ids]
            for recipe_id in ids:
                if recipe_id in recipes:
                    recipes[recipe_id]["passive"].append(f"{kind}: {row.get('name', id_)}")
    roots = list(dict.fromkeys(roots))
    if not roots:
        raise ValueError("Supply at least one root item ID")
    unknown = [root for root in roots if root not in names]
    if unknown:
        raise ValueError("Unknown root item ID(s): " + ", ".join(unknown))
    reach = {root: downstream([root], consumers, recipes) for root in roots}
    all_items = set().union(*(set(r["items"]) for r in reach.values()))
    all_recipes = set().union(*(set(r["recipes"]) for r in reach.values()))
    selected = {id_: recipes[id_] for id_ in sorted(all_recipes)}
    referenced = set(all_items)
    for recipe in selected.values():
        referenced.update(item for item, _ in recipe["inputs"] + recipe["outputs"])
    construction, build_uses = {}, defaultdict(list)
    if include_construction:
        for kind, rows in [("ship", ships), ("facility", facilities)]:
            for id_, row in rows.items():
                inputs = amounts(row, "build_materials")
                supplied = {item for item, _ in inputs} & all_items
                if not supplied:
                    continue
                key = f"{kind}:{id_}"
                entry = {"id": id_, "kind": kind, "name": row.get("name", id_), "inputs": inputs}
                for field in ["shipyard_tier", "level", "upgrades_from", "faction"]:
                    if row.get(field) is not None:
                        entry[field] = row[field]
                construction[key] = entry
                for item in sorted(supplied):
                    build_uses[item].append(key)
                referenced.update(item for item, _ in inputs)
    for root, row in reach.items():
        row["construction"] = sorted({key for item in row["items"] for key in build_uses.get(item, [])})
    venue_ids = {venue for recipe in selected.values() for venue in recipe["venues"]}
    return {
        "version": str(catalog.get("version", "unknown")), "roots": roots,
        "items": {id_: names.get(id_, id_) for id_ in sorted(referenced)},
        "undefined_items": sorted(referenced - items.keys()),
        "recipes": selected,
        "consumers": {item: sorted(id_ for id_ in ids if id_ in all_recipes)
                      for item, ids in sorted(consumers.items()) if item in all_items},
        "venues": {id_: facilities.get(id_, {}).get("name", id_) for id_ in sorted(venue_ids)},
        "construction": construction, "build_uses": dict(build_uses), "reach": reach,
    }


def render_html(graph: dict) -> str:
    # Base64 keeps catalog text inert; gzip keeps a complete catalog view small
    # enough to pass through T3's inline HTML/file-output boundaries.
    viewer = dict(graph)
    viewer["reach"] = {root: {key: row[key] for key in ("items", "recipes", "depths")}
                       for root, row in graph["reach"].items()}
    viewer["build_counts"] = {item: len(uses) for item, uses in viewer.pop("build_uses").items()}
    encoded = json.dumps(viewer, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    packed = base64.b64encode(gzip.compress(encoded, mtime=0)).decode("ascii")
    return TEMPLATE.read_text(encoding="utf-8").replace("__GRAPH_DATA__", packed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True, help="SpaceMolt catalog JSON (read only)")
    parser.add_argument("--roots", nargs="+", metavar="ITEM_ID", help="Starting IDs; defaults to inventory IDs, otherwise aluminum/chromium ore")
    parser.add_argument("--inventory", type=Path, help="Snapshot stock labels: JSON object of item IDs to nonnegative integer quantities")
    parser.add_argument("--inventory-label", help="Human-readable source of the inventory snapshot")
    parser.add_argument("--output", type=Path, required=True, help="Self-contained HTML output")
    parser.add_argument("--graph-json", type=Path, help="Also write the derived graph as JSON")
    parser.add_argument("--recipes-only", action="store_true", help="Omit ship/facility construction leaves")
    args = parser.parse_args(argv)
    try:
        protected = {args.catalog.resolve(), TEMPLATE.resolve(), Path(__file__).resolve(),
                     args.catalog.with_name("catalog.source.json").resolve()}
        if args.inventory:
            protected.add(args.inventory.resolve())
        outputs = [args.output] + ([args.graph_json] if args.graph_json else [])
        if any(path.resolve() in protected for path in outputs):
            raise ValueError("Output must not overwrite the catalog, provenance, or generator")
        if len({path.resolve() for path in outputs}) != len(outputs):
            raise ValueError("HTML and graph JSON need distinct output paths")
        raw = args.catalog.read_bytes()
        inventory = {}
        if args.inventory:
            inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
            if not isinstance(inventory, dict) or any(not isinstance(id_, str) or not id_ or
                isinstance(qty, bool) or not isinstance(qty, int) or qty < 0 for id_, qty in inventory.items()):
                raise ValueError("Inventory must map item IDs to nonnegative integer quantities")
        roots = args.roots if args.roots is not None else (
            [id_ for id_, qty in inventory.items() if qty > 0] if args.inventory else ["aluminum_ore", "chromium_ore"])
        graph = build_graph(json.loads(raw, parse_float=Decimal), roots,
                            include_construction=not args.recipes_only)
        graph["inventory"] = {id_: str(qty) for id_, qty in inventory.items()}
        if args.inventory:
            graph["inventory_label"] = args.inventory_label or args.inventory.name
        graph["provenance"] = {"catalog": str(args.catalog.resolve()),
                               "sha256": hashlib.sha256(raw).hexdigest()}
        sidecar = args.catalog.with_name("catalog.source.json")
        if sidecar.is_file():
            source = json.loads(sidecar.read_text(encoding="utf-8"))
            if isinstance(source, dict) and source.get("sha256") == graph["provenance"]["sha256"]:
                graph["provenance"].update({key: source[key] for key in ["source", "retrieved_at"] if key in source})
        html = render_html(graph)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html, encoding="utf-8")
        if args.graph_json:
            args.graph_json.parent.mkdir(parents=True, exist_ok=True)
            args.graph_json.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"html": str(args.output.resolve()), "catalog_version": graph["version"],
                          "recipes": len(graph["recipes"]), "root_stats": {
                              root: {"downstream_items": len(row["items"]) - 1,
                                     "recipes": len(row["recipes"]), "construction_leaves": len(row["construction"])}
                              for root, row in graph["reach"].items()}}))
        return 0
    except (OSError, ValueError) as error:
        parser.exit(2, f"crafting_trees: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
