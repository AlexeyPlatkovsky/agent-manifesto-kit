# Building the kit

Contents: Object conveyor · Order · Per-asset loop · Engine-procedural assets · Blender assets

## Object conveyor (`build: asset`)

Objects the viewer looks at closely are built one by one to concept fidelity with the `concept-asset-builder` skill, in one shared style. The conveyor gets early owner feedback on ONE object and then runs the rest without the owner. Without that skill, build `asset` entries as Blender assets (below) and keep the pilot and style-file steps.
1. **Sheets.** Each `asset` entry needs an asset sheet (5 views + detail on a plain background). Cut it from the kit sheet if there is one; otherwise generate it from the scene crop in the layout and rendering style of an approved sheet (see its sheet step). Keep all sheets of a scene visually consistent (same background, light, weathering language).
2. **Pilot.** Pick one object of medium complexity with a high screen share and the scene's typical materials (not the simplest, not the hardest). Build it with concept-asset-builder in pilot mode. Show it to the owner (concept | result per view, close-ups); record every remark that generalises into `docs/art/style/<scene>_style.md` (numbered rules with reasons). Iterate until the owner accepts the pilot. Do not start other assets before this: every remark on the pilot would otherwise be repeated on every object. Unattended: build the pilot, record the open questions in `kit.md`, and continue with the style file the pilot's reviews produced.
3. **Conveyor.** Run the remaining `asset` entries through concept-asset-builder in parallel (one builder agent or session per object and engine, each on its own files), each with: its sheet, the scene style file, the pilot's code as the style library, the shared frozen studio. Each object goes through its own review rounds. Show the owner results in batches with a line-up next to the pilot at true relative scale; new general remarks go into the style file for the next objects (re-run earlier objects only if the owner asks).
4. **Composite objects.** Build the parts of a decomposed object through the conveyor, then assemble them from the `assembly` block, and check the whole (contact, gaps, scale between parts, `defect-pass.md`) before it enters the scene.
5. Finished assets export as GLB (its engine transfer: bake per part, join after) into the kit with their kit id; the scene builder places them like any other kit asset.

## Order

Before the first iteration of an asset, read its section in `field-lessons.md` (rules and recipes from
real runs: grass, roads, water, trees, buildings, light, performance, porting between engines).

Order by screen share and dependency:
ground (tiles or terrain mesh) → surface materials → elevation (height levels, hills, cliffs) → paths (roads, rivers, bridges) → ground scatter (grass, tufts, pebbles) → vegetation → rocks → buildings → ruins and debris → backdrop.

## Per-asset loop

For each asset, up to `max_asset_iterations`:
1. Build or regenerate it.
2. Capture `kit_<id>`.
3. `compare.py sheet reference.png render.png` (from `art-direction-pass`), or any side-by-side image, and LOOK at it.
4. Fix the biggest 1–3 differences: silhouette and proportions first, then materials, then detail.
   - When the user says it is far from the concept: first write how the concept looks, how ours looks, and the 5 main differences with a fix each.
   - Add a new feature at low strength and measure its share against the concept (area of dust, cracks per metre, stone count); first passes at full strength overshoot.
   - Matching colour statistics is not matching the look: compare 3x crops and structure metrics too.
5. Run the defect pass (`defect-pass.md`) on the result. Fix what it finds before anything else; never report an iteration that has not passed it.
6. Log in `docs/art/kit.md`: status (draft / matched / accepted with gaps), remaining differences, which defect checks ran.

For assets with high screen share, also run a fresh blind reviewer (a subagent, or a separate session when the tool has none; reference, close crops, the defect checklist and the render only) before marking them matched; guard its verdict with metrics measured on the same crops (luminance quantiles, hue/value of the region, share of each feature such as dust or cracks, element counts). `asset` entries get their review loop from concept-asset-builder instead. If the user reviews the renders themselves and asks for no subagents, skip the reviewer, never the defect pass.

## Engine-procedural assets

- Tiles (grid concepts): prism with beveled top edge, side band with its own material if the concept shows one, height levels as stacked prisms; cliff sides with displaced rock material.
- Terrain (free-form concepts): heightmap mesh built from `terrain.heights`, surface materials blended by masks from `terrain.regions`, soft transitions; cliffs as separate meshes where slopes are steep.
- Ground surfaces: noise-driven albedo and roughness; break tiling at gameplay distance with world-space macro noise.
- Colours: sample the concept (hue/luminance quantiles of the region), not the user's words. Mind colour spaces (sRGB uniforms vs linear literals). Fade sub-pixel detail (joints, bump) with distance and cap the bump tilt.
- Grass and scatter: instanced cards or small meshes, density and colour range from the concept, slight per-instance hue/value jitter. For full-coverage grass use camera-following GPU blades (recipe in `field-lessons.md`).
- Water: match the concept (glossy resin, realistic, stylised flat); visible bed if the concept shows one.
- Roads: mesh or decal along a spline (through cell centres on grids), with edge wear and kerbs if the concept has them.

## Blender assets

- One script per asset family: `tools/blender/kit/<family>.py`. Parameters at the top, `--seed` and `--out` from the command line, deterministic.
- Export GLB: metres, Y-up, applied transforms, pivot at base centre, names `<id>_<variant>`. `bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True, export_yup=True)`.
- Respect `tri_budget`. Bevels and weighted normals on hard surfaces; no subdivision for its own sake.
- Trees: trunk/branch curves + clusters of displaced blobs (broadleaf), stacked noisy cones (conifer); vertex colours or a small gradient material for value variation.
- Rocks: displaced icosphere → decimate → bevel; moss via a top-facing mask.
- Buildings: modular parts (walls, window bands, roller doors, roof units, pipes, ladders, chimneys) assembled by parameters; ruins reuse the same parts with breaks and a debris scatter.
- Keep the scripts: regenerating variants must never require manual Blender work.
- Encode placement rules as build-time checks that fail the script (not warnings): ladders, pipes and signs never cross windows or doors; windows are derived from the same column grid as the pilasters (one opening per bay); doors and their canopies stay below window bands; parts stay inside the footprint or tile; roof equipment fits inside the parapet. Every defect found in the defect pass that a rule could have caught becomes a new check.
