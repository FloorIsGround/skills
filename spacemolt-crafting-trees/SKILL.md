---
name: spacemolt-crafting-trees
description: Generate complete interactive SpaceMolt crafting flowcharts from catalog JSON for viewing in any browser (or inline in T3 Code when available). Use to explore every downstream material path, trace routes to a destination, or inspect recipe quantities and facilities.
author: FloorIsGround
---

# SpaceMolt crafting flowcharts

Use the bundled Python generator to create a self-contained visual chart of every downstream recipe from one or more materials. The primary view is a node-and-arrow graph with zoom, pan, search, and recipe inspection. Preserve the complete set of alternative paths; a request about aluminum and chromium means paths from either material, not only their convergence or intersection.

## Generate

Resolve the user's materials to exact catalog item IDs. Supply a catalog JSON snapshot at `<path-to-catalog.json>` and query it read only. No Rust build, catalog refresh, game login, server, or dependency installation is needed.

Run `scripts/crafting_trees.py` relative to this skill directory (resolve it to an absolute path if invoking from another working directory):

```bash
python3 scripts/crafting_trees.py \
  --catalog <path-to-catalog.json> \
  --roots aluminum_ore chromium_ore \
  --output /absolute/task-owned/output/crafting-flowchart.html \
  --graph-json /absolute/task-owned/output/crafting-flowchart.json
```

Change `--roots` for other items. The optional graph JSON provides complete per-root reachability and provenance; `--recipes-only` omits construction data. Keep generated files in the active task's output directory, not inside the skill. The adjacent HTML template must stay beside the Python script. Both are bundled here, independent of a temporary checkout.

For inventory-based charts, extract the identifiable screenshot rows into a JSON object of exact item IDs to nonnegative integer quantities. Use `--inventory /absolute/stock.json --inventory-label "User screenshot"` instead of `--roots`; all positive-stock IDs become roots. Preserve quantities as snapshot labels. Do not guess truncated delivery-package contents or treat a screenshot as authenticated current state. Record any omitted rows and tell the user briefly.

## View the chart (browser or optional T3 inline)

The generated HTML is fully self-contained: it embeds compressed graph data, makes no network requests, and requires no server. Open it directly in any modern browser with native `DecompressionStream` support.

Optionally, when running inside an environment that provides T3 Code's `html_preview` and `html_render` tools, you can display the chart inline: read the generated HTML's complete contents, pass them to `html_preview`, inspect the result, then pass the same contents to `html_render` with its reported height (up to the tool's limit). T3's inline tools accept at most 512,000 HTML characters. The generator omits redundant index data from the embedded viewer while preserving all recipes, quantities, and construction definitions; the companion graph JSON retains the full indices. If a larger chart still exceeds the inline limit, use `--recipes-only` when construction was not requested, show separate complete charts per root, or open the standalone HTML file in a browser. Do not silently sample recipes or replace the chart with a screenshot.

The full graph is on the canvas, initially centered at a readable scale near the starting materials. The minimap shows the entire network; **Fit complete chart** fits it into the main canvas. Users can zoom or pan, select **Start at material**, search and **Trace paths**, or select nodes to inspect exact quantities and venues. **All paths** restores the complete view. Other-ingredient arrows and construction endpoints are optional visual layers; all required ingredients remain available in the recipe inspector regardless of layer visibility.

## Meaning of paths

- Reachability follows any reachable recipe input. Every additional ingredient and venue must still be supplied separately; this is not a feasibility, access, price, or profit calculation.
- Quantities are exact catalog amounts per run, not a cumulative bill of materials. Use the Rust planner separately for a chosen production quantity.
- All alternative recipes and multi-output edges remain. Cycles are represented by returning arrows; do not recursively enumerate infinite walks or choose a single default recipe.
- Ship and facility construction are terminal material uses. Building a facility does not imply its unrelated feedstock is obtainable.
- Report the source snapshot version and recorded capture time. Capture metadata is accepted only when the provenance sidecar's hash matches the catalog. Do not label an offline snapshot current.

When modifying the bundled viewer, regenerate an example and verify graph selection, zoom/pan, scope changes, destination tracing, and phone layout. Preserve full graph coverage while improving presentation.
