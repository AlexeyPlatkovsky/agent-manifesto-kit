# Build and engine transfer

## Build

Prefer one fresh builder agent per engine (same model as you, high effort), working in parallel on separate files, with `assets/templates/agent_brief.md` filled in. A fresh agent with a written brief tests the method: if it fails, the brief or the description is missing something. Build yourself only for a single small object.

What every builder must know (put it in the brief):
- **Frozen studio**: `blender/studio.py` (camera-relative 3-light rig scaled to the object height, Standard view transform, exposure −0.3, shadow catcher) and `threejs/studio.js` + `threejs/index.html` (same convention; the model module exports `buildModel(spec)`; needs `three` 0.187, see Prerequisites in `SKILL.md`). All objects of a scene are lit identically; never tune light to hide a material problem.
- **Commands**: Blender build `Blender -b --factory-startup --python blender/build_object.py` (ends with `studio.setup(SPEC); studio.save(ROOT, "object")`), render `Blender -b --factory-startup blender/object.blend --python blender/render_views.py -- --samples 32` (96 for finals); Three.js: a vite server rooted at the workspace, `node tools/capture.mjs threejs --base http://localhost:<port>`.
- **Geometry rules**: no sharp edges anywhere (real rounded geometry with smooth normals, 2–12 mm by part size); parts never intersect or float; counts and proportions from the spec.
- **Textures**: optional, via `tools/gen_texture.sh <out> <WxH> <x|xy|none> "<description>"` (Codex image generation, concept attached). A generated texture is only the paint base: clean out baked chips, moss and stains (hue/lightness filter) so wear comes only from the procedural layer tied to geometry; discard a texture with 20%+ "chips".
- **Wear language**: `wear-language.md` (chips as flakes, edges first, drip clusters with bell-curve lengths, grime only low, dull marks) with implementations in `examples/` and in the scene's style library. Copy functions; keep the scene's language.
- **Self-check before any review**: 5-view sheets (`tools/sheet.py`), 2x close-ups of every part, `python3 tools/wear_stats.py out/<pipeline>` against `out/wear_stats_concept.json`, `python3 tools/metrics.py <pipeline>` (silhouette IoU ≥ 0.9 per view, zone ΔE).
- **Extra renders**: anything the 5 views cannot show (interiors as floor-plan cutaways, sections, close-ups of key parts) goes to `out/<pipeline>/extra_*.png`; the review attaches them with no concept counterpart.
- **Decisions log** `reviews/<pipeline>_decisions.md`: what was done and why, deliberate deviations from the spec or description. The reviewer reads it.

## Large and composite objects

A building, a kiosk or anything with an interior is still one asset for this skill, built from parts in one script; concept-scene-builder decomposes larger things (a street block) before calling it.
- Spec: give the plan (rooms, stairs, partitions with door openings) next to the façades; interiors that are not visible from outside still need correct geometry (walls never cross windows, openings are walkable) and are judged from the extra cutaway renders.
- Framing: set `cameras.image` wider than tall (e.g. 1400 × 1000) for wide objects; the studios fit both axes.
- Performance: repeated elements (roof tiles, slats, bricks) as arrays/instances, not thousands of unique objects.
- Expect about twice the time of a small prop (the shop: ~2.5 h for one builder and 3 review rounds) and the same ceiling: massing, roof and openings reach 8–9, stains and grime stay around 6–8.

## Engine transfer

Blender is the reference renderer; other engines get the asset as a baked GLB:
- `Blender -b --factory-startup blender/object.blend --python blender/bake_export.py -- --samples 96` bakes base colour (with procedural wear), AO (multiplied into the colour), roughness and normal per part into one atlas and joins the parts only AFTER baking (joined, the edge masks read the joints between parts as edges and bake light outlines).
- In the target engine turn runtime AO off (it is baked), and calibrate to the Blender render with light intensity and exposure, not with material colour (a colour multiplier tints chips and marks). `tools/compare_to.py <pipeline> blender` prints zone lightness/chroma deltas; aim for |ΔL| ≤ 5.
- Keep the page background identical: tone mapping also darkens a coloured background (three.js: scale the background colour to compensate; Godot: render with a transparent background and composite, `tools/composite_godot.py`). Godot capture: `scripts/godot/` (copy `project.godot` and `capture.gd` next to `object.glb`, `godot --headless --path . --import`, then `godot --path . --script capture.gd`; Godot does not render headless).
