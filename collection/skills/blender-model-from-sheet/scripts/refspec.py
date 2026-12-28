"""Shared helpers for the image scripts (system Python 3 with Pillow and numpy).

A reference spec (ref_spec.json) maps each view of a sheet to a crop and a camera:

{
  "reference": "creature.png",         # path relative to the spec file
  "meters_per_px": 0.004,              # world size of one reference pixel
  "ground_px": 471.0,                  # image row (continuous coords) of the ground line
  "bg_threshold": 30,                  # summed RGB distance from the background colour
  "ignore_below_px": 475,              # optional: rows at or below this are labels, not model
  "views": {
    "front": {"crop": [0, 0, 600, 519], "camera": "front", "center_px": 299.5,
              "landmarks": {"crown": [299, 20], "knee.L": [340, 330]},
              "lines": {"brow": [[270, 60], [299, 55], [330, 60]]}},
    "right": {"crop": [600, 0, 850, 519], "camera": "right", "center_px": 727.0}
  }
}

camera is one of front | back | right | left (the model faces -Y, its left side is +X).
center_px is the image column that maps to world 0 on that view's horizontal axis.
landmarks and lines hold absolute pixels of the reference image; trace.py reads them.

Every key above "views" can also stand inside a view and then wins there: views that come as separate
images each carry their own "reference", "meters_per_px" and "ground_px". More optional view keys:
  "mask": "front_mask.png"        full-size image, white = model; replaces the background test
  "fill": true                    enclosed background-coloured areas belong to the model (line art, white
                                  model on white paper); "open": [[x, y], ...] marks real gaps inside it
  "sheet_limit": {"iou": 0.91, "reason": "arms are drawn in another pose"}
                                  the view cannot reach the acceptance limit; see compare.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CAMERAS = ("front", "back", "right", "left")
OPPOSITE = {"front": "back", "back": "front", "right": "left", "left": "right"}
# camera: (world axis across the image, sign of image-right along that axis)
ACROSS = {"front": ("x", 1), "back": ("x", -1), "right": ("y", -1), "left": ("y", 1)}
SHARED = ("reference", "meters_per_px", "ground_px", "bg_threshold", "ignore_below_px", "mask", "fill")
_images = {}


def load_spec(path):
    with open(path) as f:
        spec = json.load(f)
    base = os.path.dirname(os.path.abspath(path))
    if not spec.get("views"):
        raise SystemExit(f"{path}: 'views' is not set")
    for name, view in spec["views"].items():
        for key in SHARED:
            if key not in view and spec.get(key) is not None:
                view[key] = spec[key]
        for key in ("reference", "meters_per_px", "ground_px"):
            if view.get(key) is None:
                raise SystemExit(f"{path}: '{key}' is not set for view '{name}'")
        if view.get("camera") not in CAMERAS:
            raise SystemExit(f"{path}: view '{name}' needs camera in {CAMERAS}")
        if "center_px" not in view or len(view.get("crop", [])) != 4:
            raise SystemExit(f"{path}: view '{name}' needs crop [x0,y0,x1,y1] and center_px")
        view.setdefault("bg_threshold", 30)
        for key in ("reference", "mask"):
            if view.get(key):
                view[key] = os.path.join(base, view[key])
    return spec


def load_image(path):
    """RGB image, integer array and the alpha mask (None for an opaque image)."""
    if path not in _images:
        img, alpha = Image.open(path), None
        if "A" in img.getbands() or "transparency" in img.info:
            img = img.convert("RGBA")
            opaque = np.asarray(img)[..., 3] > 128
            if not opaque.all():
                alpha = opaque
                img = composite(img, (255, 255, 255))
        img = img.convert("RGB")
        _images[path] = img, np.asarray(img).astype(int), alpha
    return _images[path]


def background_colour(arr):
    """Median colour of the image border."""
    border = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
    return np.median(border, axis=0)


def foreground(path, threshold):
    """Model pixels of a whole image: its alpha channel, or the distance from the background colour."""
    _, arr, alpha = load_image(path)
    return alpha.copy() if alpha is not None else np.abs(arr - background_colour(arr)).sum(2) > threshold


def reference_crop(view):
    return load_image(view["reference"])[0].crop(tuple(view["crop"]))


def reference_mask(view):
    """Model mask of one view's crop, labels removed."""
    x0, y0, x1, y1 = view["crop"]
    if view.get("mask"):
        mask = np.asarray(Image.open(view["mask"]).convert("L")) > 127
        size = load_image(view["reference"])[0].size
        if mask.shape != size[::-1]:
            raise SystemExit(f"{view['mask']}: the mask must have the size of the reference, {size}")
    else:
        mask = foreground(view["reference"], view["bg_threshold"])
    cut = view.get("ignore_below_px")
    if cut is not None:
        mask = mask.copy()
        mask[int(cut):, :] = False
    mask = mask[y0:y1, x0:x1]
    if view.get("fill"):
        areas, labels = components(~mask)
        keep = {labels[y - y0, x - x0] for x, y in view.get("open", [])}
        mask = mask.copy()
        for number, area in enumerate(areas, 1):
            if not area["at_edge"] and number not in keep:
                mask[labels == number] = True
    return mask


def components(mask):
    """Connected areas of a mask, largest first, and an image of their numbers (0 = not in the mask)."""
    parent = []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    runs, above = [], []
    for y, row in enumerate(mask):
        steps = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0])))).tolist()
        current = []
        for a, b in zip(steps[::2], steps[1::2]):
            number = len(parent)
            parent.append(number)
            for pa, pb, other in above:
                if pa < b and a < pb:
                    parent[root(other)] = root(number)
            current.append((a, b, number))
            runs.append((y, a, b, number))
        above = current
    h, w = mask.shape
    found = {}
    for y, a, b, number in runs:
        area = found.setdefault(root(number), {"px": 0, "box": [a, y, b, y + 1], "at_edge": False})
        box = area["box"]
        area["px"] += b - a
        area["box"] = [min(box[0], a), box[1], max(box[2], b), y + 1]
        area["at_edge"] |= a == 0 or b == w or y in (0, h - 1)
    order = sorted(found, key=lambda key: -found[key]["px"])
    index = {key: i for i, key in enumerate(order, 1)}
    labels = np.zeros(mask.shape, int)
    for y, a, b, number in runs:
        labels[y, a:b] = index[root(number)]
    return [found[key] for key in order], labels


def outline(mask):
    """Pixels of the mask that touch the outside."""
    return mask & ~shrink(mask)


def shrink(mask, times=1):
    for _ in range(times):
        padded = np.pad(mask, 1)
        mask = mask & padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    return mask


def render_image(render_dir, view_name, size):
    """Load a transparent render, resized to the crop size when rendered at another scale."""
    img = Image.open(os.path.join(render_dir, f"{view_name}.png")).convert("RGBA")
    if img.size != size:
        img = img.resize(size, Image.LANCZOS)
    return img


def render_mask(img):
    return np.asarray(img)[..., 3] > 128


def composite(img, colour):
    bg = Image.new("RGBA", img.size, tuple(int(c) for c in colour) + (255,))
    bg.alpha_composite(img)
    return bg.convert("RGB")


def row_extents(mask):
    """Outermost filled column per row, or None for empty rows."""
    out = []
    for row in mask:
        xs = np.flatnonzero(row)
        out.append((int(xs[0]), int(xs[-1]) + 1) if xs.size else None)
    return out


def world(view, x, y):
    """Reference pixel to (world axis, metres along it, height above ground)."""
    axis, sign = ACROSS[view["camera"]]
    mpp = view["meters_per_px"]
    return axis, sign * (x - view["center_px"]) * mpp, (view["ground_px"] - y) * mpp


def draw_trace(img, view, box, zoom):
    """Draw the view's recorded lines and landmarks on an image that shows `box` magnified by `zoom`."""
    draw, font = ImageDraw.Draw(img), ImageFont.load_default(13)

    def place(point):
        return (point[0] - box[0]) * zoom, (point[1] - box[1]) * zoom

    for points in view.get("lines", {}).values():
        draw.line([place(p) for p in points], fill=(225, 40, 30), width=2)
    for name, point in view.get("landmarks", {}).items():
        x, y = place(point)
        draw.line([(x - 6, y), (x + 6, y)], fill=(20, 90, 230), width=2)
        draw.line([(x, y - 6), (x, y + 6)], fill=(20, 90, 230), width=2)
        draw.text((x + 8, y - 7), name, fill=(20, 90, 230), font=font, stroke_width=2, stroke_fill=(255, 255, 255))
    return img
