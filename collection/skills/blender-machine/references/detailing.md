# Detailing and materials

## Detailing from the kit

- Build every part that is neither in a solid zone nor a kept mesh piece from kit families with parameters from the spec. Kept mesh pieces are not detailed in this phase: nothing here moves their vertices (`generated-mesh.md`). A missing family → add it to the kit library (parametric, reusable), not a one-off mesh.
- Detail hierarchy for a hangar close-up: macro (plates, volumes) → medium (panel splits, actuators, vents, hatches, hydraulic lines) → micro (bolts, grilles, small hatches, cable clamps). Micro detail never compensates for a weak silhouette.
- Panel lines are part joints. Lay a shell out into parts that would be made separately and then joined; seams and grooves run only along those boundaries, noticeable between large parts and thin around hatches and between panels of one row. By default split the shell with seams and folds; add overlay plates only where the design has real applique armour, and never draw a line for the look. The rule governs what you build: grooves already present in an approved generated mesh stay, and no new seams are cut into kept mesh pieces without the user's word — their relief is read from edge highlights (below).
- LODs are generated, not decimated: every kit script takes `--detail 0|1|2`. LOD0 everything; LOD1 without micro; LOD2 macro volumes only. Reducing the finished mesh instead is allowed under the conditions in `game-mesh.md`; a plain decimate modifier destroys bevels.
- Bevels and weighted normals on all hard edges of kit parts (kept mesh pieces get shading only); apply booleans; no n-gon artefacts on curved surfaces.
- Parts stay separate objects parented to their bone. Joining them is a step of the export, under the conditions in `game-mesh.md`; the source stays separate.
- Each part is one connected island unless the custom property `max_islands` says otherwise.
- Re-run `validate.py` after detailing: added details often create new collisions at extreme poses.

## Materials and paint

- Material presets shared by all units: painted armour, bare metal, dark metal/frames, rubber, hydraulics/chrome, glass, emissive sensors. Values from the design language.
- Until the review has accepted the shape, presets and flat colours are enough; unwrap and texture bakes belong to the game mesh (`game-mesh.md`). The edge-highlight data of kept mesh pieces (below) needs no unwrap and is baked before the review.
- Masks baked in Blender (Cycles bake, headless): ambient occlusion and an edge/curvature mask, into vertex colours or small per-unit mask textures. The engine material uses them for wear, dirt and edge highlights.
- Edge highlights for kept mesh pieces (unless the design language says otherwise; kit and solid parts keep the edge/curvature mask above): bake into the model the distance from each triangle corner to the nearest convex edges of its face (two spare UV channels), and let a second pass of the engine material draw a light band of a set width along those edges. A model without the data shows no band. Record the two channels in `contract.json`. The recipe is in `generated-mesh.md`.
- Paint schemes are data (`paint_schemes` in the spec): base, secondary, accent, optional camo pattern, unit number, insignia. Applied through material parameters and decals, so new schemes need no new geometry.
- Decals (numbers, hazard stripes, insignia) as separate decal meshes or engine decals, never painted into geometry.
- For `hangar` quality, check close-ups under studio light: no stretched UVs (after the unwrap), no see-through gaps between parts (a seam has a floor), no empty flat areas larger than the design language allows.
