# Style deconstruction, scene builder and engine notes

## Style deconstruction

Write or extend `docs/art/direction/00-global.md` (the `art-direction-pass` format: mood and its 5 traits, palette hex + value + screen share, value structure, lighting, atmosphere, post, camera, global material rules, readability, Uncertain).

Then add a section **Signature traits**: the 5–8 traits that make this concept recognisable, ranked by impact. Each trait gets: description, technique, owner (asset / shader / lighting / post / camera), verification. Derive them from THIS concept; the table below is only an example (a tabletop-diorama concept):

| Trait | Technique | Owner |
|---|---|---|
| Miniature look | shallow depth of field / tilt-shift focused on board centre | post + camera |
| Tiles as physical objects | hex prism, beveled top edge, earth/cork side band ~8–10% of width | asset |
| Flocked grass | high-frequency noise albedo + instanced tufts, olive→straw variation | shader + scatter |
| Foam-clump trees | trunk + clusters of displaced blobs, conifers as stacked noisy cones | Blender |
| Resin water | glossy, translucent, visible bed | shader |
| Soft studio light | large soft key, soft shadows, dark table backdrop | lighting |

Every signature trait must be implemented and verified before the scene counts as done.

## Scene builder, presets, captures, camera match

1. **Scene builder** — reads layout JSON + kit.json and builds the scene: tiles or a terrain mesh, surface regions, paths, objects, scatter, backdrop. No hand-placed objects: everything comes from data, so the same code builds any future map or level.
   - Godot: `SceneBuilder` node with an `@tool` script (rebuild in editor and at runtime).
   - Three.js: `buildScene(layout, kit)` module returning a `Group`.
   - Instancing for repeated meshes (MultiMeshInstance3D / InstancedMesh), shared materials, deterministic seeds.
2. **Material presets library** — one preset per material in kit.json (`res://art/materials/<category>/` in Godot, a `materials.ts/json` registry in Three.js).
3. **Capture harness** — reuse the one from `art-direction-pass` if present (same `tools/visual/`). Otherwise build one: named camera presets in `tools/visual/presets.json`, a fixed RNG seed applied before generation, paused animation and particles, settle frames before each capture, a PNG plus frame time per preset, and two identical runs (mean abs diff < 1/255) before relying on it. Presets:
   - `concept_view` — camera matched to the scene concept,
   - `kit_<id>` — each asset alone on a neutral background in the kit sheet's angle,
   - `gameplay_wide` — the real gameplay camera, if the game has one.
4. **Camera match** — render `concept_view` with debug cell outlines (or the measurement grid for free-form), overlay it on the concept with `blend.py`, adjust position/pitch/FOV until the grids coincide. Do this before any style work: a wrong camera makes every comparison misleading.

## Engine notes

**Godot 4**: MultiMeshInstance3D for grass/scatter/forests; a heightmap ArrayMesh built from the layout for free-form terrain (or the terrain plugin the project already uses); GLB import with materials replaced by presets; if the concept has a miniature look, tilt-shift via CameraAttributesPractical DOF (near/far blur around the board centre) or a screen-space shader blurring by vertical distance from a focus band; StandardMaterial3D with transparency + refraction or a custom shader for water; `--headless` does not render.

**Three.js**: InstancedMesh for scatter; PlaneGeometry displaced from a heightmap for free-form terrain; GLTFLoader; MeshPhysicalMaterial (transmission, roughness, ior) for water; miniature tilt-shift as a custom ShaderPass (vertical gradient blur) or BokehPass; capture via Playwright headed with `preserveDrawingBuffer: true`. Keep one `three` version for the whole build: every release shifts the light, and 0.188 removed `GTAOPass`, `SSAOPass`, `SAOPass`, `Refractor` and `Water2` (ambient occlusion there needs `WebGPURenderer` with `GTAONode`).
