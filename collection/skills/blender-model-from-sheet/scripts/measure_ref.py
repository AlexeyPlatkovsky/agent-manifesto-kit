"""Measure a reference sheet: draft its ref_spec.json, check whether it is clean, print a view's profile.

Draft a spec from one sheet (views are found as column groups separated by background), or from one
image per view:
  python3 measure_ref.py creature.png --height-m 1.80 --out ref_spec.json
  python3 measure_ref.py front=front.png right=side.png --height-m 1.80 --out ref_spec.json

Check the sheet before modelling (does it allow 95 % outline overlap?):
  python3 measure_ref.py --check ref_spec.json

Print a view's silhouette profile in metres, for building geometry from measurements:
  python3 measure_ref.py --spec ref_spec.json --profile front [--step 6]

View names and cameras of a drafted single sheet are guesses (widest group = front, one about as wide =
back, the others right and left in left-to-right order; a quadruped's widest view is its side): check
them against the sheet's labels, and adjust center_px for side views if the model's origin is not the
silhouette centre.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refspec import (CAMERAS, OPPOSITE, background_colour, components, foreground, load_image, load_spec,  # noqa: E402
                     outline, reference_mask)


def runs(flags, min_gap):
    """[start, end) runs of True, bridging gaps shorter than min_gap."""
    idx = np.flatnonzero(flags)
    if idx.size == 0:
        return []
    out, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > min_gap:
            out.append((int(start), int(prev) + 1))
            start = i
        prev = i
    out.append((int(start), int(prev) + 1))
    return out


def figures(path, args):
    """Column groups of one image with the row range of the figure in each, and all row runs."""
    mask = foreground(path, args.bg_threshold)
    found = []
    for x0, x1 in runs(mask.any(0), args.min_gap):
        if x1 - x0 < args.min_width:
            continue
        rows = runs(mask[:, x0:x1].any(1), 3)
        y0, y1 = max(rows, key=lambda r: r[1] - r[0])  # tallest run = the figure, not its label
        found.append({"x0": x0, "x1": x1, "y0": y0, "y1": y1, "rows": rows})
    if not found:
        raise SystemExit(f"{path}: no foreground found; lower --bg-threshold")
    return found, mask.shape


def draft_view(name, f, shape, ignore_below, pad):
    height, width = shape
    return {
        "crop": [max(f["x0"] - pad, 0), 0, min(f["x1"] + pad, width), height if ignore_below is None else ignore_below],
        "camera": name if name in CAMERAS else "",
        "center_px": round((f["x0"] + f["x1"]) / 2, 1),
        "silhouette_px": [f["x0"], f["y0"], f["x1"], f["y1"]],
    }


def scale(args, height_px):
    return round(args.height_m / height_px, 6) if args.height_m else None


def draft(args):
    base = os.path.dirname(os.path.abspath(args.out or "."))
    named = [item.split("=", 1) for item in args.reference if "=" in item]
    spec = {"bg_threshold": args.bg_threshold, "views": {}}
    if named:
        if len(named) != len(args.reference) or len({n for n, _ in named}) != len(named):
            raise SystemExit("pass one sheet, or one name=image pair per view")
        for name, path in named:
            found, shape = figures(path, args)
            f = max(found, key=lambda g: (g["x1"] - g["x0"]) * (g["y1"] - g["y0"]))
            below = min((r[0] for r in f["rows"] if r[0] >= f["y1"]), default=None)
            view = draft_view(name, f, shape, below, args.pad)
            view.update(reference=os.path.relpath(path, base), ground_px=float(f["y1"]),
                        meters_per_px=scale(args, f["y1"] - f["y0"]))
            spec["views"][name] = view
        print("each image is scaled to the same height; check that every view shows the whole figure")
    else:
        if len(args.reference) != 1:
            raise SystemExit("pass one sheet, or one name=image pair per view")
        path = args.reference[0]
        found, shape = figures(path, args)
        ground = int(np.median([f["y1"] for f in found]))  # soft shadows can extend single views
        widest = max(found, key=lambda f: f["x1"] - f["x0"])
        below = min((r[0] for f in found for r in f["rows"] if r[0] >= ground), default=None)
        order = sorted(range(len(found)), key=lambda i: found[i]["x1"] - found[i]["x0"], reverse=True)
        widths = [f["x1"] - f["x0"] for f in found]
        guesses = {order[0]: "front"}  # a view about as wide as the front is its back
        guesses.update({i: "back" for i in order[1:2] if widths[i] > 0.9 * widths[order[0]]})
        rest = iter(["right", "left"] + ["back"] * ("back" not in guesses.values()))
        guesses.update({i: next(rest, f"view{i + 1}") for i in range(len(found)) if i not in guesses})
        for i, name in sorted(guesses.items(), key=lambda item: item[0]):
            spec["views"][name] = draft_view(name, found[i], shape, below, args.pad)
        spec.update(reference=os.path.relpath(path, base), ground_px=float(ground),
                    meters_per_px=scale(args, ground - widest["y0"]))
        if below is not None:
            spec["ignore_below_px"] = below
        print(f"background RGB {background_colour(load_image(path)[1]).astype(int).tolist()}, "
              f"front figure height {ground - widest['y0']} px, ground row {ground}")
    for name, v in spec["views"].items():
        print(f"  {name:6s} silhouette {v['silhouette_px']}  center_px {v['center_px']}")
    if not args.height_m:
        print("meters_per_px left empty: pass --height-m with the intended height")
    text = json.dumps(spec, indent=2) + "\n"
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
        print(f"wrote {args.out}; verify view names and cameras, then run --check")
    else:
        print(text)


def on_grid(view, mirrored, mpp, half, top, bottom):
    """Mask of a view on a common grid: column `half` is world 0, rows run from height `top` to `bottom` (m)."""
    mask = reference_mask(view)
    x0, y0 = view["crop"][:2]
    k = view["meters_per_px"] / mpp
    h, w = round((top - bottom) / mpp), half * 2
    cols = (np.arange(w) + 0.5 - half) / k * (-1 if mirrored else 1) + view["center_px"] - x0
    rows = view["ground_px"] - (top / mpp - np.arange(h) - 0.5) / k - y0
    cols, rows = np.floor(cols).astype(int), np.floor(rows).astype(int)
    inside = ((rows >= 0) & (rows < mask.shape[0]))[:, None] & ((cols >= 0) & (cols < mask.shape[1]))
    return inside & mask[np.clip(rows, 0, mask.shape[0] - 1)[:, None], np.clip(cols, 0, mask.shape[1] - 1)]


def agreement(a, b):
    """Overlap of a view with the mirrored opposite view, best over small sideways shifts of the centre line."""
    mpp = min(a["meters_per_px"], b["meters_per_px"])
    half = max(round((abs(v["center_px"] - x)) * v["meters_per_px"] / mpp) for v in (a, b)
               for x in (v["crop"][0], v["crop"][2])) + 2
    top = max((v["ground_px"] - v["crop"][1]) * v["meters_per_px"] for v in (a, b))
    bottom = min((v["ground_px"] - v["crop"][3]) * v["meters_per_px"] for v in (a, b))
    one, two = on_grid(a, False, mpp, half, top, bottom), on_grid(b, True, mpp, half, top, bottom)
    reach = max(3, half // 25)
    padded = np.pad(two, ((0, 0), (reach, reach)))
    tried = []
    for shift in range(-reach, reach + 1):
        moved = padded[:, reach - shift:reach - shift + two.shape[1]]
        tried.append((float((one & moved).sum() / max((one | moved).sum(), 1)), -abs(shift), shift))
    overlap, _, shift = max(tried)
    return overlap, shift * mpp * 1000


def check(args):
    """Can one orthographic model reach the limit in every view of this sheet?"""
    spec, limit = load_spec(args.check), args.limit
    findings, heights = [], {}
    print(f"{'view':8s} {'height_m':>8s} {'px high':>7s} {'loose':>5s} {'holes':>5s}  average edge error allowed at {limit:.0%}")
    for name, view in spec["views"].items():
        mask = reference_mask(view)
        rows = np.flatnonzero(mask.any(1))
        if not rows.size:
            findings.append(f"{name}: empty mask; check crop, bg_threshold or give a mask file")
            continue
        x0, y0 = view["crop"][:2]
        areas, _ = components(mask)
        small = mask.sum() * 0.0005
        loose = [a for a in areas[1:] if a["px"] > small]
        holes = [a for a in components(~mask)[0] if not a["at_edge"] and a["px"] > small]
        mpp = view["meters_per_px"]
        heights[name] = (view["ground_px"] - y0 - rows[0]) * mpp
        slack = (1 - limit) * mask.sum() / max(outline(mask).sum(), 1)
        print(f"{name:8s} {heights[name]:8.3f} {rows[-1] - rows[0] + 1:7d} {len(loose):5d} {len(holes):5d}  {slack:.1f} px")
        for kind, group in (("loose piece", loose), ("enclosed gap", holes)):
            for a in group[:5]:
                box = [a["box"][0] + x0, a["box"][1] + y0, a["box"][2] + x0, a["box"][3] + y0]
                print(f"         {kind} {a['px']} px at {box}")
        if loose:
            findings.append(f"{name}: {len(loose)} loose piece(s): labels, arrows or an outline that does not close; "
                            "crop them away or give a mask file")
        gaps = sum(a["px"] for a in holes) / mask.sum()
        if gaps > 0.02 and "fill" not in view:
            findings.append(f"{name}: enclosed gaps are {gaps:.0%} of the figure; set \"fill\": true when they are "
                            "background-coloured parts of the model, false when they are real gaps")
        if slack < 1:
            findings.append(f"{name}: one pixel of edge error already costs more than {1 - limit:.0%}; use a larger image")
        off = (rows[-1] + 1 + y0 - view["ground_px"]) * mpp
        if abs(off) > 0.01 * heights[name]:
            findings.append(f"{name}: the lowest point is {off * 1000:+.0f} mm below the ground line")
    if heights and max(heights.values()) - min(heights.values()) > 0.01 * max(heights.values()):
        findings.append("views disagree about the height: " + ", ".join(f"{n} {h:.3f} m" for n, h in heights.items()))
    seen = set()
    for a, va in spec["views"].items():
        for b, vb in spec["views"].items():
            if (b, a) in seen or OPPOSITE[va["camera"]] != vb["camera"] or not {a, b} <= heights.keys():
                continue
            seen.add((a, b))
            overlap, shift = agreement(va, vb)
            # The Jaccard distance is a metric: no model can be closer to both drawings than half their distance.
            ceiling = (1 + overlap) / 2
            print(f"{a} against mirrored {b}: overlap {overlap:.3f}, so no model exceeds {ceiling:.3f} on both"
                  + (f"; centre lines differ by {shift:+.1f} mm, correct center_px" if abs(shift) > 0 else ""))
            if ceiling < limit:
                findings.append(f"{a} and {b} show different outlines (or a camera name is wrong): at most {ceiling:.3f} on both")
    print("\n".join(f"- {f}" for f in findings))
    print("NOT CLEAN: fix the spec, or record a sheet_limit with its reason for the views concerned" if findings
          else f"CLEAN: {limit:.0%} is required in every view")
    print("Not measured: perspective, foreshortening and a limb drawn in another pose between front and side. Look for them.")


def profile(args):
    spec = load_spec(args.spec)
    view = spec["views"][args.profile]
    x0, y0 = view["crop"][:2]
    mpp, ground, c = view["meters_per_px"], view["ground_px"], view["center_px"]
    mask = reference_mask(view)
    print(f"{args.profile}: z = height above ground; spans = world offsets of the filled parts of the row (m)")
    print("  row      z     left    right   width  spans")
    for r in range(0, len(mask), args.step):
        steps = np.flatnonzero(np.diff(np.concatenate(([0], mask[r].astype(np.int8), [0])))) + x0
        if not steps.size:
            continue
        z = (ground - (r + y0 + 0.5)) * mpp
        edges = [(s - c) * mpp for s in steps]
        spans = "" if len(edges) == 2 else "  " + " | ".join(f"{a:+.3f} {b:+.3f}" for a, b in zip(edges[::2], edges[1::2]))
        print(f"  {r + y0:4d} {z:6.3f} {edges[0]:+7.3f} {edges[-1]:+7.3f} {edges[-1] - edges[0]:6.3f}{spans}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reference", nargs="*", help="one sheet, or name=image for each view")
    p.add_argument("--height-m", type=float, help="intended height in metres")
    p.add_argument("--out", help="write the drafted spec here")
    p.add_argument("--bg-threshold", type=int, default=30)
    p.add_argument("--min-gap", type=int, default=20, help="background columns that separate views")
    p.add_argument("--min-width", type=int, default=20, help="ignore narrower column groups")
    p.add_argument("--pad", type=int, default=10, help="crop padding around each silhouette")
    p.add_argument("--check", metavar="SPEC", help="test an existing spec and its sheet")
    p.add_argument("--limit", type=float, default=0.95, help="overlap that --check tests for")
    p.add_argument("--spec", help="existing spec, for --profile")
    p.add_argument("--profile", help="view name to print row extents for")
    p.add_argument("--step", type=int, default=6)
    args = p.parse_args()
    if args.check:
        check(args)
    elif args.profile:
        if not args.spec:
            p.error("--profile needs --spec")
        profile(args)
    elif args.reference:
        draft(args)
    else:
        p.error("pass a reference image, --check SPEC, or --spec with --profile")


if __name__ == "__main__":
    main()
