# Solids route (`geometry: solids`)

Mechanics — joints, drums, link beams, covers, fasteners — and shells that must split into real parts are built as exact solids, not as meshes. One script with numbers produces the exact check and the mesh for Blender; the zone script can also write a drawing with build123d's own projection export, whose lines are projections of the same bodies. Use it when joints must really move, when parts must meet without gaps or overlaps, and when the model will be inspected up close: kit primitives leave "almost touching" parts that a mesh test cannot judge.

Tool: [build123d](https://github.com/gumyr/build123d), a free Python library on the OpenCascade kernel. Keep it in its own virtual environment that Git ignores. Axes: Z is up, metres.

## Layout

| What | Where |
|---|---|
| Checks and mesh export | the skill's `scripts/solidkit.py`, a library the zone script imports (copy it to `tools/cad/` or add its folder to `sys.path`) |
| One script per zone: numbers and parts | `tools/cad/<id>_<zone>.py` |
| Meshes and interface points | `assets/units/<id>/cad/<zone>.json` (`<zone>.lod1.json`, `<zone>.lod2.json` for lower detail), written by `solidkit.export(parts, path, interfaces={name: [x, y, z]})` |
| Check report, renders | `assets/units/<id>/cad/<zone>.check.json` (`solidkit.report(result, out=...)`), `<zone>_*.png` |
| Section of exported meshes | the skill's `scripts/section.py` |

Zone scripts run before the detailed Blender build. `build_unit.py` takes each solid zone only from its export, mirrors every part whose node or id ends in `_L` (a left joint's housing on a centre node carries the suffix in its id) except those exported as `one_sided`; build only the left one of a pair (on `+generated_mesh`, where the halves of the mesh differ, a joint whose right point is not the mirror of the left is exported `one_sided` and built on both sides), and fails when the `interfaces` points of neighbouring zones (an ankle axis, a turret ring, a weapon trunnion) differ by more than 2 mm. There is one source for every joint number. Ranges live in the spec and the zone script loads them from there. Joint origins and world axes are numbers of the zone script; it exports the origins under `interfaces` and the axes under `axes={name: [x, y, z]}`. The blockout places bones from the concept's measurements; once a zone export exists, `build_unit.py` takes that zone's joint points from it and keeps no copy of its own. Parts outside the solid zones come from the kit or, on `+generated_mesh`, stay as the kept mesh pieces.

## Order for one zone

1. **Part breakdown before geometry** (`assets/units/<id>/parts/<zone>.md`): a numbered list of parts, each with its function and what it is joined to. For a shell, lay it out into separately made parts first (see Seams).
2. **Numbers at the top of the script**, each with its reason: joint origins and world axes, envelopes (measured from the reference or decided by the user), layers along the axis, clearances. The range of motion is not typed here: load it from the spec (`skeleton.<bone>.rom`) and say in a comment how the bone-local axis and its sign map to the world axis. Neighbouring parts take their dimensions from the same numbers, so the joint is exact by construction.
3. **A part is one body**: a dict with `id`, `node`, `mat`, `solid`, and the optional keys `level` (`macro`, `medium` or `micro`, as in the detail hierarchy; fasteners are `micro`) and `one_sided`. `export` copies both into the part record so the assembly can read them; a part without `level` counts as `medium`. The zone script filters by `level` for `--detail 1` (no `micro`) and `--detail 2` (`macro` only) and passes coarser tolerances to `export` — start from `linear=0.002, angular=0.2` and `linear=0.005, angular=0.4` against the defaults `0.0005, 0.05`, then compare renders. A link may consist of several parts, each a single closed solid.
4. **A joint is built in layers** along its axis: the lug of one link between the cheeks of the other. Where the neighbour arrives at the end of travel there is a pocket whose floor is computed from the neighbour's edge at that end.
5. **Check** (`solidkit.check`); the script exits non-zero until it passes.
6. **Show the user** (unattended: save the frames, note it in `units.md`, continue): the before/after pair from one camera, a frame at the end of travel, the list of differences from the reference. A question about a form goes with a render: the part in question in its own colour, alternatives side by side from the same camera.

## What the check does and does not see

- Bodies: each one valid, closed, a single solid with volume.
- Pairs closer than 30 mm either touch with zero common volume, or it is an error: an overlap always, a gap inside one node. A gap between nodes is working clearance; its size is in the result (`joints`) and in the written report. Two parts of one node that face each other across a thin third part are also closer than 30 mm without touching: declare such a pair in the zone script with its reason, `check(parts, allow_gaps=[("a", "b")])`; it stays in the report and stops failing. Do not use this for a slit that should be a seam.
- Range of motion: the moving nodes are rotated about the joint axis through the whole range (4° steps by default; set a smaller `step` when a part is thinner than the travel of one step); common volume with the fixed nodes must stay zero. The spare travel past each limit is reported, counted up to 6°. If the design cannot give the range in the spec, change the design; if the stop is unavoidable, narrow the range in the spec with the reason next to it, note it in `units.md` and quote the new range to the user.
- A pose test on the assembled model usually skips parent–child pairs, so the links of one joint are only tested here.
- Not seen: whether the node looks right, and the shape of a seam. A groove closed by a zero-thickness skin, or a loose sheet inside a part, is still a valid solid. Check seams and three-part junctions with `section.py` and with close-ups from 0.5–1 m, parts in different colours.

## Seams

A seam is the boundary of a part that is made separately and then joined; it is never a line drawn across a surface for the look. Large parts meet with a noticeable seam, small ones (hatches, panels of one row) with a thin one: two width classes for the whole machine.

- Lay the shell out first: one function builds the surface regions, another groups them into parts. Seams follow from the part boundaries.
- A seam is the rims of two neighbouring parts. Each part loses a rim by shifting its own joint face inward, so the seam line coincides with the part boundary by construction. Do not assemble a groove from one slab per polyline segment: steps remain where the slabs meet, and the seam looks ragged.
- One rim thickness per seam line. Where a line bends by a few degrees, a wedge fills the corner; build it with margin.
- A joint face that reaches the surface with a single vertex still needs its rim, or a spike is left at a three-part junction.

## Traps

- **Line off the edge.** A polyline point that did not become a vertex of the convex body lies inside it, and the seam drifts a centimetre or two from the fold. Keep only points that are real vertices of the hull.
- **Coincident planes.** A cut that ends exactly in the plane of the outer face stays closed by a zero-thickness skin. Extend the cutting body a few millimetres beyond the surface and beyond the joint face.
- **Junction of convex bodies.** The floor of an offset layer is computed from different faces on the two sides of a junction plane and differs by millimetres. Overlap the inner bodies through that plane by about 3 mm.
- **Sliver faces.** Rebuilding a tiny face from its points can fail; have a fallback instead of a crash.
- **Blame the skin before the union.** When a rim seems missing on half of a seam, look for the zero-thickness skin in a section before suspecting the boolean.
- **Body order after a boolean is not stable**: compare geometry, not generated names.

## Canon and variants

The canon rule is in `SKILL.md`, section 11. On this route a variant (another seam scheme, another layout) is one more layout function in a neighbouring script. It writes its bodies to `assets/units/<id>/variants/`, passes the same check with the same neighbours, and is shown next to the canon on one sheet from the same cameras. It never writes the canon's `cad/<zone>.json`. On the user's word the zone script switches to the variant's layout; then re-run the check, the export and the assembly, commit, and record the new id.

## Do not

- Edit a node's mesh in Blender: change the numbers and rebuild.
- Loosen a tolerance so a node passes.
- Use generated pictures of a node as a drawing: a builder invents the details it does not show.
- Rebuild a shell the user approved as a generated mesh "after the mesh", or cut seams into its kept pieces without the user's word for that zone: on `solids+generated_mesh` solids are for joints and for what the user rejected (`generated-mesh.md`).
