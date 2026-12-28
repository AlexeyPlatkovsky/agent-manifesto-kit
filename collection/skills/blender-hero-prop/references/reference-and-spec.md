# Reference and spec

## Workspace and reference

1. `.claude/skills/blender-hero-prop/scripts/init_workspace.sh <dir> <concept.png> [scene_style.md]` creates the layout below and copies the tools into `<dir>/tools`, the studios into `<dir>/blender` and `<dir>/threejs`. Work from `<dir>`.
   ```
   reference/concept.png, boxes.json, crops/{3q,front,back,left,right,detail}.png, zones.json
   spec/object.json            measured geometry, palette, cameras (Spec)
   brief/wear_description.md   numeric target (`wear-description.md`); scene_style.md; rubric.json; agent_brief.md
   blender/ threejs/           studio (frozen) + the builder's code
   out/<pipeline>/<view>.png   renders; reviews/; reports/; textures/
   ```
2. **No sheet yet?** Generate one with Codex image generation (`codex exec -m gpt-6.2-sol -c model_reasoning_effort=high -i <scene crop> -i <an approved sheet of the same scene>`, prompt via stdin; Codex 0.180 and later: `--effort high` instead of the deprecated `-c`). Ask for: the same layout and rendering style as the approved sheet, 5 labelled views at the same scale and camera height, a detail panel, palette and proportions, neutral soft studio light (not the scene's mood light), and weathering in the scene's language (name it: chips to primer with ragged edges at edges and corners, short rust drips under seams, grime only at the bottom). Look at the result before using it; regenerate if views disagree or are cropped. Then check it against the scene concept and the style file: image models like to draw wear as a regular lattice of identical patches (a building sheet drew peeling plaster as a diamond grid) — a stamped pattern the style forbids. Keep the sheet for shape, layout and colour, and name the scene concept as the reference for the wear language in the description, so neither the builder nor the reviewer copies the stamp.
3. Cut the views: write `reference/boxes.json` ({view: [x0, y0, x1, y1]} in sheet pixels, include the whole object and a margin, exclude labels), run `python3 tools/crop.py`, LOOK at every crop.
4. View conventions (used by every studio): azimuth 0 = front (+Z), positive toward +X; `left` = −90 (the front edge appears on the RIGHT of the image), `right` = +90, `3q` = the sheet's 3/4 (estimate the azimuth from the visible front/side width ratio: tan(az) ≈ (W/D)·(side px/front px)). Elevation: 8–15° (top surfaces barely visible); all views share one elevation unless the sheet clearly differs.

## Spec from pixels

Geometry is measured, not judged by eye.

`python3 tools/measure_silhouette.py front --height <h>` (and `back`, `left`, `right`) prints mm/px, the width profile by height and the largest dark/bright components with their positions in metres, already in object coordinates for that view (back mirrors x; side views report z). When only part of the height is known (a building: wall height known, roof not), measure with `--height 1` and scale by a known width. LOOK at the crop and name each component (opening, panel, window, button). Write `spec/object.json`:
- dimensions of the body and every visible part (metres; Y up, front +Z, ground y=0, x from the centre), counts (facets, shelves, slats, screws), edge radii;
- palette sampled from the concept (median of each paint zone, not your words);
- `cameras`: `fov_deg` 18, `elevation_deg`, `views` azimuths, `image` [560, 1100], `fill` 0.955 (object fills 95.5% of the image height, like the crops), `target_y`; `palette.background` = the sheet background.

Put the owner's hard numbers (overall size, floor heights, counts, "a wooden back door") in a `constraints` block of the spec, separate from measured values: they always win over the sheet, and a builder who finds the sheet disagreeing (a floor seam drawn at 3.45 m when floors are 3 m) follows the constraint and logs it, instead of guessing which to trust. Treat the measured part as a draft: a contact shadow inside the silhouette shifts heights by a few cm, top surfaces add height, AI sheets disagree between views. Builders must log deviations they find (decisions log) instead of silently following a wrong number.
