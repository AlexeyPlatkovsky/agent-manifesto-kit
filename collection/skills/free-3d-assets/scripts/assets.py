#!/usr/bin/env python3
"""Free PBR textures, HDRI skies and models without an account.

assets.py search polyhaven textures|hdris|models "words"
assets.py search ambientcg "words"
assets.py get polyhaven <name> --res 2k [--maps Diffuse,nor_gl,arm] --out DIR
assets.py get ambientcg <Name> --res 2k --out DIR
assets.py add <file or https address> --page URL --author NAME --licence MIT --out DIR
assets.py check --out DIR"""
import argparse
import hashlib
import json
import re
import urllib.parse

import ledger

HAVEN = "https://api.polyhaven.com"
KINDS = {0: "hdris", 1: "textures", 2: "models"}


def data(url):
    return json.loads(ledger.fetch(url, 1 << 27))


def search_polyhaven(kind, words):
    need = words.lower().split()
    rows = []
    for name, a in data(f"{HAVEN}/assets?type={kind}").items():
        text = " ".join([name, a["name"], *a.get("tags", []), *a.get("categories", [])]).lower()
        if all(w in text for w in need):
            rows.append((-a.get("download_count", 0), name, a))
    for _, name, a in sorted(rows, key=lambda r: r[:2])[:25]:
        size = a.get("dimensions")
        yield f"{name}  ({', '.join(a.get('tags', [])[:6])}){f'  {size[0] / 1000:g} m wide' if size else ''}"


def search_ambientcg(words):
    query = urllib.parse.urlencode({"q": words, "limit": 25, "sort": "popular", "include": "type,technique,dimensions"})
    for a in data(f"https://ambientcg.com/api/v3/assets?{query}")["assets"]:
        size = (a.get("dimensions") or {}).get("width")     # centimetres, 0 when unknown
        yield f"{a['id']}  {a['type']}, {a['technique']}{f', {size / 100:g} m wide' if size else ''}"


def get_polyhaven(name, res, maps, out):
    if not re.fullmatch(r"\w+", name):
        raise SystemExit("polyhaven wants the name from its address")
    info, tree = data(f"{HAVEN}/info/{name}"), data(f"{HAVEN}/files/{name}")
    kind = KINDS[info["type"]]

    def size(part):
        if res not in tree[part]:
            raise SystemExit(f"{name}: {part} has {', '.join(sorted(tree[part]))}, not {res}")
        return tree[part][res]

    if kind == "hdris":
        entry = size("hdri")["hdr"]
        wanted = {entry["url"].rsplit("/", 1)[1]: entry}
    elif kind == "models":
        entry = size("gltf")["gltf"]
        wanted = {entry["url"].rsplit("/", 1)[1]: entry, **entry.get("include", {})}
    else:
        missing = [m for m in maps if m not in tree]
        if missing:
            raise SystemExit(f"{name}: no {', '.join(missing)}; it has {', '.join(k for k in tree if k not in ('blend', 'gltf', 'mtlx'))}")
        picks = [size(m) for m in maps]
        picks = [p.get("jpg") or p.get("png") or p["exr"] for p in picks]
        wanted = {p["url"].rsplit("/", 1)[1]: p for p in picks}
    files = {}
    for rel, entry in wanted.items():
        files[rel] = ledger.fetch(entry["url"])
        if hashlib.md5(files[rel]).hexdigest() != entry["md5"]:
            raise SystemExit(f"wrong checksum: {entry['url']}")
    ledger.store(out, name, files, title=info["name"], author=", ".join(info["authors"]), page=f"https://polyhaven.com/a/{name}", licence="CC0-1.0")


def get_ambientcg(name, res, out):
    if not re.fullmatch(r"\w+", name):
        raise SystemExit("ambientcg wants the name from its address")
    blob = ledger.fetch(f"https://ambientcg.com/get?file={name}_{res.upper()}-JPG.zip")
    if blob[:2] != b"PK":
        raise SystemExit(f"{name}: no archive for {res.upper()}-JPG; look at https://ambientcg.com/a/{name}")
    files = {n: b for n, b in ledger.unzip(blob, (".jpg", ".png")).items() if n != f"{name}.png"}   # the ball is a preview
    ledger.store(out, name, files, title=name, author="ambientCG (Lennart Demes)", page=f"https://ambientcg.com/a/{name}", licence="CC0-1.0")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("search")
    p.add_argument("source", choices=("polyhaven", "ambientcg"))
    p.add_argument("words", nargs="+", help="for polyhaven the kind comes first")
    p = commands.add_parser("get")
    p.add_argument("source", choices=("polyhaven", "ambientcg"))
    p.add_argument("names", nargs="+")
    p.add_argument("--res", default="2k", type=str.lower, choices=("1k", "2k", "4k", "8k"))
    p.add_argument("--maps", default="Diffuse,nor_gl,arm")
    p.add_argument("--out", required=True)
    ledger.common(commands)
    a = parser.parse_args()
    if a.command == "search":
        if a.source == "polyhaven":
            if a.words[0] not in KINDS.values():
                parser.error("say textures, hdris or models before the words")
            lines = list(search_polyhaven(a.words[0], " ".join(a.words[1:])))
        else:
            lines = list(search_ambientcg(" ".join(a.words)))
        print("\n".join(lines) or "nothing found")
    elif a.command == "get":
        for n in a.names:
            get_polyhaven(n, a.res, a.maps.split(","), a.out) if a.source == "polyhaven" else get_ambientcg(n, a.res, a.out)
    ledger.run_common(a)


if __name__ == "__main__":
    main()
