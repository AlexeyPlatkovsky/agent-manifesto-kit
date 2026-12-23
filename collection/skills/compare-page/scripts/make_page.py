#!/usr/bin/env python3
"""make_page.py SPEC.json PAGE_DIR: build a comparison page and print the measured facts."""
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

MADE_BY = "compare-page"
LIB = "compare-page-lib"  # beside the page folder, shared by all pages
MARKER = ".made-by-compare-page"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
LABELS = {
    "ru": {"triangles": "Треугольники", "vertices": "Вершины", "materials": "Материалы", "textures": "Текстуры",
           "clips": "Анимации", "size": "Размер", "length": "Длительность", "fps": "Кадров в секунду", "file": "Файл",
           "none": "нет", "sec": "с", "kb": "КБ", "mb": "МБ"},
    "en": {"triangles": "Triangles", "vertices": "Vertices", "materials": "Materials", "textures": "Textures",
           "clips": "Animations", "size": "Size", "length": "Length", "fps": "Frames per second", "file": "File",
           "none": "none", "sec": "s", "kb": "KB", "mb": "MB"},
}


def number(value, lang):
    text = f"{value:,}" if isinstance(value, int) else f"{value:,.1f}"
    return text.replace(",", "\u00a0").replace(".", ",") if lang == "ru" else text


def image_size(source):
    if Image is None:
        return None
    try:
        with Image.open(source) as image:
            turned = image.getexif().get(274, 1) >= 5  # browsers apply the EXIF rotation
            return image.size[::-1] if turned else image.size
    except OSError:  # SVG and other formats Pillow cannot read
        return None


def owned(page):
    try:
        data = json.loads((page / "data.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("madeBy") == MADE_BY


def model_facts(path, words, lang):
    import io
    data = path.read_bytes()
    if data[:4] != b"glTF":
        sys.exit(f"{path}: not a binary glTF (.glb) file")
    length = struct.unpack("<I", data[12:16])[0]
    gltf, body = json.loads(data[20:20 + length]), 20 + length + 8
    packed = {"KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_texture_basisu"} & set(gltf.get("extensionsRequired", []))
    if packed:
        sys.exit(f"{path}: uses {', '.join(packed)}; export it without compression")
    if any("uri" in part and not part["uri"].startswith("data:") for part in gltf.get("images", []) + gltf.get("buffers", [])):
        sys.exit(f"{path}: keeps textures or geometry in other files; export one self-contained .glb")
    accessors, triangles, vertices = gltf.get("accessors", []), 0, 0
    for node in gltf.get("nodes", []):  # a mesh used by several nodes is drawn several times
        if "mesh" not in node:
            continue
        for part in gltf["meshes"][node["mesh"]]["primitives"]:
            count = accessors[part["attributes"]["POSITION"]]["count"]
            corners = accessors[part["indices"]]["count"] if "indices" in part else count
            mode = part.get("mode", 4)
            triangles += corners // 3 if mode == 4 else max(corners - 2, 0) if mode in (5, 6) else 0
            vertices += count
    sizes = []
    for image in gltf.get("images", []):
        view = gltf["bufferViews"][image["bufferView"]] if "bufferView" in image else None
        if view:
            start = body + view.get("byteOffset", 0)
            size = image_size(io.BytesIO(data[start:start + view["byteLength"]]))
            sizes.append("×".join(map(str, size)) if size else "?")
        else:
            sizes.append("?")
    return {words["triangles"]: number(triangles, lang), words["vertices"]: number(vertices, lang),
            words["materials"]: number(len(gltf.get("materials", [])), lang),
            words["textures"]: ", ".join(sizes) or words["none"],
            words["clips"]: number(len(gltf.get("animations", [])), lang)}, None


def image_facts(path, words, lang):
    size = image_size(path)
    return ({words["size"]: f"{size[0]}×{size[1]}"} if size else {}), size


def video_facts(path, words, lang):
    if not shutil.which("ffprobe"):
        return {}, None
    done = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=width,height,avg_frame_rate:stream_side_data=rotation:format=duration", "-of", "json", str(path)],
                          capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{path}: ffprobe failed: {done.stderr.strip()}")
    info = json.loads(done.stdout)
    if not info.get("streams"):
        sys.exit(f"{path}: no video stream")
    stream = info["streams"][0]
    size = (stream["width"], stream["height"])
    if any(abs(int(side.get("rotation", 0))) % 180 == 90 for side in stream.get("side_data_list", [])):
        size = size[::-1]
    facts = {words["size"]: f"{size[0]}×{size[1]}"}
    up, down = map(int, stream["avg_frame_rate"].split("/"))
    if up and down:
        facts[words["fps"]] = number(up / down, lang)
    if "duration" in info.get("format", {}):  # a recorded stream may have none
        facts[words["length"]] = f"{number(float(info['format']['duration']), lang)} {words['sec']}"
    return facts, size


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec_path, page = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if page.exists() and any(page.iterdir()) and not owned(page):
        sys.exit(f"{page} holds files this script did not make; pick another folder")
    lang = spec.setdefault("lang", "en")
    if lang not in LABELS:
        sys.exit(f"lang must be one of {', '.join(LABELS)}")
    words, copies = LABELS[lang], []
    readers = {"model": model_facts, "image": image_facts, "video": video_facts}
    for g, group in enumerate(spec["groups"]):
        if group.get("type") not in readers:
            sys.exit(f"group {g}: type must be model, image or video")
        items, sizes = group["items"], set()
        group.setdefault("modes", ["cards", "slider"] if len(items) > 1 else ["cards"])
        modes = group["modes"]
        if not isinstance(modes, list) or not modes or any(mode not in ("cards", "slider") for mode in modes):
            sys.exit(f'group {g}: modes must be a list with "cards", "slider" or both')
        pair = group.setdefault("pair", [0, 1])
        if "slider" in group["modes"] and (len(items) < 2 or not all(0 <= i < len(items) for i in pair)):
            sys.exit(f"group {g}: the slider needs two items and a valid pair")
        print(f"\n{group.get('title', group['type'])}")
        for i, item in enumerate(group["items"]):
            source = (spec_path.parent / Path(item["file"]).expanduser()).resolve()
            if not source.is_file():
                sys.exit(f"missing file: {source}")
            facts, size = readers[group["type"]](source, words, lang)
            if size:  # an unknown size is no evidence of a mismatch
                sizes.add(size)
            weight = source.stat().st_size / 1024
            facts[words["file"]] = f"{number(weight, lang)} {words['kb']}" if weight < 1024 else f"{number(weight / 1024, lang)} {words['mb']}"
            item["facts"] = {**facts, **item.get("facts", {})}
            item["file"] = f"media/{g}_{i}{source.suffix.lower()}"
            copies.append((source, item["file"]))
            print(f"  {item['name']}: " + "; ".join(f"{k} {v}" for k, v in item["facts"].items()))
        if "slider" in group["modes"] and len(sizes) > 1:
            print("  WARNING: sizes differ, so the slider may not line up")
    if any(page in source.parents for source, _ in copies):
        sys.exit("a source file is inside the page folder; keep sources elsewhere")
    lib = page.parent / LIB
    models = any(group["type"] == "model" for group in spec["groups"])
    if models and lib.exists() and not (lib / MARKER).exists():
        sys.exit(f"{lib} holds files this script did not make; pick another page folder")
    shutil.rmtree(page / "media", ignore_errors=True)
    (page / "media").mkdir(parents=True)
    for source, target in copies:
        shutil.copyfile(source, page / target)
    for name in ("index.html", "app.js", "models.js"):
        shutil.copyfile(ASSETS / name, page / name)
    if models:
        shutil.copytree(ASSETS / "lib", lib, dirs_exist_ok=True)
        (lib / MARKER).touch()
    spec["madeBy"] = MADE_BY
    (page / "data.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\npage: {page / 'index.html'}")


main()
