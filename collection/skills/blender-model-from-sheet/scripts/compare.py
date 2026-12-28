"""Acceptance gate for the outline: overlap (IoU) of the reference and render_views.py output, per view.

  python3 compare.py ref_spec.json RENDERDIR [--min-iou 0.95] [--out RENDERDIR/compare.png]
                     [--json RENDERDIR/compare.json] [--previous OLD/compare.json]

Exit code 0: every view reaches --min-iou. 1: a view is below it, has no render, or the render is cut
off at the crop. 3: the only views below it carry a sheet_limit in the spec and reach that number;
this is a result to report with its reason, not a pass.
"accepted" in the JSON is true only when every view reaches 0.95, whatever --min-iou was.

sheet_limit is for a sheet that is not clean orthographic (perspective, views that disagree, an
outline that does not close): {"iou": 0.91, "reason": "arms are drawn in another pose"} in the view.

Sheet rows: reference crop, render on the reference background, overlay
(grey = both, red = reference only / missing in model, blue = model only / extra).
IoU (intersection over union) is 1.0 for identical silhouettes. It says nothing about details
inside the outline, and a wrong hand hardly moves it: read the worst band and inspect zoom.py crops.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refspec import (background_colour, composite, load_image, load_spec, reference_crop, reference_mask,  # noqa: E402
                     render_image, render_mask)

ACCEPT = 0.95
BANDS = 10


def overlap(a, b):
    return int((a & b).sum()) / max(int((a | b).sum()), 1)


def sideways(rm, mm):
    """Overlap after the best sideways shift and that shift in pixels, on a thinned grid. A diagnosis, never the score."""
    k = max(1, rm.shape[1] // 400)
    a, b = rm[::k, ::k], mm[::k, ::k]
    reach = max(3, a.shape[1] // 10)
    padded = np.pad(b, ((0, 0), (reach, reach)))
    tried = [(overlap(a, padded[:, reach - s:reach - s + b.shape[1]]), -abs(s), s) for s in range(-reach, reach + 1)]
    value, _, shift = max(tried)
    return value, shift * k


def edges_touched(mask):
    return {side for side, line in (("top", mask[0]), ("bottom", mask[-1]), ("left", mask[:, 0]), ("right", mask[:, -1]))
            if line.any()}


def sheet_limit(name, view, limit):
    entry = view.get("sheet_limit")
    if entry is None:
        return None
    if not isinstance(entry, dict) or not str(entry.get("reason") or "").strip() \
            or not isinstance(entry.get("iou"), (int, float)) or not 0 < entry["iou"] <= 1:
        raise SystemExit(f"view '{name}': sheet_limit needs a number 'iou' and a 'reason'")
    return entry if entry["iou"] < limit else None


def measure(view, rm, mm):
    rows, drawn = np.flatnonzero(rm.any(1)), np.flatnonzero(mm.any(1))
    mpp, ground, y0 = view["meters_per_px"], view["ground_px"], view["crop"][1]
    result = {"iou": round(overlap(rm, mm), 4), "ref_only_px": int((rm & ~mm).sum()),
              "render_only_px": int((mm & ~rm).sum()), "height_diff_mm": None, "worst_band": None}
    if rows.size and drawn.size:
        result["height_diff_mm"] = round(((drawn[-1] - drawn[0]) - (rows[-1] - rows[0])) * mpp * 1000, 1)
        cuts = np.linspace(min(rows[0], drawn[0]), max(rows[-1], drawn[-1]) + 1, BANDS + 1).round().astype(int)
        bands = [(overlap(rm[a:b], mm[a:b]), a, b) for a, b in zip(cuts, cuts[1:]) if b > a]
        value, a, b = min(bands)
        result["worst_band"] = {"iou": round(value, 4), "z_m": [round((ground - y0 - v) * mpp, 3) for v in (b, a)]}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("render_dir")
    p.add_argument("--min-iou", type=float, default=ACCEPT, help="a lower value is a working limit, never acceptance")
    p.add_argument("--out")
    p.add_argument("--json")
    p.add_argument("--previous", help="compare.json of an earlier version: print the change per view")
    args = p.parse_args()
    if not 0 < args.min_iou <= 1:
        p.error("--min-iou must be above 0 and at most 1")
    spec = load_spec(args.spec)
    previous = {}
    if args.previous:
        with open(args.previous) as f:
            previous = json.load(f)["views"]

    if not os.path.isdir(args.render_dir):
        raise SystemExit(f"no render folder {args.render_dir}: run render_views.py first")
    columns, report = [], {}
    for name, view in spec["views"].items():
        limit = sheet_limit(name, view, args.min_iou)
        rm = reference_mask(view)
        crop = reference_crop(view)
        if not rm.any():
            raise SystemExit(f"view '{name}': the reference mask is empty; run measure_ref.py --check")
        if not os.path.exists(os.path.join(args.render_dir, f"{name}.png")):
            report[name] = {"iou": None, "status": "fail", "why": f"no render {name}.png"}
            continue
        img = render_image(args.render_dir, name, crop.size)
        mm = render_mask(img)
        row = report[name] = measure(view, rm, mm)
        cut = edges_touched(mm) - edges_touched(rm)
        if cut:
            row.update(status="fail", why=f"the render is cut off at the {', '.join(sorted(cut))} of the crop, so the "
                       "score cannot be trusted: widen the crop, fix the model or --hide what is not the model")
        elif row["iou"] >= args.min_iou:
            row["status"] = "pass"
        elif limit and row["iou"] >= limit["iou"]:
            row.update(status="limited", why=limit["reason"], sheet_limit=limit["iou"])
        else:
            row["status"] = "fail"
            row["why"] = f"below {args.min_iou:g}" if not limit else f"below its sheet limit {limit['iou']:g}"
        if row["status"] != "pass":
            value, shift = sideways(rm, mm)
            if value > row["iou"] + 0.02:
                row["hint"] = (f"moved {shift:+d} px sideways the overlap is {value:.3f}: check center_px of this view "
                               "and the model's position before changing its shape")
        overlay = np.full(rm.shape + (3,), 40, np.uint8)
        overlay[rm & mm] = (200, 200, 200)
        overlay[rm & ~mm] = (230, 60, 60)
        overlay[mm & ~rm] = (60, 170, 240)
        bg = background_colour(load_image(view["reference"])[1])
        columns.append((crop, composite(img, bg), Image.fromarray(overlay)))

    out = args.out or os.path.join(args.render_dir, "compare.png")
    if columns:
        h = max(c[0].size[1] for c in columns)
        sheet = Image.new("RGB", (sum(c[0].size[0] for c in columns), h * 3 + 24), (30, 30, 30))
        x = 0
        for col in columns:
            for i, im in enumerate(col):
                sheet.paste(im, (x, i * h))
            x += col[0].size[0]
        summary = " | ".join(f"{n} IoU={r['iou']:.4f} {r['status'].upper()}" for n, r in report.items() if r["iou"] is not None)
        ImageDraw.Draw(sheet).text((5, h * 3 + 6), summary, fill=(255, 255, 255))
        sheet.save(out)

    states = {r["status"] for r in report.values()}
    accepted = all((r["iou"] or 0) >= ACCEPT and r["status"] == "pass" for r in report.values())
    with open(args.json or os.path.join(args.render_dir, "compare.json"), "w") as f:
        json.dump({"min_iou": args.min_iou, "accepted": accepted, "views": report}, f, indent=2)
    for n, r in report.items():
        if r["iou"] is None:
            print(f"FAIL    {n:8s} {r['why']}")
            continue
        change = ""
        if (previous.get(n) or {}).get("iou") is not None:
            change = f"  {r['iou'] - previous[n]['iou']:+.3f} since the previous version"
        print(f"{r['status'].upper():7s} {n:8s} IoU {r['iou']:.4f}  ref_only {r['ref_only_px']:6d}  extra {r['render_only_px']:6d}  "
              f"height diff {r['height_diff_mm']} mm{change}" + (f"  ({r['why']})" if r.get("why") else ""))
        band = r["worst_band"]
        if band and band["iou"] < args.min_iou:
            print(f"{'':16s} worst band z {band['z_m'][0]}..{band['z_m'][1]} m: IoU {band['iou']:.3f}")
        if r.get("hint"):
            print(f"{'':16s} {r['hint']}")
    print(f"sheet: {out}")
    if "fail" in states:
        print(f"OUTLINE NOT ACCEPTED: every view needs {args.min_iou:g}. Correct the geometry with edges.py; do not judge by eye.")
        raise SystemExit(1)
    if "limited" in states:
        print("OUTLINE LIMITED BY THE SHEET: report the numbers above with their reasons; this is not a pass.")
        raise SystemExit(3)
    print("OUTLINE ACCEPTED" if accepted else f"working limit {args.min_iou:g} reached; acceptance needs {ACCEPT:g}")


if __name__ == "__main__":
    main()
