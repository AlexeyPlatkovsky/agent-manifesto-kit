"""Sheets and renders of a small box creature, drawn with Pillow: python3 blender-model-from-sheet-images.py OUTDIR"""
import json
import os
import sys

from PIL import Image, ImageDraw

out = sys.argv[1]
SCALE, GROUND = 250, 500  # pixels per metre, ground row
SKIN, LEG = (150, 60, 40), (120, 50, 30)
# (x0, x1, z0, z1, colour): front as seen by the viewer; the model's left arm is on the right of the image
FRONT = {"body": (-.3, .3, .6, 1.4, SKIN), "head": (-.16, .16, 1.4, 1.8, SKIN), "leg_l": (.04, .24, 0, .6, LEG),
         "leg_r": (-.24, -.04, 0, .6, LEG), "arm_l": (.3, .8, 1.1, 1.26, SKIN), "arm_r": (-.8, -.3, 1.1, 1.26, SKIN)}
SIDE = {"body": (-.2, .2, .6, 1.4, SKIN), "head": (-.12, .28, 1.4, 1.8, SKIN), "leg": (-.12, .12, 0, .6, LEG)}


def boxes(draw, centre, parts):
    for x0, x1, z0, z1, colour in parts.values():
        draw.rectangle([centre + round(x0 * SCALE), GROUND - round(z1 * SCALE),
                        centre + round(x1 * SCALE) - 1, GROUND - round(z0 * SCALE) - 1], fill=colour)


def sheet(name, back=FRONT):
    img = Image.new("RGB", (1300, 560), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    for centre, parts in ((300, FRONT), (640, SIDE), (1000, back)):
        boxes(draw, centre, parts)
    for x, label in ((280, "FRONT"), (620, "RIGHT"), (980, "BACK")):
        draw.text((x, 525), label, fill=(0, 0, 0))
    img.save(os.path.join(out, name))


views = {
    "front": {"crop": [90, 20, 510, 515], "camera": "front", "center_px": 300,
              "landmarks": {"crown": [300, 50], "shoulder.L": [375, 205], "hip.L": [335, 350]},
              "lines": {"neck": [[260, 150], [340, 150]]}},
    "right": {"crop": [570, 20, 730, 515], "camera": "right", "center_px": 640,
              "landmarks": {"crown": [640, 50], "shoulder.L": [640, 205], "hip.L": [640, 350]}, "lines": {}},
    "back": {"crop": [790, 20, 1210, 515], "camera": "back", "center_px": 1000,
             "landmarks": {"crown": [1000, 50]}, "lines": {}},
}
spec = {"reference": "sheet.png", "meters_per_px": 1 / SCALE, "ground_px": GROUND, "views": views}


def write_spec(name, **changes):
    with open(os.path.join(out, name), "w") as f:
        json.dump({**spec, **changes}, f)


def renders(folder, change=lambda name, parts: parts, shift=0):
    """What render_views.py would write: the same boxes on a transparent crop."""
    os.makedirs(os.path.join(out, folder), exist_ok=True)
    for name, view in views.items():
        img = Image.new("RGBA", (1300, 560), (0, 0, 0, 0))
        boxes(ImageDraw.Draw(img), view["center_px"] + shift, change(name, dict(SIDE if name == "right" else FRONT)))
        img.crop(tuple(view["crop"])).save(os.path.join(out, folder, f"{name}.png"))


def without(*names):
    return lambda view, parts: {k: v for k, v in parts.items() if k not in names}


def long_arm(view, parts):
    if view == "front":
        parts["arm_l"] = (.3, 1.2, 1.1, 1.26, SKIN)
    return parts


os.makedirs(out, exist_ok=True)
sheet("sheet.png")
write_spec("spec.json")
renders("good", shift=1)
renders("off-centre", shift=9)
renders("no-head", without("head"))
renders("no-arm", lambda view, parts: without("arm_l")(view, parts) if view == "front" else parts)
renders("cut-off", long_arm)
renders("missing", shift=1)
os.remove(os.path.join(out, "missing", "back.png"))

# A back view in another pose: no model can match front and back at once.
sheet("bent.png", {**FRONT, "arm_l": (.3, .46, .7, 1.26, SKIN), "arm_r": (-.46, -.3, .7, 1.26, SKIN)})
write_spec("bent.json", reference="bent.png")
for name, limit in (("limited", {"iou": .9, "reason": "one arm is drawn in another pose"}), ("no-reason", {"iou": .9})):
    write_spec(f"{name}.json", views={**views, "front": {**views["front"], "sheet_limit": limit}})
write_spec("untraced.json", views={**views, "right": {**views["right"], "landmarks": {}}, "back": {
    k: v for k, v in views["back"].items() if k != "lines"}})
write_spec("disagree.json", views={**views, "right": {**views["right"], "landmarks": {
    **views["right"]["landmarks"], "shoulder.L": [640, 225]}}})

# The same creature as separate transparent images, and as a line drawing on white paper.
for name, view in (("front", "front"), ("right", "right")):
    img = Image.new("RGBA", (500, 540), (0, 0, 0, 0))
    boxes(ImageDraw.Draw(img), 250, SIDE if view == "right" else FRONT)
    img.save(os.path.join(out, f"{name}.png"))
line = Image.new("RGB", (1300, 560), (255, 255, 255))
draw = ImageDraw.Draw(line)
draw.rectangle([200, 100, 400, 499], outline=(0, 0, 0), width=2)
draw.rectangle([260, 200, 340, 300], outline=(0, 0, 0), width=2)
line.save(os.path.join(out, "line.png"))
crop = {"camera": "front", "crop": [150, 50, 450, 520], "center_px": 300}
write_spec("line.json", reference="line.png", views={"front": crop})
write_spec("line-filled.json", reference="line.png", views={"front": {**crop, "fill": True, "open": [[300, 250]]}})
