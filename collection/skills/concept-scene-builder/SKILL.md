---
name: concept-scene-builder
description: Build a game environment in Godot or Three.js (terrain, water, roads, vegetation, rocks, buildings, props, light; no units or vehicles) that matches a concept image or screenshot in style and layout, from a reusable asset kit and data-driven layout, grid or free-form. Blender is optional. Use when a game needs its environment rebuilt from an image. Not for a whole film set (blender-film-director), one object (blender-hero-prop) or only the look of an existing game (art-direction-pass).
---

# Concept Scene Builder

Builds a scene in the game's engine, Godot or Three.js, that matches a concept in style and layout, as something reusable:

1. a kit of parametric assets (engine code, and Blender scripts where Blender is used),
2. a layout format and a scene builder that turns layout data into a scene,
3. the golden scene: the concept's layout as data, used for comparison,
4. style documents in `docs/art/`, shared with `art-direction-pass`.

Units, characters and vehicles in the concept are not built; their positions may go into `spawn_hints`. Machines are made with
`blender-machine`, characters with `blender-model-from-sheet` or `blender-voxel-character`.

For a film (`blender-film-director` orders it) build only the parts, each as a GLB from Blender, and the layout JSON: no engine
scene, terrain, roads or water.

## Prerequisites

- Python 3 with Pillow and numpy (`python3 -m pip install Pillow numpy`).
- Godot 4, or Three.js with Node and Playwright. A real display and GPU for captures: headless Godot does not render.
- Optional: Blender 4.2 or later for single assets (trees, rocks, buildings): `blender` on PATH, the `BLENDER` variable, or
  the standard install location. Layout, light and captures never need it. Without it, build everything in the engine at
  lower fidelity and say so.
- Optional skills: `blender-hero-prop` (close-up objects), `art-direction-pass` (`compare.py`, capture harness, look
  pass). Fallbacks are named where they are used.
- `scripts/` of this skill, run by path from the project root.

## Arguments

Defaults in brackets.

- `scene` (required): concept images or screenshots, any camera. Without one, ask; do not invent the target.
- `kit`: sheets with individual assets, strongly preferred.
- `engine` [auto]: `godot` or `threejs`, detected from the project. Without a project ask; unattended, a minimal Godot 4 one.
- `space` [auto]: `hex`, `square`, or `free` (metres). In doubt `free`.
- `layout_fidelity` [close]: cell by cell or object by object as far as the camera allows; `style`: same composition and kit.
- `max_asset_iterations` [4] per asset.

Concepts are often generated. They decide style, palette, light, materials, proportions and layout intent, not geometry:
expect several vanishing points, inconsistent scale, and roads that ignore the grid. Turn each contradiction into an
explicit rule instead of copying or silently ignoring it.

## Recorded States

Record the state before the first change, after each finished asset family and after each scene iteration. With the
user's permission that is a commit (ask once at the start, never push, leave out changes this run did not make).
Otherwise, or when the tree holds the user's own changes, use this skill's `scripts/snapshot.sh` (run it with `sh` from the project root): `take` prints an id for
`docs/art/kit.md`, `restore <id>` returns to it and deletes files added since. `docs/art/` and Git-ignored files are not part of a snapshot.
Tree-wide `checkout`, `reset`, `clean` and `stash` would destroy the user's work.

## Phases

1. **Discover**: engine, renderer, color space, existing map format and `docs/art/`. Extend what exists. For an existing map
   format write an adapter from the layout JSON instead of replacing it.
2. **Style**: `docs/art/direction/00-global.md` and the 5 to 8 signature traits of this concept, ranked, each with technique,
   owner and check. [foundations.md](references/foundations.md)
3. **Kit and layout**: `docs/art/kit.json`, `docs/art/layout/<scene>.json`, the overlay image as evidence for placements, and the
   contradiction rules. Schemas, measuring and tools: [kit-and-layout.md](references/kit-and-layout.md). Show traits, kit list,
   overlay, scale references and rules to the user and wait for approval; unattended, note it and continue.
4. **Foundations**: scene builder, material presets, capture harness, then the camera match. Match the camera before any style
   work: with a wrong camera every comparison misleads. [foundations.md](references/foundations.md)
5. **Kit**: for `build: asset` entries one pilot object accepted by the user first, its remarks written to
   `docs/art/style/<scene>_style.md`, then the others in parallel. Everything else follows the dependency order. Order, loop and recipes: [assets.md](references/assets.md), and the asset's section in
   [field-lessons.md](references/field-lessons.md) before its first iteration.
6. **Golden scene**: assemble from data, fix layout first, then proportions, then style; then the look pass.
   [assembly-and-look.md](references/assembly-and-look.md)
7. **Deliver**: `kit.md`, the layout README and `scene-final.md`, as listed in the same file.

If captures are impossible (no display or GPU), deliver phases 1 to 3, report the blocker and do not build the kit blind.

## Rules That Hold Everywhere

- **Defect pass before every report.** The wide view hides absurd details, so check each changed asset close up, from at least three
  sides, for function, counts, contact, patterns and materials: [defect-pass.md](references/defect-pass.md). Report what
  was checked and what stays unfixed.
- **Everything comes from data and scripts**: no hand-placed objects, no manual Blender step, deterministic seeds.
- **No distortion for a pixel match** of camera, grid or object scale. Grid layouts stay on a regular grid.
- **Lighting does not repair a weak asset.** Global light, shadow and post are tuned once, on the assembled scene.
- **A user's correction of the concept is a rule** in `layout.notes`, so that no later pass reverts it.
- **Performance**: instancing for scatter and tiles, shared materials. Find costs by switching features off one at a time, never
  while something else uses the GPU; a budget check fails instead of decimating to a cap.
- The scene is interactive by default (zoom, orbit); it animates at runtime and is frozen in captures.
- A match is claimed only from a render you looked at.

## Output

The run command and controls, the concept and result side by side, the state of each signature trait, remaining differences
with their cause, the defect checks made, frame time, and where kit, layout and style files are.
