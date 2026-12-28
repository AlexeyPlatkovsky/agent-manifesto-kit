"""Join the frames of render_glb_clips.py into one sheet: a row per clip, in the order printed.

  python3 join_clip_frames.py <frames_dir> <out.png>

Reads clips.json when it is there, so frames of an earlier run are left out; otherwise takes every <clip>_<i>.png.
"""
import json
from pathlib import Path
import re
import sys

CELL = 260


def rows(folder):
    """[(clip, [frame files])]"""
    manifest = folder / "clips.json"
    if manifest.is_file():
        return [(c["name"], [folder / f["file"] for f in c["frames"]]) for c in json.loads(manifest.read_text(encoding="utf-8"))["clips"]]
    found = {}
    for path in folder.glob("*_*.png"):
        match = re.match(r"(.+)_(\d+)\.png$", path.name)
        if match:
            found.setdefault(match[1], {})[int(match[2])] = path
    return [(name, [found[name][i] for i in sorted(found[name])]) for name in sorted(found)]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    if not folder.is_dir():
        sys.exit(f"ERROR: no such folder: {folder}")
    clips = rows(folder)
    if not clips:
        sys.exit(f"ERROR: no <clip>_<number>.png frames in {folder}")
    missing = [p.name for _, files in clips for p in files if not p.is_file()]
    if missing:
        sys.exit(f"ERROR: frames named in clips.json are missing: {', '.join(missing)}")
    try:
        from PIL import Image
    except ImportError:
        sys.exit("ERROR: Pillow is missing: python3 -m pip install Pillow")
    sheet = Image.new("RGB", (CELL * max(len(files) for _, files in clips), CELL * len(clips)), "white")
    for y, (_, files) in enumerate(clips):
        for x, path in enumerate(files):
            with Image.open(path) as frame:
                sheet.paste(frame.convert("RGB").resize((CELL, CELL)), (x * CELL, y * CELL))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out, [name for name, _ in clips])


if __name__ == "__main__":
    main()
