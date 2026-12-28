# Parts and surface

## From tracing to volume

- Put a section ring at every landmark and every change of direction. Front and back depth differ; turn the sections so that
  they do not twist along a limb. Straight tubes and extruded outlines lose their volume from above: check `--angles 35x20,0x90`.
- The quickest way to meet two outlines at once: horizontal sections, their width from the front view and their depth from the
  side view at the same height (`measure_ref.py --profile`). Plates and shields take the same section, turned diagonally.
- Horn, claw, finger and tail need a spine, a changing section, taper and real distance to their neighbours. On curves, take the
  inner and the outer radius separately.
- Count arches, columns, strips and segments on the sheet. One arch seen from two sides is one arch. Segments with gaps between
  them are separate solids.
- Draw a shield, pauldron or plate in its own face-on plane. Take the better half, reflect it across its own centre line, weld
  the centre, then give it thickness, crown, rim and seat. Two mirrored copies of a skewed plate stay skewed.
- Mirroring needs corrected winding: `mesh_report.py` prints NORMALS when faces disagree and MIRROR for every `.L`/`.R` pair in mm.
- Off-centre features (tail to one side, one torn ear) stay independent of the mirror.

## One part at a time

Render one part with `render_views.py --only Head`, compare it with the sheet by `zoom.py --trace` on its region, look at it in
clay from the side, the back and above. The IoU of a whole view does not judge a single part.

## Assembly

`mesh_report.py --crossings` names every pair of parts that pass through each other, share a visible plane or hide inside one
another, with a position. Decide for each:

- a joint meant to sit in its socket: `--allow UpperArm.L:Body`, a whole chain: `--allow "Tail.*:Tail.*"`; teeth and claws rooted in
  their own object: `--allow-own`;
- a visible cut: move or reshape;
- a plane shared by two faces of the same direction: it flickers, offset one until the farthest camera shows no flicker;
- a part inside another: the bulge swallowed it, make it follow the surface.

Joining objects changes batching, not fit. Run the check on the editable source; a joined export hides which part is which.
Remove hidden faces only where no movement and no removable part can reveal them. The check covers the current pose: repeat it
for every pose on the list.

## Surface, in this order

1. Seams, inner planes, thickness of cloth and plates.
2. Edges. In low-poly: a few prominent ridges split into two rails of uneven width, some tapering to a point, smaller than the
   faces beside them, a slightly lighter tone. A uniform bevel on every edge reads as a wireframe. In smooth style: `shade_smooth` plus
   marked sharp edges (`mesh.set_sharp_from_angle(angle=...)`), and bevels wide enough to catch light at the final frame size.
3. Materials: few families, sampled with shadow, middle and light from the sheet (`trace.json` holds the palette). Merge close neighbours.
4. Chips and scratches smaller than a pixel at the target size belong in the texture, not in geometry.
5. Glow: vary width, direction and branching, end at an edge or a taper. Judge it with bloom off.
6. Check in clay, under light from the other side, and at the size at which the model will be seen.

Colour textures and emission are sRGB; roughness, metallic, occlusion and normal maps are linear.
