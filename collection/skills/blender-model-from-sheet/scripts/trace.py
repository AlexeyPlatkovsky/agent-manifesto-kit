"""Trace the sheet before modelling: joints, landmarks and the important inner lines, not only the outline.

  python3 trace.py ref_spec.json OUTDIR

Put the points into the spec first, in pixels of the reference image (zoom.py magnifies a region):
  "landmarks": {"crown": [x, y], "shoulder.L": [x, y], ...}     same name = same point in every view
  "lines": {"brow": [[x, y], ...], "shell edge": [[x, y], ...]}  what the outline cannot show

Writes OUTDIR/trace-<view>.png (reference | tracing: outline, automatic inner edges in grey as
suggestions, recorded lines in red, landmarks in blue) and OUTDIR/trace.json: landmarks and lines in
metres, landmarks_3d (x from front or back, y from a side view, z) and the palette of each view.
Exit code 1 when a view has no landmarks or no "lines" entry, or a point lies outside its crop.
Automatic edges include shadows: record only lines that are structure, checked in a second view.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refspec import ACROSS, draw_trace, load_spec, outline, reference_crop, reference_mask, shrink, world  # noqa: E402


def palette(crop, mask, count=12):
    pixels = np.asarray(crop)[mask]
    image = Image.fromarray(pixels[:, None, :]).quantize(colors=count)
    table = image.getpalette()
    return [["#%02x%02x%02x" % tuple(table[i * 3:i * 3 + 3]), round(n / len(pixels), 3)]
            for n, i in sorted(image.getcolors(), reverse=True)]


def drawing(crop, mask, view, edge):
    grey = np.asarray(crop.convert("L").filter(ImageFilter.GaussianBlur(0.7))).astype(float)
    ridge = (np.hypot(*np.gradient(grey)) > edge) & shrink(mask, 2)
    canvas = np.full(mask.shape + (3,), 250, np.uint8)
    canvas[mask] = 222
    canvas[ridge] = (120, 124, 140)
    canvas[outline(mask)] = (17, 22, 32)
    zoom = max(1, round(1000 / mask.shape[0]))
    size = crop.size[0] * zoom, crop.size[1] * zoom
    traced = draw_trace(Image.fromarray(canvas).resize(size, Image.NEAREST), view, view["crop"], zoom)
    sheet = Image.new("RGB", (size[0] * 2 + 10, size[1]), (20, 20, 20))
    sheet.paste(crop.resize(size, Image.LANCZOS), (0, 0))
    sheet.paste(traced, (size[0] + 10, 0))
    return sheet


def combine(spec, tolerance):
    """3D position of each landmark, from the views that show it."""
    points, problems = {}, []
    for name, view in spec["views"].items():
        for label, (x, y) in view.get("landmarks", {}).items():
            axis, across, z = world(view, x, y)
            points.setdefault(label, []).append((name, axis, across, z))
    out = {}
    for label, seen in points.items():
        entry = {"x": None, "y": None, "z": round(seen[0][3], 4), "views": [s[0] for s in seen]}
        for name, axis, across, z in seen:
            if entry[axis] is None:
                entry[axis] = round(across, 4)
            elif abs(entry[axis] - across) > tolerance:
                problems.append(f"{label}: {axis} differs by {abs(entry[axis] - across) * 1000:.0f} mm in view {name}")
        spread = max(s[3] for s in seen) - min(s[3] for s in seen)
        entry["z_spread_mm"] = round(spread * 1000, 1)
        if spread > tolerance:
            problems.append(f"{label}: height differs by {spread * 1000:.0f} mm between {', '.join(entry['views'])}")
        out[label] = entry
    return out, problems


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("outdir")
    p.add_argument("--edge", type=float, default=17, help="grey-level step per pixel that counts as an inner edge")
    p.add_argument("--tolerance", type=float, default=0.01, help="allowed difference between views, as a share of the height")
    args = p.parse_args()
    spec = load_spec(args.spec)
    os.makedirs(args.outdir, exist_ok=True)

    missing, views, height = [], {}, 0
    for name, view in spec["views"].items():
        crop, mask = reference_crop(view), reference_mask(view)
        if not mask.any():
            raise SystemExit(f"view '{name}': the reference mask is empty; run measure_ref.py --check")
        height = max(height, (view["ground_px"] - view["crop"][1] - np.flatnonzero(mask.any(1))[0]) * view["meters_per_px"])
        x0, y0, x1, y1 = view["crop"]
        if not view.get("landmarks"):
            missing.append(f"{name}: no landmarks recorded")
        if "lines" not in view:
            missing.append(f"{name}: no inner lines recorded; write \"lines\": {{}} when the view really has none")
        named = [(label, [point]) for label, point in view.get("landmarks", {}).items()] + list(view.get("lines", {}).items())
        for label, points in named:
            if any(not (x0 <= x <= x1 and y0 <= y <= y1) for x, y in points):
                missing.append(f"{name}: '{label}' lies outside the crop {view['crop']}")
        axis = ACROSS[view["camera"]][0]
        views[name] = {
            "landmarks": {k: {axis: round(world(view, *v)[1], 4), "z": round(world(view, *v)[2], 4)}
                          for k, v in view.get("landmarks", {}).items()},
            "lines": {k: {"axes": [axis, "z"], "points": [[round(c, 4) for c in world(view, *v)[1:]] for v in points]}
                      for k, points in view.get("lines", {}).items()},
            "palette": palette(crop, mask),
        }
        drawing(crop, mask, view, args.edge).save(os.path.join(args.outdir, f"trace-{name}.png"))
        print(f"{name:8s} {len(views[name]['landmarks'])} landmarks, {len(views[name]['lines'])} inner lines, "
              f"main colours {' '.join(c for c, _ in views[name]['palette'][:4])}")
    points, disagree = combine(spec, args.tolerance * height)
    print(f"{'landmark':16s} {'x':>8s} {'y':>8s} {'z':>8s}  views")
    for label, e in points.items():
        x, y = (f"{e[a]:8.3f}" if e[a] is not None else f"{'?':>8s}" for a in "xy")
        print(f"{label:16s} {x} {y} {e['z']:8.3f}  {', '.join(e['views'])}")
    for line in missing:
        print(f"MISSING {line}")
    for line in disagree:
        print(f"VIEWS DISAGREE {line}: decide which view governs and record it")
    with open(os.path.join(args.outdir, "trace.json"), "w") as f:
        json.dump({"views": views, "landmarks_3d": points, "missing": missing, "disagree": disagree}, f, indent=2)
    print(f"wrote {os.path.join(args.outdir, 'trace.json')}")
    raise SystemExit(1 if missing else 0)


if __name__ == "__main__":
    main()
