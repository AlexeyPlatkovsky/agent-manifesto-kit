# Protection, hand-over and export

## Protect approved work

```sh
mesh() { blender -b --factory-startup model.blend --python-exit-code 1 --python mesh_report.py -- "$@"; }
mesh --json approved-1.json                           # after approval
mesh --baseline approved-1.json --protect Head,Hair   # after every later change
shasum -a 256 approved/* > approved.sha256            # whole files; later: shasum -a 256 -c approved.sha256
```

The baseline compares shape, topology, materials and position of each object, in the same pose. A changed file hash of a `.blend` cannot
tell an intended edit from a mistake; the baseline can. On a finding, restore the part or explain the change. Do not record a new baseline
to make the finding go away: a new approval gets a new file.

A narrow request stays narrow. "Only the back" leaves face, hands and rig alone; "two more variants" adds and replaces nothing. Choose the
vertices to edit by name (vertex group), not by a height limit that can cut through a thumb.

## Hand-over record

One JSON or text file next to the `.blend`:

| Field | Content |
| --- | --- |
| `units`, `facing`, `ground` | metres with scale 1 (`mesh_report.py` prints unit scale), -Y, lowest point at Z 0 |
| `height_m` | and what it includes |
| `parts` | object name, role, parent, pivot (landmark and position), range of movement, removable or not |
| `poses` | name and purpose of each pose; how it is stored (action, builder option); tested for crossings or not |
| `outline` | IoU per view from `compare.json`, `accepted`, any `sheet_limit` with its reason |
| `geometry` | style, triangles, materials, textures and their size |
| `assumed` | depth, back side and hidden parts that no view shows |
| `files` | `.blend`, build script, spec, trace, exports, evidence images, with SHA-256 |

For a film the model keeps its full geometry unless the order names a limit; name the closest shot it was checked for. For a game add the triangle budget, the target size
on screen and the export with its re-import. A library clip or motion capture goes onto the
model with the `blender-mocap-retarget` skill, hand-keyed motion with `blender-asset`; hand over the record. Without them, name rig and animation as open.

## Prove the export

1. Export an explicit list of objects. Hidden helpers and old variants are not excluded by themselves.
2. Render the exported file with `render_views.py --import model.glb` and run `compare.py` on it: the delivered file passes the gate, not
   only the source.
3. `mesh_report.py --import model.glb --crossings`. Exports split vertices at seams and sharp edges; the report welds them for its checks
   and counts the vertices as exported.
4. Compare triangles, materials, size and axes with the source, then open it in the target engine if that is part of the task.

Name exactly what was tested: "four held poses, re-imported; transitions and engine not tested". "Game-ready" is not a test result.
