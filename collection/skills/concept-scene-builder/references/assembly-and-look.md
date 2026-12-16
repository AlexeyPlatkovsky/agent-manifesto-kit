# Golden scene, look pass and delivery

## Assemble the golden scene

Assemble only after the pilot is accepted and the conveyor objects have passed their reviews; the final light/shadow/post pass (below) happens on the assembled scene, never per object.

1. Build the concept layout with the scene builder.
2. Capture `concept_view`; make a side-by-side sheet and a 50% blend with the concept.
3. Fix LAYOUT errors first (wrong cell types or regions, heights, path routes, missing or misplaced objects), then proportions of assets in context, only then style.
4. Check every signature trait; list any that is not yet present.
5. Run the defect pass (`defect-pass.md`) on the assembled scene with close orbit views of each area (assets in context reveal new problems: overlaps, scale, placement on tiles).

## Look and light

Run `art-direction-pass` with `scope=global,environment`, the scene concept as reference and `concept_view` as the main preset (plus `gameplay_wide` if it exists). If that skill is not available, follow the same loop: one parameter group per iteration, a fresh blind A/B reviewer, keep or revert as in Recorded States (`SKILL.md`), 5–12 iterations. Keep the review blind: shuffle before/after into A and B per preset, copy them with the concept into a temporary folder outside the project, keep the mapping in the project, and give the reviewer only the paths of those files.

Lighting and post tuning happen there, not inside asset building. Do not compensate for a weak asset with lighting.
- Faces turned away from the key go near-black: add a shadowless low fill light from the mirrored side and re-check the median.
- Depth of field is relative to the focus distance, weak, toggleable, and keeps gameplay objects out of the blur.
- Once the user starts asking for "a bit less of X", build a live tweak panel generated from the shader uniforms.

## Deliver

- `docs/art/kit.md` — every asset: status, how to regenerate it, remaining gaps.
- `docs/art/layout/README.md` — how to author a new map or level in the layout format and build it.
- `docs/art/scene-final.md` — concept vs golden scene sheet and blend, signature-trait checklist, remaining discrepancies and why, performance (draw calls, instance counts, frame time on `concept_view`).
- One commit per finished asset family and per scene iteration (or a `kit.md` record each, see Recorded States in `SKILL.md`).
