#!/usr/bin/env python3
"""Free humanoid animation without an account.

anims.py search kaykit-adventurers|kaykit-skeletons|rocketbox ["words"]
anims.py get <source> <path from search> ... --out DIR
anims.py clips <file.glb|file.gltf> ...                  clips with length and moving bones, and the skeleton
anims.py add <file, zip or https address> --page URL --author NAME --licence CC0-1.0 --out DIR
anims.py check --out DIR"""
import argparse
import hashlib
import json
import struct
import urllib.parse
from pathlib import Path

import ledger

SOURCES = {  # name: (repository, branch, folder, ending, author, licence, licence text)
    "kaykit-adventurers": ("KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0", "main", "Characters/gltf/", ".glb", "Kay Lousberg", "CC0-1.0", "LICENSE.txt"),
    "kaykit-skeletons": ("KayKit-Game-Assets/KayKit-Character-Pack-Skeletons-1.0", "main", "Characters/gltf/", ".glb", "Kay Lousberg", "CC0-1.0", "LICENSE.txt"),
    "rocketbox": ("microsoft/Microsoft-Rocketbox", "master", "Assets/Animations/", ".fbx", "Microsoft Corporation, Rocketbox", "MIT", "LICENSE.md"),
}


def tree(source):
    repo, branch, folder, ending, *_ = SOURCES[source]
    data = json.loads(ledger.fetch(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1", 1 << 27))
    if data.get("truncated"):
        raise SystemExit(f"{source}: GitHub returned a part of the list only")
    files = {e["path"]: e for e in data["tree"] if e["type"] == "blob"}
    return files, [p for p in files if folder in p and p.endswith(ending)]


def search(source, words):
    files, clips = tree(source)
    need = words.lower().split()
    for path in sorted(clips):
        if all(w in "/".join(path.split("/")[-2:]).lower() for w in need):
            yield f"{path}  {files[path]['size'] // 1024} KB"


def get(source, paths, out):
    repo, branch, _, _, author, licence, text = SOURCES[source]
    files, clips = tree(source)
    unknown = [p for p in paths if p not in clips]
    if unknown:
        raise SystemExit(f"not in {source}: {', '.join(unknown)}; take the paths from `search`")
    for path in [*paths, text]:
        blob = ledger.fetch(f"https://raw.githubusercontent.com/{repo}/{branch}/{urllib.parse.quote(path)}")
        if hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest() != files[path]["sha"]:
            raise SystemExit(f"wrong checksum: {path}")
        name = "/".join(path.split("/")[-2:])     # Rocketbox tells the root motion by the folder
        ledger.store(out, source, {name: blob}, title=repo.split("/")[1], author=author, page=f"https://github.com/{repo}", licence=licence)


def gltf(path):
    if Path(path).suffix.lower() not in (".glb", ".gltf"):
        raise SystemExit(f"{path}: only .glb and .gltf; open FBX or BVH in Blender or in the engine")
    if not Path(path).is_file():
        raise SystemExit(f"no such file: {path}")
    blob = Path(path).read_bytes()
    if blob[:4] != b"glTF":
        return json.loads(blob)
    size, kind = struct.unpack("<I4s", blob[12:20])
    if kind != b"JSON":
        raise SystemExit(f"{path}: not a glTF 2.0 file")
    return json.loads(blob[20:20 + size])


def clips(path):
    data = gltf(path)
    nodes = data.get("nodes", [])
    for skin in data.get("skins", []):
        names = [nodes[j].get("name", str(j)) for j in skin["joints"]]
        yield f"skeleton {skin.get('name', '')}: {len(names)} bones: {', '.join(names[:8])}{', ...' if len(names) > 8 else ''}"
    for a in data.get("animations", []):
        ends = [data["accessors"][s["input"]].get("max", [0])[0] for s in a["samplers"]]
        moved = {c["target"].get("node") for c in a["channels"]}
        yield f"{a.get('name', '?')}  {max(ends, default=0):.2f} s  {len(moved)} bones"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("search")
    p.add_argument("source", choices=SOURCES)
    p.add_argument("words", nargs="*")
    p = commands.add_parser("get")
    p.add_argument("source", choices=SOURCES)
    p.add_argument("paths", nargs="+")
    p.add_argument("--out", required=True)
    p = commands.add_parser("clips")
    p.add_argument("files", nargs="+")
    ledger.common(commands)
    a = parser.parse_args()
    if a.command == "search":
        print("\n".join(search(a.source, " ".join(a.words))) or "nothing found")
    elif a.command == "get":
        get(a.source, a.paths, a.out)
    elif a.command == "clips":
        for f in a.files:
            print(f"== {f}")
            print("\n".join(clips(f)) or "no skeleton and no clips")
    ledger.run_common(a)


if __name__ == "__main__":
    main()
