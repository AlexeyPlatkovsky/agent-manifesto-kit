"""Cross-section of exported part meshes: what was actually cut.

A solid check does not see a groove closed by a zero-thickness skin or a loose sheet inside a part; both are
obvious in a section. Works on the JSON written by solidkit.export ({"parts": {id: {verts, tris}}}).

    python section.py <zone.json> <x,y,z> <tx,ty,tz> <out.png> [half_field_m] [id_prefix ...]

Run it with the Python of the solids environment. half_field_m is a plain number, 0.08 when left out. The cutting
plane passes through the point, across the direction t (usually the direction of the seam). In the picture up is
the world vertical (world Y when t itself is vertical) and right is t x up; every part has its own colour, named in the legend.
Without id prefixes every part of the export is cut. Z is up. Exits 1 when the plane cuts nothing. Needs numpy and Pillow.
"""
import colorsys
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def cut(parts, p0, t, half):
    """Section segments as (part id, (u, v), (u, v)) in metres from p0."""
    up = np.array([0.0, 0.0, 1.0])
    v = up - t * (up @ t)
    v = v / np.linalg.norm(v) if np.linalg.norm(v) > 1e-6 else np.array([0.0, 1.0, 0.0])
    u = np.cross(t, v)
    out = []
    for pid, p in parts.items():
        verts, tris = np.array(p["verts"]), np.array(p["tris"])
        s = (verts - p0) @ t
        for tri in tris:
            ss = s[tri]
            if ss.min() > 0 or ss.max() < 0:
                continue
            pts = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if (ss[a] > 0) != (ss[b] > 0):
                    w = ss[a] / (ss[a] - ss[b])
                    pts.append(verts[tri[a]] + (verts[tri[b]] - verts[tri[a]]) * w)
            if len(pts) == 2:
                q = [((x - p0) @ u, (x - p0) @ v) for x in pts]
                if min(abs(q[0][0]), abs(q[1][0])) < 3 * half and min(abs(q[0][1]), abs(q[1][1])) < 3 * half:
                    out.append((pid, q[0], q[1]))
    return out


def main(argv):
    if len(argv) < 4:
        sys.exit(__doc__)
    path, point, tdir, out = argv[:4]
    rest = list(argv[4:])
    half = float(rest.pop(0)) if rest and rest[0].replace(".", "", 1).isdigit() else 0.08
    parts = json.load(open(path))["parts"]
    if rest:
        parts = {k: v for k, v in parts.items() if any(k.startswith(h) for h in rest)}
    p0 = np.array([float(c) for c in point.split(",")])
    t = np.array([float(c) for c in tdir.split(",")])
    segs = cut(parts, p0, t / np.linalg.norm(t), half)
    if not segs:
        sys.exit(f"SECTION: nothing cut at {point} across {tdir} within {half} m")
    names = sorted({s[0] for s in segs})
    col = {n: tuple(int(c * 255) for c in colorsys.hsv_to_rgb(i / max(len(names), 1), 0.75, 0.8))
           for i, n in enumerate(names)}
    size = 900
    im = Image.new("RGB", (size + 320, size), "white")
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.load_default(20)
    except TypeError:                    # Pillow before 10.1 has no sized default font
        font = ImageFont.load_default()
    px = lambda q: (size / 2 + q[0] / half * size / 2, size / 2 - q[1] / half * size / 2)
    for n, a, b in segs:
        d.line([px(a), px(b)], fill=col[n], width=3)
    d.rectangle([size, 0, size + 320, size], fill="white")
    d.text((size + 12, 12), f"field {2 * half * 100:.0f} cm", font=font, fill="black")
    for i, n in enumerate(names):
        d.rectangle([size + 12, 50 + i * 28, size + 32, 70 + i * 28], fill=col[n])
        d.text((size + 42, 48 + i * 28), n, font=font, fill="black")
    im.save(out)
    print("SECTION", out, "parts", len(names), "segments", len(segs))


if __name__ == "__main__":
    main(sys.argv[1:])
