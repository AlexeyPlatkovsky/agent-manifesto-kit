# Commands and acceptance

Contents: [Checking an export](#checking-an-export) · [What the scripts do not prove](#what-the-scripts-do-not-prove) ·
[Files of a build that can be repeated](#files-of-a-build-that-can-be-repeated) ·
[What counts as evidence](#what-counts-as-evidence)

## Checking an export

The project's own versions of these tools go first when an identical baseline is needed for comparison. `S` is the `scripts/`
folder of this skill, `B` the Blender executable (on macOS often `/Applications/Blender.app/Contents/MacOS/Blender`).

```bash
S=<this skill>/scripts; B=blender; OUT=<build folder>
"$B" -b --factory-startup --python-exit-code 1 --python "$S/audit_glb.py" -- \
  "$OUT/hero.glb" --cell 0.025 --height 1.8 --grounded --materials 1 --rest-only
"$B" -b --factory-startup --python-exit-code 1 --python "$S/render_model_views.py" -- \
  "$OUT/hero.glb" "$OUT/views"
"$B" -b --factory-startup --python-exit-code 1 --python "$S/render_glb_clips.py" -- \
  "$OUT/hero_anim.glb" "$OUT/clips" 5
python3 "$S/join_clip_frames.py" "$OUT/clips" "$OUT/clips.png"
```

**Audit.** Opens the GLB in an empty scene without its clips, puts the skeleton in rest, leaves out the display meshes of
bones, measures real world coordinates and compares defined and used materials with the JSON. `--cell` is the smallest allowed
lattice. `--materials` counts the material variants in use, including the implicit glTF material if there is one. Leave out
`--grounded` for an object whose origin is in the grip. `off_grid_meshes` names the parts to fix.

**Views.** Writes `front`, `left`, `back`, `iso`, `game` and `stats.json`. In profile a character that faces −Y looks to the
left. Fixed for comparison: an orthographic isometry at 30° elevation, 520 px/m in the large views, 120 px/m in `game.png`. The
frame is 1.15 × the height and grows for a wider figure; pixels per metre stay the same. For another game camera pass
`--game-ppm`, `--game-elevation` and `--game-azimuth`. `--height` normalises the scale for a comparison; measure the physical
height on the original export. `--yaw` turns a model that does not face −Y.

**Clips.** Imports at 30 fps, resets the pose before every clip and uses one scale for all. The camera follows the figure, so
travel and jumps are visible in the bounds of `clips.json` and not in the picture. A clip name that is no valid or unique file
name gets a safe one; `clips.json` keeps the original.

## What the scripts do not prove

A match with the lattice does not confirm a 5 cm step for the large masses, a cube shape for every element, free movement, or a
correct palette. Check those separately. Workbench, which renders the views, shades the palette darker than its real values:
judge form here and colour in the engine.

## Files of a build that can be repeated

They are described from an earlier project and do not come with this skill; make your own equivalents.

| File | Content |
|---|---|
| Brief and character sheet | The contract for lattice and camera, and the four projections. |
| `build.py` | The two-layer lattice. In the knight's build separate functions make boxes, rasterise, make slots, assign bone weights, form the helm and the cloth cells, export and capture. It holds the boxes, the stepped armour sections, the inner space of the shoulder, the atlas, the slots and both swords. |
| `boxes.json` | A manifest of the source boxes: slot, bone, layer, colour, minimum and maximum bounds in metres, half-open interval. Layer `mass` lies on coarse lines; `fitted` and `detail` may use the fine step; in `cloth` of this build all three sizes are 0.025 m. |
| Retarget script | FBX onto the target GLB by world rotations, names without prefix, scaled pelvis, export through NLA. Arguments: input GLB, output GLB, then pairs `name=path.fbx`. |
| Cloth script | Computes and writes the secondary movement of the three cape segments and the two tabard panels for the clips of this asset. For another model replace sizes, axes and names. |
| Validation scripts | Per-frame measurements; source boxes against exported accessors; raw bytes of the atlas; UV, weights, list of meshes, hierarchy, clips. Numbers and names belong to one brief. |
| Check of a local fix | Compares outer faces and UV of the protected part in two GLB files, and the sizes that were asked for. Set your own areas and measuring heights for another figure. |
| `rebuild.sh`, boards, report | Everything from source to measurements, white orthographic renders with equipment, concept against model, comparison of weapons, limits of the check. |

An earlier build of the knight shifted the lattice by half a cube in X and Y. Do not copy geometry from an old version before
checking its lattice.

## What counts as evidence

- **Size and lattice.** Before building check that sizes are positive and every bound is a multiple of the needed step, within a
  tolerance. After export check separately the lattice in world coordinates of the rest pose, height, centre, floor and applied
  scale. If axis-aligned boxes are required, check normals or face directions: a diagonal edge between lattice nodes passes a
  test of coordinates alone.
- **Local fix.** Keep the baseline. Compare one height and one axis in both versions, with the amount and the sign of the shift.
  To protect a form under another triangulation compare the sets of outer small faces by coordinate, normal, bone and UV. For a
  cape also check the width of an open face and all three sides of the source cube.
- **Export.** Export an explicit set of objects. Separate the clean figure in rest pose, the item and the animation test, if the
  brief needs that. After a fresh import compare slot names, the absence of weapons in the clean character, skin, parents,
  normalised weights and the number of influences. In the report tell apart source boxes, occupied cells, exported vertices,
  triangles, surfaces and materials.
- **Colour and engine.** Check the material indices in all primitives, metallic and roughness with the glTF defaults in mind
  (an absent factor means 1), the size of the embedded image, the base bytes of the palette, the rows of allowed tint and the
  nearest sampler. All three UV of a triangle must point at the centre of the required texel. Open the scene in the target version
  of the engine and check the shared material, the number of surfaces, UV, texture, filter, skeleton and the animation player (in
  Godot `AnimationPlayer`). A check in Blender or of the JSON does not replace the real import.
- **Look and movement.** Compare concept and model at one scale and one angle. Look at `game.png` without enlarging it. Check the
  margins of the frame with an item in the hand. A sheet of phases shows large defects; for movement measure the exported clip
  frame by frame. If the legs seem not to move because of a stale depsgraph in headless Blender, update it, take the evaluated
  object, and check the change of the foot position and the channels in the GLB independently.
- **Conclusion.** Say what is visible at the game camera, which details melt together, which clips and poses were checked, and where
  intersections remain or a check in the game is needed. Save a repeatable command, the results and the exact frame of a defect
  next to the build. A successful export alone does not show that the model is ready for the game.
