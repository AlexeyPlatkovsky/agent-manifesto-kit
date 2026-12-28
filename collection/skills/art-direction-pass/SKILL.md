---
name: art-direction-pass
description: Iteratively bring an existing game's visuals closer to its concept art and codify the result as per-category art guidelines, presets and capture/compare scripts. Use for "match the concept", "improve the look/vibe" and art direction passes on a playable game. Not for building an environment (concept-scene-builder) or an object (blender-hero-prop) from a concept, nor for a page that only compares variants (compare-page).
---

# Art Direction Pass

Brings the picture of an existing, playable game to its concept art: mood, palette, light, shape language. The result is
also a set of guidelines, presets and tools, so that the next asset follows the same rules. Gameplay, balance, systems and
collisions stay as they are.

## Prerequisites

- A runnable game with a real display and GPU for captures. Godot 4 and Three.js have templates; other engines need an
  equivalent capture tool.
- Python 3 with Pillow and numpy (`python3 -m pip install Pillow numpy`).
- A fresh reviewer that sees only images: a subagent, or a separate session.
- `assets/` and `scripts/` of this skill, run by path from the project root.

## Arguments

Defaults in brackets.

- `scope` [global,environment]: `global`, `terrain`, `architecture`, `props`, `vegetation`, `characters`, `vfx`, `all`.
  `environment` is terrain, architecture, props and vegetation. Assets outside the scope are not changed, only kept readable.
- `mode` [full]: `audit` (phases 1 to 3, changes nothing in the game's look), `full`, `codify` (phase 5 only, from the current state;
  without `docs/art/direction/` run phases 1 to 3 first).
- `concepts` [docs/art/reference/]: concept images, optionally in subfolders per category. Without any, ask; unattended, stop after
  discovery. The target is never derived from the game itself.
- `min_iterations` [5], `max_iterations` [12].

If scope or location is ambiguous and nobody answers, write the reading you took at the top of the iteration log and continue.

## Recorded States

The pass needs a baseline, a state per kept iteration, and exact reverts. With the user's permission these are commits (ask
once before iterating, never push, leave out changes this pass did not make) and a baseline tag `visual-baseline-<date>`.
Otherwise, or when the tree holds the user's own changes, use this skill's `scripts/snapshot.sh` (run it with `sh` from the project root) and keep the ids in
`docs/art/iterations/log.md`:

- `take` before the first change and after each kept iteration;
- `diff <last kept> <new> > docs/art/iterations/<NN>/change.patch` for a kept iteration;
- `restore <last kept>` for a rejected one; it also deletes files the iteration added.

`docs/art/` and Git-ignored files are not part of a snapshot, so the log and captures survive. Tree-wide `checkout`, `reset`, `clean` and `stash`
would destroy the user's work.

## Phases

1. **Discover**: engine, renderer, color space, target platform and frame rate, gameplay camera, how to run, tests, existing
   `docs/art/` (extend it, append to its `CHANGELOG.md`), and the categories that exist in this game. Record the baseline.
2. **Capture harness** before any visual change: named presets including the real gameplay camera, fixed seed and time, frame time per
   preset, two identical runs. [capture-and-tools.md](references/capture-and-tools.md)
3. **Direction**: read concepts and game separately, write `docs/art/direction/` with numbers and a prioritized gap report.
   [direction-docs.md](references/direction-docs.md). Show `00-global.md` and the top 10 gaps and wait for approval, because a
   wrong reading of the concept spoils every iteration; unattended, note it and continue. `audit` ends here.
4. **Iterate**: one group of changes at a time, global before local: color management and exposure, light and shadows, atmosphere,
   palette and values, shared materials, composition, geometry, details. A fresh blind reviewer compares A and B; keep a change only when it
   is preferred on `gameplay_wide` and on most presets. [iterate-and-codify.md](references/iterate-and-codify.md)
5. **Codify**: one graphics profile, a preset library, direction files with the numbers that shipped, a checklist per category.
   The refactor must not change the picture. Same reference.
6. **Final review**: `docs/art/iterations/final.md`. Same reference.

Without reproducible captures or without a fresh reviewer, deliver the `audit` outputs and name the blocker: iterating without
them is guessing.

## Rules That Hold Everywhere

- Work in the existing stack; Pillow and numpy are the only additions.
- Measure frame time per preset in each iteration and explain a cost above 10 %.
- The gameplay camera is not distorted for a better match.
- Each effect answers a named discrepancy. Bloom, saturation, vignette or fog do not hide weak models or materials.
- If a change breaks the game or its tests, fix it within the iteration or restore the last kept state.
- An improvement is claimed only from an updated render.

## Output

- `audit`: the harness in `tools/visual/`, baseline captures with `perf.json`, the log, direction files for the scope, the gap report.
  Report the top 10 gaps. Without captures, mark the "Current" column as read from code and unverified.
- `full`: also the iterations, profile and presets, and `final.md`. Report the reviewer scores over time, frame time before and after,
  and remaining discrepancies.
- `codify`: profile, presets and updated direction files, and whether the picture was verified as unchanged.
