"""Row-by-row silhouette edge differences for one view, in millimetres.

  python3 edges.py ref_spec.json RENDERDIR front [--step 6] [--tol-mm N]

For each sampled row: height above ground, how far the render's left and right edges sit
outside (+) or inside (-) the reference's, the width difference, and inner_mm: wrong width between
the outer edges, such as the gap between two legs or an arm and the body, with the pixel columns of
the sheet where it lies. Rows beyond --tol-mm are flagged with '!'; the default is 8 mm, or one pixel
of the sheet when that is larger. Use it to turn the red/blue overlay into concrete geometry corrections.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refspec import load_spec, reference_mask, render_image, render_mask, row_extents  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("spec")
    p.add_argument("render_dir")
    p.add_argument("view")
    p.add_argument("--step", type=int, default=6)
    p.add_argument("--tol-mm", type=float)
    args = p.parse_args()
    spec = load_spec(args.spec)
    view = spec["views"][args.view]
    x0, y0, x1, y1 = view["crop"]
    mm_per_px = view["meters_per_px"] * 1000
    tolerance = args.tol_mm if args.tol_mm is not None else max(8.0, round(mm_per_px, 1))
    want = reference_mask(view)
    have = render_mask(render_image(args.render_dir, args.view, (x1 - x0, y1 - y0)))
    ref, ren = row_extents(want), row_extents(have)

    print(f"{args.view}: + means the render extends beyond the reference")
    print("  row      z   left_mm  right_mm  width_mm  inner_mm")
    flagged = 0
    for r in range(0, len(ref), args.step):
        a, b = ref[r], ren[r]
        z = (view["ground_px"] - (r + y0 + 0.5)) * view["meters_per_px"]
        if a is None and b is None:
            continue
        if a is None or b is None:
            print(f"! {r + y0:4d} {z:6.3f}  {'render only' if a is None else 'reference only'}")
            flagged += 1
            continue
        left = (a[0] - b[0]) * mm_per_px
        right = (b[1] - a[1]) * mm_per_px
        c, d = max(a[0], b[0]), min(a[1], b[1])
        wrong = np.flatnonzero(want[r, c:d] ^ have[r, c:d])
        inner = wrong.size * mm_per_px
        where = f"  x {c + x0 + wrong[0]}..{c + x0 + wrong[-1]}" if wrong.size else ""
        mark = "!" if max(abs(left), abs(right), inner) > tolerance else " "
        flagged += mark == "!"
        print(f"{mark} {r + y0:4d} {z:6.3f} {left:+8.1f} {right:+9.1f} {left + right:+9.1f} {inner:9.1f}{where}")
    print(f"{flagged} row(s) beyond {tolerance:g} mm")


if __name__ == "__main__":
    main()
