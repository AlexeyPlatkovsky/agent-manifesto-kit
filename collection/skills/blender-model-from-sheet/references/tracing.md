# Tracing the sheet

## One coordinate system

- Metres, Z up, ground at Z 0, the model faces -Y, its left side is +X. The side view that shows it looking to the left of the
  image is taken from its left (+X, camera `left`), looking to the right from its right (`right`).
- Say what "height" means before measuring: with or without hair, horns, raised ears. Leave out what the drawing leaves out.
- `center_px` is the same anatomical line in every view. For side views that is a joint (hip or ankle), not the middle of
  the outline: a tail or a snout moves the middle.
- `.L` and `.R` are the model's own sides, not the viewer's.
- Views as separate images: `measure_ref.py front=front.png right=side.png --height-m 1.8`. Each is scaled to the same height.
- Never scale one view on its own to make it fit. That hides the difference instead of solving it.

```sh
python3 measure_ref.py sheet.png --height-m 1.8 --out ref_spec.json
python3 measure_ref.py --check ref_spec.json
python3 zoom.py ref_spec.json - front 240,20,360,130 --out face.png --zoom 8   # read off pixels before there is a model
python3 trace.py ref_spec.json study
```

## The mask must be right first

`--check` lists loose pieces, enclosed gaps and the edge error that 95 % allows. Then look at `trace-<view>.png`: the grey area
is what will be compared.

| Seen | Do |
| --- | --- |
| Labels, arrows, ground shadows counted as model | tighten `crop`, set `ignore_below_px`, raise `bg_threshold` |
| White or background-coloured parts missing, or a pure line drawing | `"fill": true`; mark real gaps inside with `"open": [[x, y]]` |
| Outline with loose ends, so filling leaks; textured background | paint a black and white mask of the same size and give it as `mask` |
| The draft finds one view on a sheet with several (title, guide lines), or a neighbour's tail reaches into the crop | set the crops by hand and give each view a `mask` that holds only its own connected figure |
| Gap under an arm is real | `"fill": false` records that it was checked |
| Less than 1 px of edge error allowed | ask for a larger image; upscaling adds no information |

## Landmarks and inner lines

Write them into the view, in pixels of the image. The same name in two views is the same point; `trace.py` combines them into
a 3D position and reports views that disagree by more than 1 % of the height.

- Humanoid: crown, chin, neck base, shoulder, elbow, wrist, thumb base, hip, knee, ankle, heel, toe tip, eye line, mouth.
- Creature: the same joints for every leg, plus withers, spine points, tail root and tip, jaw hinge, wing or fin roots,
  horn bases, and the ground contact of every foot.
- Object: corners of the main volumes, axes of hinges and wheels, seats of handles and lids.
- Also the deepest point of each empty wedge: armpit, crotch, between fingers, between tail and leg.

Lines are what the outline cannot show and what the eye reads first: brow, eyelids, mouth, jaw plane, muzzle ridge, shell and
armour edges, belt, collar, cuffs, seams, colour borders, the front edge of a leg that overlaps the body. Draw each as its own
polyline. The grey automatic edges in the picture are suggestions and include shadows: keep a line when a second view confirms
it. A view that really has none gets `"lines": {}`.

A joint seen in one view only has an unknown depth (`null`). Take it from the anatomy, and list it as assumed; on a
symmetric figure the hidden side has the depth of the visible one.

## When the sheet disagrees with itself

- Solve the skeleton once. A limb drawn in another pose in the side view gives lengths and thicknesses, not angles.
- The priority view the user named decides; without one, the front for a character, the side for a quadruped.
- Do not average, and do not bend the body to satisfy an impossible arm.
- Measure what the priority view reaches; the other view gets a `sheet_limit` with the number you reached and the reason. For
  opposite views `--check` prints the highest number any model can reach on both: `(1 + overlap) / 2`.
- Perspective in a drawing shows as feet at different heights and near limbs larger than far ones. Match the joints, not the
  outline of the far limb.
