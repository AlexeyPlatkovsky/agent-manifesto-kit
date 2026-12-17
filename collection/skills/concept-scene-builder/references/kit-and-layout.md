# Kit inventory and layout extraction

Contents: Kit inventory · Layout extraction · Contradiction rules · Tools

## Kit inventory

`docs/art/kit.json` (+ human-readable `docs/art/kit.md`). One entry per asset:

```json
{
  "id": "tile_grass",
  "category": "terrain",
  "build": "engine",
  "reference": "docs/art/reference/kit/tile_grass.png",
  "dimensions": {"relative_to": "tile", "width": 1.0, "height": 0.1},
  "variants": 4,
  "materials": ["flock_grass", "tile_side_earth"],
  "tri_budget": 2000,
  "screen_share": "high",
  "notes": ""
}
```

- `build`: `engine` (tiles or terrain meshes, ground surfaces, grass/scatter, water, road and river surfaces, simple cliffs), `blender` (trees, rocks, buildings, ruins, bridges, complex props), `shader` (surface-only effects), `asset` (an object the viewer looks at closely — street furniture, machines, signs, shop fronts, hero props: built through the object conveyor (`assets.md`) with the `concept-asset-builder` skill).
- Large objects (a shop, a station, a house with a porch) are decomposed: a parent entry with `"parts": ["shop_building", "shop_awning", "shop_shelves", "shop_counter", ...]` and an `assembly` block (part ids with positions/rotations in the parent's metres). Every part is its own kit entry (usually `asset`) and gets its own sheet; decompose recursively until each part is one object a sheet can describe in 5 views.
- `dimensions`: relative to the tile for grid concepts, in metres for free-form concepts.
- `category`: terrain / architecture / props / vegetation / vfx — same categories as `art-direction-pass`.
- Derive the list from the kit sheet AND the scene concept: anything visible in the scene must exist in the kit.
- Cut references with `crop.py` (look at the sheet, write `boxes.json`, run, check the crops). If there is no kit sheet, crop from the scene concept.

## Layout extraction

Every scene has a ground plane. Map the concept's ground onto it first, then read the layout from that mapping. `grid_overlay.py` does both jobs.

**Grid concepts (`hex` / `square`):**
1. Estimate grid type, orientation (pointy/flat), columns, rows and the image pixels of the board's four corners.
2. Run `grid_overlay.py` and LOOK at the overlay. Adjust corners/cols/rows until cell outlines match the concept's cells. Raised tiles look shifted, the board is treated as a plane.
3. Read the concept cell by cell and fill the layout JSON.

**Free-form concepts (`free`):**
1. Find a scale reference: objects of known size (door ≈ 2.1 m, road lane ≈ 3.5 m, car ≈ 4.5 m, person ≈ 1.8 m, storey ≈ 3 m). Record which ones you used.
2. Pick four ground points that form a rectangle in the world (field corners, road edges, a building footprint, a plaza). Estimate its size in metres.
3. Run `grid_overlay.py --grid square --cell-m <size>` as a MEASUREMENT grid: each label is the metre coordinate of its cell's centre. Adjust until the grid lies convincingly on the ground (parallel to roads, square on building footprints).
4. Read positions, sizes and rotations of everything on the ground in metres. Elevated parts (hills, roofs, plateaus) are measured at their base.
5. In perspective or third-person views, measure only the ground region where the grid is reliable. Treat the horizon, skyline and distant hills as `backdrop` elements with a direction and rough distance, not as precisely placed objects.

Save the final overlay next to the layout; it is the evidence for every placement.

Layout format `docs/art/layout/<scene>.json`. The `space` block decides how positions are written.

Grid example:

```json
{
  "space": {"type": "hex", "orientation": "pointy", "coords": "axial", "cell_size_m": 2.0},
  "cells": [
    {"q": 0, "r": 0, "terrain": "grass", "height": 0, "features": ["rock_small"], "seed": 11}
  ],
  "paths": [
    {"type": "road", "cells": [[4, 7], [4, 6], [5, 5]], "style": "spline_through_centres"},
    {"type": "river", "cells": [[-1, 3], [0, 3], [1, 4]], "width": 0.45}
  ],
  "structures": [
    {"kit": "factory_a", "anchor": [5, 0], "footprint": [[5, 0], [6, 0]], "rotation_deg": 0}
  ],
  "scatter": [
    {"kit": ["tree_conifer", "tree_broadleaf"], "cells": [[10, 1], [11, 1]], "density": 0.9, "seed": 5}
  ],
  "camera": {"preset": "concept_view"},
  "spawn_hints": [{"cell": [3, 1], "note": "unit in concept"}],
  "notes": ["factory_a overflows one hex in the concept -> 2-hex footprint"]
}
```

Free-form example (metres, x right, y away from camera, height up):

```json
{
  "space": {"type": "free", "units": "m", "extent": [0, 0, 120, 80], "scale_refs": ["road lane 3.5 m", "door 2.1 m"]},
  "terrain": {
    "heights": [{"at": [30, 20], "h": 4.0, "radius": 12, "profile": "plateau"}],
    "regions": [{"material": "dry_grass", "polygon": [[0, 0], [40, 0], [40, 25], [0, 30]]}]
  },
  "paths": [
    {"type": "road", "points": [[0, 60], [50, 45], [120, 40]], "width": 6.0},
    {"type": "river", "points": [[0, 30], [60, 35], [120, 28]], "width": 4.0}
  ],
  "objects": [{"kit": "factory_a", "pos": [62, 18], "rot_deg": 15, "scale": 1.0}],
  "scatter": [{"kit": ["tree_conifer"], "polygon": [[90, 0], [120, 0], [120, 30]], "density_per_100m2": 2.0, "seed": 5}],
  "backdrop": [{"kit": "hills_far", "direction_deg": 0, "distance_m": 400}],
  "camera": {"preset": "concept_view"},
  "spawn_hints": [],
  "notes": []
}
```

Square grids use `x, y` instead of `q, r`. If the project already has its own map format, keep this JSON as the extraction result and write an adapter.

## Contradiction rules

Record every resolution in `layout.notes` and in `kit.md`:
- Building larger than a cell → multi-cell footprint, or an allowed overhang (state the max, e.g. ≤ 15% of a cell). Never scale the grid to fit one building.
- Road or river not aligned with the grid → path through cell centres, smoothed with a spline, keeping the concept's visual direction as closely as the grid allows.
- Inconsistent cell sizes → one cell size.
- Objects at inconsistent scales (free-form) → normalise to the scale references; note the objects that were resized.
- Several vanishing points or a distorted ground → pick the dominant ground plane, accept small placement errors elsewhere.
- Scene and kit sheet disagree on an asset → the scene wins for proportions in context, the kit sheet wins for detail and materials.
- The user overrides the concept ("the concept is wrong here") → record it as a rule like the ones above, so no later pass reverts it.

## Tools

Invoke by path from the project root (requires Pillow and numpy). `compare.py` and the capture harness come from `art-direction-pass` when it is installed.

- `scripts/grid_overlay.py CONCEPT --grid hex|square --orient pointy|flat --cols N --rows M --corners "x,y x,y x,y x,y" [--cell-m METRES] -o overlay.png` — projects a grid through the four corner pixels (TL TR BR BL of the grid's bounding box as it appears). Labels are axial `q,r` (hex) or `col,row` (square); with `--cell-m` a square grid becomes a measurement grid whose labels are the metre coordinates of each cell's centre. Corners that are repeated, collinear or out of order are rejected. The board is a plane: raised tiles look shifted.
- `scripts/crop.py SHEET boxes.json -o docs/art/reference/kit/` — `boxes.json` is `{"tile_grass": [x0, y0, x1, y1], ...}` in sheet pixels; names must be plain file names, and all boxes are checked before anything is written.
- `scripts/blend.py CONCEPT RENDER -o out.png [--alpha 0.5]` — overlays the render (resized to the concept) for camera and layout alignment.

Tests of the tools themselves: `python3 -B -m unittest discover -s .claude/skills/concept-scene-builder/scripts` (skipped without Pillow and numpy).
