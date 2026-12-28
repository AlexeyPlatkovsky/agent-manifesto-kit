"""Side-by-side magnified crop of the reference and the render for one region.

  python3 zoom.py ref_spec.json RENDERDIR front 240,20,360,130 --out head_front.png [--zoom 4] [--trace]

The region is x0,y0,x1,y1 in reference image pixels and must lie inside the view's crop.
--trace draws the lines and landmarks recorded in the spec on both halves, so an inner line that sits
in the wrong place on the model shows at once. RENDERDIR may be - to magnify the reference alone,
for example to read off landmark pixels before there is a model.
Render at --scale 2 or more in render_views.py for sharper detail; the crop is resampled
from whatever resolution the render has.
"""
import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refspec import background_colour, composite, draw_trace, load_image, load_spec  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("spec")
    p.add_argument("render_dir")
    p.add_argument("view")
    p.add_argument("region")
    p.add_argument("--out", required=True)
    p.add_argument("--zoom", type=int, default=4)
    p.add_argument("--trace", action="store_true")
    args = p.parse_args()
    spec = load_spec(args.spec)
    view = spec["views"][args.view]
    ref, arr, _ = load_image(view["reference"])
    cx0, cy0, cx1, cy1 = view["crop"]
    x0, y0, x1, y1 = (int(v) for v in args.region.split(","))
    if not (cx0 <= x0 < x1 <= cx1 and cy0 <= y0 < y1 <= cy1):
        raise SystemExit(f"region {args.region} is outside the {args.view} crop {[cx0, cy0, cx1, cy1]}")
    w, h = (x1 - x0) * args.zoom, (y1 - y0) * args.zoom
    halves = [ref.crop((x0, y0, x1, y1))]
    if args.render_dir != "-":
        ren = composite(Image.open(os.path.join(args.render_dir, f"{args.view}.png")).convert("RGBA"), background_colour(arr))
        sx, sy = ren.size[0] / (cx1 - cx0), ren.size[1] / (cy1 - cy0)
        halves.append(ren.crop((round((x0 - cx0) * sx), round((y0 - cy0) * sy), round((x1 - cx0) * sx), round((y1 - cy0) * sy))))
    out = Image.new("RGB", (w * len(halves) + 10 * (len(halves) - 1), h), (20, 20, 20))
    for i, half in enumerate(halves):
        half = half.resize((w, h), Image.LANCZOS)
        out.paste(draw_trace(half, view, (x0, y0), args.zoom) if args.trace else half, (i * (w + 10), 0))
    out.save(args.out)
    print(f"{'reference | render' if len(halves) == 2 else 'reference'} -> {args.out}")


if __name__ == "__main__":
    main()
