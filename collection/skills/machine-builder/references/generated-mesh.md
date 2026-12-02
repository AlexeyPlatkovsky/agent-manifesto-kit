# Generated-mesh route: kept pieces (`geometry: generated_mesh`, `solids+generated_mesh`)

The user approved an image-to-3D mesh as the form reference. That approval covers the form itself, so the approved pieces go into the model as the generator made them. The script removes what is superfluous and closes what is open. It does not redraw, smooth, straighten or rebuild a piece "after the mesh": a builder that does so drifts from the form in steps too small for a reviewer to name (see `field-lessons.md`).

## What the script may do to a kept piece

| By default | Only on the user's word for that zone |
|---|---|
| Scale to the project's metres, contact parts on the ground, origin on the main rotation axis | Mirror one half onto the other |
| Assign the piece to a rigid node and a material slot; pivot at the joint centre | Smooth, re-bevel or straighten the geometry |
| Cut where a piece spans a joint or crosses into a neighbouring zone | Reduce triangles |
| Remove what is hidden inside neighbours | Rebuild the zone as solids or from kit parts |
| Cap open edges | Change a dimension or a proportion |
| Shading by angle or flat, baked occlusion, materials by the project's contract | Make paired parts and fasteners identical |
| | Cut seams or grooves into it |

- Ask for anything in the right column with a "mesh | model" sheet of that zone: the source piece and the proposed result side by side from one camera, with the fidelity line below. One sheet per zone lets the user decide in one answer. The proposal is built as a variant and enters the model only after that answer.
- A count over the triangle budget is reported with the options; it is not a reason to decimate. Decimation makes discs uneven, and closing openings automatically leaves slits.
- A change the user orders (a smaller foot, a hole in a shroud) is applied to that piece only and listed in the unit brief, section 2, with its consequences: what else had to move so that parts still meet.
- Apply a transform to a piece along the piece's own axes. Squeezing a shroud along the axis of the fan inside it, instead of along its own normal, skews it. Print the piece's extents along its own axes before and after.

## Fidelity: has the form stayed

`scripts/mesh_fidelity.py` is a small library for Blender's Python. The build script calls it per zone, in one frame: after the source has been scaled and placed, before the assembly poses anything.

```python
import mesh_fidelity
r = mesh_fidelity.compare(source_verts, source_tris, model_verts, expected=kept_source_verts)
print(mesh_fidelity.require("torso", r))   # exits non-zero with the line when a vertex is lost; otherwise:
# FIDELITY torso: kept 100.0 % (0 of 4212 lost), cut 310 of 4522 source vertices, deviation mm median 0.0 p95 0.0 max 12.4, 96 off the surface
r = mesh_fidelity.compare(source_verts, source_tris, head_verts, rebuilt=True)
print(mesh_fidelity.line("head", r))        # FIDELITY head (rebuilt): deviation mm median 3.1 p95 9.8 max 14.0
```

- `kept_share`: the share of the source vertices the script claims to have kept (`expected`: those outside its declared cuts) that still have a model vertex within the tolerance. For a kept zone no vertex may be lost: gate on the count with `require`, not on the rounded share (the line prints `100.0 %` only at 0 lost). A zone with a change the user ordered is measured against the source with that same change applied, the change named next to the line.
- `cut` of `source`: how many source vertices the script's cuts removed. The number that fails is computed from what the script itself declared, so name each cut with its count (a joint, a neighbouring zone, hidden inside which neighbour); a cut of any other kind needs the user's word.
- `deviation_mm`: the distance from every model vertex to the source surface — median, 95th percentile and maximum. `off_surface` counts the model vertices further than the tolerance from it.
- Every vertex off the surface has a named cause: a cap, a cut face, a part added by the project's decision. Print the causes with their counts next to the line (in the example, the 96 are cap vertices).
- A zone the user allowed to be rebuilt has no kept vertices: call `compare(..., rebuilt=True)` and report only its deviation, which informs the user's decision and has no threshold. Bodies with few large faces have few vertices: add face centres to `model_verts`.
- Give the numbers to the reviewer (`SKILL.md`, section 7). Frames alone do not show a form that has drifted by a few centimetres.

## Checks that do not apply

A generator seats its pieces into each other and leaves some of them open. Kept pieces are therefore not exact bodies: the checks of the solids route (one closed body, neighbours touching without overlap or gap) are not run on them, and the look outweighs that. Record such nodes as check debt — node, the check not run, the reason — in `units.md` and in section 8 of the unit brief; do not change the geometry to make a check pass. Set `max_islands` on a part made of several pieces.

`validate.py` still runs on the assembled model. Nobody engineered the mesh, so collisions in poses and a centre of mass outside the support are expected findings: take them to the user with numbers and options.

The rest stance belongs to the assembly, not to the mesh. A generator can return a leg as one straight line leaning back. Look at the model from the side: the support under the hip axis, the knees slightly bent for a walker. List the changed stance in section 2 of the unit brief: it differs from the source frames by design.

## Volume without seams: edge highlights

Without the user's word, cut no seams or grooves into kept pieces (`field-lessons.md` has the attempts). Their relief is read from a light band along the convex edges of every face, drawn by the material.

- **Bake**, after triangulation and after every geometry step: for each corner of a triangle store the distance to the nearest convex edges of the face the triangle came from (the edges where the surface folds outward by more than about 20°; up to three per face, ignoring edges further than about 10 cm from the triangle). The distance to a line is linear across a flat face, so the interpolation over the triangle is exact and no texture is needed. Store it as `1 − d` in metres in two spare UV channels (two edges in the first, the third in the second): a model without the data then reads as "edge far away".
- **Draw**: a second pass of the unit's material takes the smallest of the three distances and blends a lighter tint where it is below the band width, never thinner than about one pixel. Width, strength and tint are material parameters, so the look is tuned without rebuilding the model.
- Check for one engine-side trap: an exporter may flip the second UV coordinate.
- The same data can spread an emitter's palette from the rim of a part inward.

Seams as part joints (`solids.md`) remain the rule for shells built as solids.

## Do not

- Rebuild an approved shell as solids "after the mesh" to make it cleaner. Solids on this route are for joints and for what the user rejected.
