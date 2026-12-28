# Head and hair

## The head works bald

Build skull, face, ears, nose and neck without hair or beard, and look at it from the back and in three-quarter view. Hair must not
cover a missing scalp. Identity sits in brow depth, eye spacing, the side profile and the planes of the jaw: trace these lines in the
front and side views before modelling, and check them with `zoom.py --trace`. Save the approved head as a baseline (`mesh_report.py`).

Creatures: muzzle length, the line of the mouth, the stop between forehead and muzzle, eye direction and ear roots come from the side view;
the front view alone hides all five. Eyes are separate objects with the origin in their centre when they will move.

## Hair: fit and volume are two things

- Fit is the inner shell and its rim on the scalp. Volume is the outer shape. Once the rim fits, freeze it and change only the outside.
- Mass first: crown, sides, back of the head, compared bald and with hair at the same scale. Then strands, rooted deep in the mass, with
  tapering tips. Volume only above the forehead reads as glued on; an evenly inflated dome reads as a hat.
- Let outer changes fade towards the rim: `t = clamp(distance_to_rim / width, 0, 1)`, `w = t * t * (3 - 2 * t)`.
- Forehead coverage, when the task names it: `(hairline_z - fringe_z) / (hairline_z - brow_z)`, at several positions.
- Look at the rim in profile for a lifted edge. Test `--crossings`; with rays, a miss is an invalid measurement, not zero thickness.
- One closed shell, separate locks and cards are all valid. Check against the construction you chose; open cards have border edges.

For a hairstyle, show the bald head, the hair alone and both together, in the same views.
