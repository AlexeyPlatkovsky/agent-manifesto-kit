---
name: blender-voxel-character
description: "Build or revise a voxel-styled game character or its swappable gear from a reference, as rigid parts on a cube grid scripted in headless Blender: cube size, silhouette, armour, rig, clips, GLB check for Godot or another engine. Also for «воксельный персонаж», «собери персонажа из кубов». Not for smooth low-poly sheets (blender-model-from-sheet), mechs (blender-machine), finding clips (mixamo, free-animations) or retargeting alone (blender-mocap-retarget)."
---

# Voxel Character Builder

A character of cubes for a game: closed boxes on one integer lattice, one mesh per item that can be taken off, one matte
palette material, rigid weights, exported as GLB and checked in the exported file and at the game camera. It is a mesh in
a voxel style, not a voxel volume.

## Prerequisites

- [Blender](https://www.blender.org/download/), headless; `blender --version`. The scripts are tested with 5.2 LTS and 5.3.
- Python 3 with [Pillow](https://pillow.readthedocs.io/) for the clip sheet only: `python3 -m pip install Pillow`, verify
  with `python3 -c "import PIL"`.
- The target engine for the final import check, if it is installed.
- `scripts/` of this skill, run by path. It needs no other skill.

## Before building

Start from the brief, the character sheet and the last accepted version. Write down:

- the height, and which point is its top (helm, crest, hair);
- axes, the grid centre, the level of the soles;
- the cube size of the world and the lattice of the character;
- the size of the character on the game camera, in pixels per metre.

For a local fix, measure the sections of the current model first, and list the areas the user wants unchanged.

The current brief decides sizes, slots, materials and clips. The references use one worked example, an armoured knight 1.80 m
tall in a world of 5 cm cubes; its numbers are a guide for a similar project, not a rule.

## Procedure

1. **Read the silhouette.** In front, profile, back and three-quarter views compare the width of head, shoulders, pelvis,
   shins and feet, the height of the joints, the depth of the cuirass and the gap behind the cape. The proportions of a
   stylised reference win over average anatomy.
2. **Set one integer lattice.** Store box bounds in cells and convert to metres only when the mesh is made. In a world of
   5 cm cubes a base of 2.5 cm works well: large masses on every second line, the fine step only for details that read at
   the game camera. Read [references/modeling.md](references/modeling.md) before the first box, and for any change of
   armour, hands, emblem, cape, weapon, palette or materials.
3. **Build an editable figure.** Merge geometry per removable item. Keep the ends closed where parts move independently.
   Separate the inner joints from the outer armour, then assign weights. Gear on a palette shares one material and picks
   its colour through UV.
4. **Check movement, if the task includes it.** Judge the shoulder in the neutral stance with the pauldron hidden. Then
   check an arm swing, a step, a strike across the body and a deep crouch on the clips the task needs. Correct cape and
   skirt only for a defect you have seen. Read [references/rig-motion.md](references/rig-motion.md) before placing joints,
   moving clips onto the rig or animating cloth.
5. **Check the delivered file, not the scene.** Open the export in an empty scene, measure lattice and bounds, compare
   slots, materials and clips. Compare with the reference through the same orthographic camera, then look at the model at
   the native pixel count of the game. After a limited fix compare the protected area before and after. Read
   [references/checks.md](references/checks.md) for the commands, their limits and the acceptance criteria.

For one item do only the steps that concern it.

## Scripts

Blender scripts run as `blender -b --factory-startup --python-exit-code 1 --python <script> -- <arguments>`. They only read
the GLB and exit with an error for a missing or broken file.

| Script | Result |
| --- | --- |
| `audit_glb.py <in.glb> --cell 0.025 [--height 1.8] [--grounded] [--materials 1] [--rest-only]` | JSON: lattice error, bounds, meshes, triangles, materials, clips; exit 1 when a requested condition fails |
| `render_model_views.py <in.glb> <out_dir> [--yaw] [--height] [--game-ppm 120] [--game-elevation 30] [--game-azimuth -45]` | `front`, `left`, `back`, `iso`, `game` PNG and `stats.json`, clips left out |
| `render_glb_clips.py <in.glb> <out_dir> [5]` | that many frames of every clip and `clips.json` with times and bounds |
| `join_clip_frames.py <frames_dir> <out.png>` (plain `python3`) | one sheet, a row per clip |

## Neighbours

- A sheet with smooth or faceted low-poly forms: `blender-model-from-sheet`. Mechs, vehicles, turrets: `blender-machine`.
- Clips: `free-animations` chooses a source, `mixamo` rigs and downloads.
- Moving a clip onto the finished rig: `blender-mocap-retarget` has the scripts and motion checks.

If one of them is missing, name it with `agentkit sync <skill>` (CLI of the npm package `agent-manifesto-kit`). Only when the
user declines, ask for FBX or GLB files, or write a project script by the method in `references/rig-motion.md`.

## Boundaries

- Third-party clips stay where their licence allows. Raw Mixamo files, and test GLBs that contain them, do not go into a
  public repository.
- Do not change proportions, slots or colours outside the request. If a requested number and the requested look disagree,
  name both measurements and the one you followed.

## Output

Save in the folder the task names: the generator, the editable `.blend`, the needed exports and the results of the checks,
with the command that repeats them. Report the audit numbers, what reads and what melts together at the game camera, the
clips and poses that were checked, the remaining intersections, and what still needs a check in the engine.
