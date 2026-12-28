# Tools and scope

Export BLENDER as the executable, SKILL as this directory and FILE as a trusted blend. Use a new report path on each run. The script never saves the blend.

```sh
"$BLENDER" -b --factory-startup --disable-autoexec "$FILE" --python-exit-code 1 -P "$SKILL/scripts/audit.py" -- --report baseline.json
```

For an asset-only count add the exact collection, for example `--collection "Character"`. Count the same objects before and after. Totals include hidden objects within that selection, evaluated meshes at the current frame and modern hair curves separately. Unrealized instances, legacy particles and render-only subdivision need separate accounting. Image lists (files, UDIM sets with their tile count, sequences) and action lists cover the whole file. Drivers requiring auto-execution may need an independently trusted environment.

For the active clip append `--rig "Rig" --root "Root" --period 30`. Supply actual names and the number of frame intervals. Optionally add `--contacts stance.json` containing a list like `[["foot.L",1,12],["foot.R",16,27]]`. Each window measures maximum world-space displacement of a bone tail from its first frame. Choose a contact marker at the foot pad and a forward clip. Outputs use Blender coordinates and radians. For physical dimensions multiply distances by scene scale in metres when metric units are configured. The loop test removes translation only. Turning, scaling, rolling contacts, drivers, constraints and noncyclic actions need tailored tests. A clean endpoint alone cannot guarantee a smooth loop.

## Landmark comparison

Run the same background command with scripts/landmarks.py and arguments `--spec points.json --report projected.json`. Use the identical uncropped camera aspect and reference frame. Specify target coordinates in pixels from the upper left. Object entries project their origins. Use named empties parented at surface landmarks unless an origin is meaningful. An optional bone and end select an evaluated head or tail.

```json
{
  "image_px": [1600, 900],
  "subject_box_px": [200, 100, 1400, 800],
  "camera": "Reference",
  "frame": 1,
  "points": [
    {"label":"left eye","object":"EyeAnchor.L","xy":[603,278]},
    {"label":"heel","object":"Rig","bone":"heel.L","end":"tail","xy":[510,761]}
  ]
}
```

The report sorts errors by projected distance divided by the reference subject diagonal. Positive X is right, positive Y down. Check out-of-frame points separately. Visibility through occluding geometry, lens distortion, material quality and unmarked silhouette differences still require visual inspection.

## Reusable numerical algorithms

Load the standalone functions in Blender with its bundled NumPy. The snippet reads the skill folder from the exported SKILL variable.

```python
import os
from pathlib import Path
import runpy
SKILL = Path(os.environ["SKILL"])
helpers = runpy.run_path(str(SKILL / "scripts" / "algorithms.py"))
```

- `resample_profile(points, count)` spaces samples along an open polyline. For a closed profile append the first point, request one extra sample and omit the duplicate endpoint. Preserve sharp corners by splitting the path first.
- `reduce_normals(rgb, factor)` takes a floating-point H × W × 3 map encoded in [0,1] without color conversion. Both dimensions must divide evenly by the integer factor. Preserve island padding. Filter alpha separately.
- `two_link_joint(base, target, pole, upper, lower)` returns the intermediate joint position for two rigid segments. Supply a pole point in the same space as the endpoints. Handle reach failures by changing the target or stance. Check angular limits separately.
- `contact_offset(phase, stance, travel, lift)` returns a displacement from a neutral contact point and a support flag. Supply phase in cycles with an optional per-limb offset, stance as the fraction spent planted, travel as the signed displacement vector per cycle and lift as the peak swing vector. For forward motion add linear root travel once. Compensate separately for any body sway or rotation through the IK solve.
