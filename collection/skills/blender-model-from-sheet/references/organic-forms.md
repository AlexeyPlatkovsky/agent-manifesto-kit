# Organic forms

Heads, bodies, hair and similar organic forms are built from a few smooth parametric sections
(superellipse rings or hull points whose widths, depths and heights are measured parameters),
not traced from a reference mask row by row: sheet noise, ears and beards in a mask end up in
the form. Bridge rings ring to ring into one quad mesh, or hull the sections and union the
small closed parts (nose, ears) with a boolean (solver `EXACT` or `MANIFOLD`). Read the section
sizes from `measure_ref.py --profile`; correct them with `edges.py`.

Gate every iteration through Blender (`<skill>` is this skill's directory):
`blender -b --factory-startup model.blend --python-exit-code 1 --python <skill>/scripts/mesh_report.py -- <args>`

- `--organic --collection ORGANIC --json mesh.json`: each mesh of the collection must have faces, pass
  the health checks, be one connected component and have no self-overlap. Put only the
  required organic meshes in that collection.
- `--crossings`: finds crossing layers (hair, beard, clothing) without naming them, and layers
  swallowed by a closed body. `--strict --pairs Hair:Head` is the older form for named pairs; it
  counts surface contact as overlap, does not see a swallowed layer, and reports `null`
  (`not_tested`) and fails when a surface is missing.

Layers are shells offset from the surface below. Look at their placement in the required views too.

Proportions come from landmarks (eyes, nose, mouth, joints). Reach the 95 % of the outline with the
fewest sections that hold it: a bumpy surface together with an overlap close to 1.0 means that the
form copies the noise of the drawing.
