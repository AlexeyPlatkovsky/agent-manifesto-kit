# Game mesh: unwrap, LODs, collision, export check

Read when the review loop has accepted the shape, before unwrapping, or before exporting to an engine. The numbers come from a 6 m biped walker (94 shell parts,
39 bones, one 4096 texture set) checked in Godot 4.8; take them as orientation, not as limits.

## Order

This phase follows the review loop, which judges shape and material presets. Afterwards show the reviewer the baked close-ups
once more, for the material read only.

Everything here is derived from the finished shell of all zones. A part added later repeats unwrap, bakes, LODs and collision bodies, so
settle hatches, ladders, hoists, folding gear and weapon options before this phase, and keep the chain in one script that
rebuilds it from the shell.

## Unwrap and textures

- Delete faces that no pose shows (interiors, joint faces) before unwrapping. Test visibility in the extreme poses, not only
  at rest: an open hatch or a raised leg shows faces the rest pose hides.
- Mirrored and repeated parts share texture space, except parts with numbers, text or one-sided wear.
- Set one texel density for the machine and raise it only where the camera comes close. Leave padding for the smallest mip in use.
- Bake occlusion with joints in a middle pose, or moving parts carry the shadow of the rest pose with them.

## LODs

Two ways, chosen per unit and noted in `units.md`:

- **Generated** from kit scripts with `--detail 0|1|2`: the default. Bevels stay exact.
- **Reduced** from the finished LOD0, when parts are not kit parts or a second set of scripts costs more than it returns. Drop small
  solids first, then collapse edges with an error limit in metres per level and keep part borders, UV borders and hard edges.
  The limit is about one pixel at the switch distance: `distance * 2 * tan(fov / 2) / screen height`. Accept a level by
  measurement: deviation from LOD0 (nearest-surface distance, both ways) within the limit, no flipped faces, and a side-by-side
  frame at that distance. The walker went 43.6 → 20.5 → 7.9 → 4.9 thousand triangles with limits of 0.020, 0.065 and 0.150 m
  and switches at 25, 60 and 140 m.
  A blind decimate modifier is not this: it eats bevels and tears borders.
  Approved generated-mesh pieces are reduced only with the user's word (`generated-mesh.md`).

## One mesh or many

Separate parts stay the source, and they are the export when parts must come off, swap or take damage. When the game needs none of
that, the export may join each LOD into one skinned mesh, because 94 objects are 94 draw calls. Weight every vertex to exactly
one bone with weight 1, so that plates stay rigid, and store the part number as a face attribute with the list of names beside it.
When only some parts come off, join within each piece that stays whole. Record the choice in `contract.json` and say it in the
report: damage tooling can address only the pieces that were left separate.

## Collision bodies

Convex bodies per bone, named by the engine's convention, in their own file (`validate.py` counts every mesh in the unit file): 46 bodies of at most 32 corners
covered the walker. Do not use the render mesh, and check that the bodies follow the bones in an extreme pose.

## Export check

- Read the exported file back and compare bone positions with Blender in several poses, by number (the walker: 0.004 mm in Godot).
  A picture does not show a drift of millimetres.
- Godot's import optimizer drops keys: feet drifted up to 12 mm on long clips until it was switched off for the
  AnimationPlayer node in the import settings.
- Check bone, triangle and material counts, socket positions, and that no helper bone or widget mesh was exported.
