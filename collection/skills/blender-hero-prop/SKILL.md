---
name: blender-hero-prop
description: "Build ONE prop (street furniture, vending machine, building part) from concept art or its asset sheet to the highest surface fidelity, in Blender and/or Three.js, in the style of its scene. Use when a single object must look like its concept art or a scene is built object by object. Not for characters or matching a sheet by outline (blender-model-from-sheet), mechs and vehicles (blender-machine), whole scenes (concept-scene-builder) or photoreal subjects from photos (blender-realistic-model)."
---

# Blender Hero Prop

Turns a concept of one object into an asset that a person comparing them accepts as the same thing, and that fits its
scene. It works in Blender, in Three.js without Blender (`engines: threejs`), or in both. Geometry written by eye stops
improving early. What moved the result in real runs:

1. measuring the concept instead of guessing;
2. one written, numeric description of the target, shared by builder and reviewer;
3. a reviewer who sees only the reference, the render, the description and its own previous review;
4. the owner's remarks kept once in a scene style file.

Surface wear (chips, drips, edge wear) is the hardest layer and the usual ceiling: plan an owner checkpoint for it.

Other subjects belong to other skills: characters and creatures to `blender-model-from-sheet`, mechs, vehicles, aircraft and
turrets to `blender-machine`, a whole environment to `concept-scene-builder`, a photoreal copy of a real thing from photos to
`blender-realistic-model`, the light and post of a finished game to `art-direction-pass`. If the one you need is not
installed, name it to the user; the measuring, rubric and review below still work for a rigid subject, not for a body that bends.

## Prerequisites

- Python 3 with Pillow, numpy and scipy (`python3 -m pip install Pillow numpy scipy`).
- Blender 4.2 or later (tested on 5.2.1 and 5.3.1) for the Blender pipeline and baking: `blender` on PATH, the `BLENDER`
  variable, or the standard install location.
- Three.js pipeline: Node 20.19+ or 22.12+, `npm install three@0.187.0 vite playwright` in the workspace or a parent folder,
  `npx playwright install chromium`. Keep that `three` version: 0.188 removed the `GTAOPass` the studio uses, and each release
  shifts the light a little.
- Optional: the Codex CLI with image input, for the independent reviewer and generated sheets and textures; Godot 4 for
  engine transfer (renders only with a display and GPU).
- `scripts/`, `references/` and `assets/templates/` of this skill. Run `scripts/init_workspace.sh` by its path; everything else
  runs from the workspace it creates.

## Inputs

Defaults in brackets.

- `concept`: an asset sheet with several views on a plain background. From a scene image or crop, generate the sheet first.
  Without any image, ask: the target is not invented.
- `height_m`: the real height (door 2.0–2.1 m, post box about 1.35 m, vending machine about 1.8 m). If nothing fixes it, ask;
  unattended, state the assumption in `spec/object.json` (`_note`) and in the report.
- `engines` [blender]: `blender`, `threejs` or both. Other engines get the Blender result as a baked GLB.
- `scene_style`: `style/<scene>_style.md`. When it is missing, this is the scene's pilot object, and the owner checkpoint creates it.
- `style_library`: code of approved objects of the scene; otherwise `references/examples/`.
- `max_review_rounds` [3], `target_score` [8.5].

## Phases

1. **Reference and spec.** Workspace, sheet, cut views, then `spec/object.json` measured from pixels. The owner's hard numbers go
   into its `constraints` and win over the sheet. [reference-and-spec.md](references/reference-and-spec.md)
2. **Wear description and rubric**, once, before building. Calibrate the masks and look at their overlay; a mask that was not
   overlaid is not evidence. [wear-description.md](references/wear-description.md); read
   [field-lessons.md](references/field-lessons.md) first.
3. **Build** against the frozen studio. One fresh builder per engine with a filled `assets/templates/agent_brief.md`, or build a
   small object yourself. [build-and-transfer.md](references/build-and-transfer.md), and
   [wear-language.md](references/wear-language.md) before any wear code.
4. **Review** with `tools/codex_review.sh <pipeline> <round>`, stop at the target score or the round limit, then one review of
   the final renders. [review.md](references/review.md)
5. **Owner checkpoint** for a pilot object and for wear below target: concept and result per view, close-ups, a line-up with
   approved objects. General remarks become numbered rules in the style file. Same reference.
6. **Engine transfer**, when asked: bake, export, calibrate with light and exposure rather than material color.
   [build-and-transfer.md](references/build-and-transfer.md)

`references/examples/` holds complete implementations from the pilot scene (post box, vending machine). The files are large:
read the functions you need.

## Rules That Hold Everywhere

- All objects of a scene share the studio. Do not tune its light to hide a material problem.
- No sharp edges, no parts that intersect or float; counts and proportions from the spec.
- Wear comes from the procedural layer tied to geometry. Clean baked chips and stains out of generated textures.
- Deviations from spec or description go into `reviews/<pipeline>_decisions.md`, which the reviewer reads.
- The builder does not review itself. Without Codex use a fresh subagent with the same inputs; without either, review in a
  separate pass and say that the review was not independent.
- Without renders (no Blender, browser or GPU) deliver reference, spec, description and rubric, and report the blocker.
- The skill makes no commits. If the project wants the files committed, ask, and commit only files this run created.

## Output

- `out/<pipeline>/<view>.png`, a sheet `concept | result` per view, close-ups of key parts, the line-up.
- `reports/<pipeline>.md`: changes and scores per round, the final table per criterion, deviations, time, what got in the way.
- For the owner: scores, what matches and what does not, and remarks proposed for the style file. Claim a match only from renders
  you looked at, and finished wear only from a close-up.
