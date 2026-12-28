# Capture harness, tools and engine notes

## Capture harness

Visual work without reproducible screenshots is guessing. Build or reuse a capture tool before any visual change.

Requirements:
- Named camera presets in `tools/visual/presets.json`: at least `gameplay_wide` (the real gameplay camera), one `gameplay_<area>` per distinct biome/area, and one close-up per in-scope category. Close-ups never replace gameplay-distance checks.
- Deterministic: fixed RNG seed applied before level generation, paused animations/particles, fixed time of day/weather.
- Settle frames before capture (shadows, TAA, GI, auto-exposure).
- Output to `docs/art/iterations/<NN>/<preset>.png` (`00` is the baseline) plus `perf.json` (average GPU and CPU render time per preset, measured with vsync off).
- Verify: two consecutive runs of the same build produce identical (or near-identical, mean abs diff < 1/255) images. Fix nondeterminism before iterating.

Prefer a capture method already described in the project's instructions; otherwise use the templates below.

## Templates and scripts

Copy `assets/` templates into `tools/visual/` and adapt them to the project. Invoke the `scripts/` tools by path from the project root, so relative outputs land in the project.

- `assets/presets.json` — scene, seed, settle frames and camera presets (`name`, `pos`, `target`, `fov`; `ortho: true` with `size` for orthographic cameras).
- `assets/visual_capture.gd` — Godot 4 autoload `VisualCapture`. Run:
  `godot --path . --resolution 1920x1080 -- --visual-capture=res://tools/visual/presets.json --visual-out=/abs/path/docs/art/iterations/01`.
  If the game's camera controller fights `make_current()`, disable it for capture. If particles keep moving while paused, set their `speed_scale` to 0 during capture.
- `scripts/compare.py` — `compare.py sheet REF BEFORE [AFTER] -o sheet.png`; `compare.py blind BEFORE AFTER -o <tmp>/<NN>/<preset> --mapping docs/art/iterations/<NN>/blind/<preset>.mapping.json` writes `A.png`/`B.png` and refuses a mapping inside the reviewer folder.
- `scripts/metrics.py` — `metrics.py IMG [IMG...] -o metrics.json`: luminance percentiles (p5/p50/p95), mean saturation and a 6-color palette with screen shares. Compare reference vs current: large gaps point to tone mapping/exposure (luminance), grading (saturation) or materials/lighting color (palette).

Tests of the tools themselves: `python3 -B -m unittest discover -s .claude/skills/art-direction-pass/scripts` (skipped without Pillow and numpy).

## Engine notes

**Godot 4**
- `--headless` does not render. Capture with a real display/GPU.
- Look levers: WorldEnvironment (tonemap: Filmic/ACES/AgX where available, exposure, white; SSAO, SSIL, SDFGI or baked lightmaps/VoxelGI; volumetric fog, depth/height fog; glow; adjustments + color correction LUT), DirectionalLight3D (angle, color, energy, shadow blur, PSSM splits, bias), ReflectionProbe, decals, StandardMaterial3D roughness/metallic/normal.
- Check the renderer (Forward+/Mobile/Compatibility): many effects only exist in Forward+.

**Three.js**
- Capture via Playwright in headed mode; renderer with `preserveDrawingBuffer: true`, then `canvas.toDataURL()`.
- Look levers: `outputColorSpace`, `toneMapping` (ACES/AgX/Neutral) + `toneMappingExposure`, PMREM environment, shadow map type and radius, postprocessing (SSAO/GTAO, bloom, color grading), fog/FogExp2.
- Do not upgrade `three` during the pass: a release changes the picture by itself. 0.188 removed `GTAOPass`, `SSAOPass` and `SAOPass` (use `GTAONode` or `SSAONode` with `WebGPURenderer`), weakened ambient occlusion, and made ambient and hemisphere lights reflect on standard materials.
