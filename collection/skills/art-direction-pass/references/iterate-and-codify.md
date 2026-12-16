# Iterate, review and codify

Contents: Priority order · Loop · Blind reviewer · Rules for effects · Codify · Final review

## Priority order

Work top-down. Global, scene-wide fixes before per-asset fixes.

1. Color management, tone mapping, exposure
2. Key light, fill/ambient, shadows
3. Atmosphere and depth: fog, aerial perspective, sky, grading
4. Global palette and value structure
5. Shared material presets per category
6. Composition and environment design (set dressing, clustering, negative space)
7. Geometry: silhouettes and proportions, only where they clearly contradict the concept
8. Secondary detail and polish

## Loop

Each iteration:
1. Capture all presets.
2. Build comparison sheets with `compare.py sheet` and metrics with `metrics.py`.
3. Diagnose the 3–5 biggest remaining discrepancies; separate root causes from symptoms.
4. Change ONE group (lighting, or materials, or atmosphere…). For uncertain parameters, try 2–3 clearly different variants instead of tiny nudges.
5. Capture again and run the blind reviewer on every preset.
6. Keep or revert based on the evidence. Never build on a degraded result.
7. Record a kept iteration as `art(<NN>): <what changed> — reviewer <old>→<new>` (commit message, or the saved diff's heading). Append to `docs/art/iterations/log.md`: discrepancies addressed, changes, parameters, reviewer scores, remaining issues, frame time delta.

An iteration's gain is mean(after) − mean(before) over all criteria and presets, scored in the same review; a reverted iteration counts as 0. Stop after at least `min_iterations` when two consecutive iterations each gain < 0.5, or at `max_iterations`.

Never claim an improvement without an updated render. If capture fails, say so; do not pretend to verify.

## Blind reviewer

Every iteration, spawn a FRESH reviewer (subagent or separate session). For each preset, run `compare.py blind` into a temporary directory outside the project (`-o <tmp>/<NN>/<preset>`) with the mapping kept in the project (`--mapping docs/art/iterations/<NN>/blind/<preset>.mapping.json`). Each preset is shuffled separately, so A and B mean different things per preset. Copy the concept images for the in-scope categories (and the global ones) into `<tmp>/<NN>/concepts/`. Give the reviewer only absolute paths inside `<tmp>/<NN>/`, tell it to open only the listed files and never list directories or read anything else, and run it without project access where the tool allows. It never sees code, diffs, the log, the mappings or the project's capture folders.

To compare 2–3 variants of one change, review each variant against the last kept state and keep the one with the best gain among those the reviewer prefers.

For each preset it must:
1. Choose which of A/B is closer to the concept in overall mood and style, and why.
2. Score both 1–5 on: mood, lighting, palette, value/contrast, atmosphere/depth, materials, cohesion, focal readability. Add category-specific criteria for in-scope categories.
3. List the top 3 remaining discrepancies.

Keep a change only if the reviewer prefers it on `gameplay_wide` and on a majority of all presets. Metrics are supporting evidence; the reviewer and gameplay readability decide.

## Rules for effects

Every new effect needs: the discrepancy it addresses, why this technique, its parameters, its cost, how it was verified. No universal bloom, saturation boosts, vignette or fog used to hide weak models or materials. No uncontrolled procedural noise, random decoration, arbitrary lights or excessive particles. Do not raise polygon counts without a visible benefit.

## Codify

The result must survive the next asset. Turn what worked into data and rules.

- **Graphics profile**: one central place for all look parameters (Godot: a `GraphicsProfile` Resource `.tres` applied by a script to WorldEnvironment, lights and post; Three.js: a single `graphics-profile.json/ts`). No magic numbers scattered through the code.
- **Material presets library**: one file per preset, grouped by category (Godot: `res://art/materials/<category>/<preset>.tres`). Assets reference presets instead of ad-hoc materials.
- **Direction docs**: update every category file with the final numbers that actually shipped (light angles, hex values, roughness ranges, budgets). Mark what was verified vs still uncertain.
- **Asset checklist**: a short checklist per category at the end of each file, for whoever (human or agent) makes the next asset.
- Optional **asset lint** script: flags meshes using non-preset materials, wrong scale, triangle budget overruns, texel density outliers.

Codify refactors must not change the image: capture every preset before and after with the capture harness and require a mean abs diff < 1/255. If captures are impossible, say the refactor is visually unverified.

In `codify` mode, do only this phase from the current state.

## Final review

Write `docs/art/iterations/final.md`: before/after sheets for every preset, top improvements, remaining discrepancies and why they were not resolved, next highest-impact steps, frame time before/after, confirmation that the game still runs and existing tests pass. Do not declare the target achieved unless the screenshots support it.
