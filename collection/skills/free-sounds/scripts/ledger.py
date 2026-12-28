"""List of downloaded files with source, author and licence: <folder>/credits.json, and CREDITS.md made from it.

The same file ships in free-sounds, free-3d-assets and free-animations; keep the copies identical."""
import datetime
import hashlib
import io
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from pathlib import Path, PurePosixPath

LICENCES = {  # name: (address of the text, what the user must know)
    "CC0-1.0": ("https://creativecommons.org/publicdomain/zero/1.0/", ""),
    "MIT": ("https://opensource.org/license/mit", "ship the licence text"),
    "CC-BY-3.0": ("https://creativecommons.org/licenses/by/3.0/", "credit the author in the product"),
    "CC-BY-4.0": ("https://creativecommons.org/licenses/by/4.0/", "credit the author in the product"),
    "Pixabay": ("https://pixabay.com/service/license-summary/", "do not pass on as separate files"),
}
PRODUCT = ("CC0-1.0", "MIT", "CC-BY-3.0", "CC-BY-4.0")      # a skill may allow more, see common()
MAX_BYTES = 1 << 30
AGENT = "agentkit-assets/3.0.0"     # Poly Haven asks for a name of our own; the kit version that last changed this file
BROWSER_ONLY = ("opengameart.org",)      # their robots.txt keeps AI agents out of the whole site
MEDIA = (".wav", ".ogg", ".mp3", ".flac", ".aif", ".aiff", ".jpg", ".jpeg", ".png", ".exr", ".hdr", ".tga",
         ".glb", ".gltf", ".bin", ".fbx", ".obj", ".mtl", ".bvh")
TEXTS = re.compile(r"(licen[cs]e|copying|notice|credits|readme)([._ -].*)?", re.I)      # kept from archives


def fetch(url, limit=MAX_BYTES, timeout=90):
    if urllib.parse.urlsplit(url).scheme != "https":
        raise SystemExit(f"only https addresses: {url}")
    host = (urllib.parse.urlsplit(url).hostname or "").rstrip(".")
    if any(host == site or host.endswith("." + site) for site in BROWSER_ONLY):
        raise SystemExit(f"{host} asks AI agents to stay out. The user saves the file in a browser; then `add` the file, not the address.")
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            blob = reply.read(limit + 1)
    except urllib.error.HTTPError as error:
        if error.code == 403:
            raise SystemExit(f"403, the site refuses scripts: {url}\nDownload it in a browser, then use `add`.")
        raise SystemExit(f"{error.code} {url}")
    except OSError as error:
        raise SystemExit(f"{url}: {error}")
    if len(blob) > limit:
        raise SystemExit(f"more than {limit} bytes: {url}")
    return blob


def safe(name):
    """A plain file or folder name, whatever a server or an archive says."""
    return re.sub(r"[^\w.\- ]", "_", Path(str(name).replace("\\", "/")).name).lstrip(".") or "file"


def load(root):
    path = Path(root) / "credits.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def store(root, folder, files, **row):
    """files: {relative name: bytes}. Writes them to <root>/<folder>/ and one row for each into the list."""
    root = Path(root)
    if row["licence"] not in LICENCES:
        raise SystemExit(f"licence {row['licence']!r} is not one of {', '.join(LICENCES)}")
    row = {k: v.strip() for k, v in row.items() if v and v.strip()}
    for key in ("title", "author", "page"):
        if key not in row:
            raise SystemExit(f"{folder}: no {key}; nothing written")
    if not files:
        raise SystemExit(f"{folder}: no usable files; nothing written")
    rows = {r["file"]: r for r in load(root)}
    targets = {}
    for name, blob in files.items():     # everything is checked before the first file is written
        path = root.joinpath(safe(folder), *[safe(p) for p in name.split("/")])
        rel, digest = path.relative_to(root).as_posix(), hashlib.sha256(blob).hexdigest()
        if rel.lower() in {t.lower() for t in targets}:
            raise SystemExit(f"two files would be called {rel}; nothing written")
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{path} exists with other content; nothing overwritten")
        if re.match(rb"\s*(<!doctype html|<html)", blob[:200], re.I):
            raise SystemExit(f"{name} is a web page, not a media file")
        old = rows.get(rel)
        if old and any(old.get(k) != row.get(k) for k in ("author", "page", "licence", "notice")):
            raise SystemExit(f"{rel} is already listed: {old['author']}, {old['licence']}, {old['page']}")
        targets[rel] = (path, blob, digest)
    for rel, (path, blob, digest) in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
        rows[rel] = {"file": rel, **row, "licence_url": LICENCES[row["licence"]][0],
                     "date": datetime.date.today().isoformat(), "sha256": digest}
    text = json.dumps(sorted(rows.values(), key=lambda r: r["file"]), indent=1, ensure_ascii=False)
    root.mkdir(parents=True, exist_ok=True)
    (root / "credits.json").write_text(text + "\n", encoding="utf-8")
    size = sum(len(b) for _, b, _ in targets.values())
    print(f"GOT {len(targets)} file(s), {size // 1024} KB, {row['licence']}, by {row['author']}: {root / safe(folder)}")


def unzip(blob, endings):
    """Files with these endings and the licence texts of an archive, in their folders: models point to their maps."""
    try:
        return _unzip(blob, endings)
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError, ValueError, RuntimeError) as error:   # RuntimeError: encrypted
        raise SystemExit(f"cannot unpack the archive (a web page, damaged or encrypted?): {error}")


def _unzip(blob, endings):
    out = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir() and not m.filename.startswith("__MACOSX")
                   and (m.filename.lower().endswith(tuple(endings)) or TEXTS.fullmatch(m.filename.rsplit("/", 1)[-1]))]
        if sum(m.file_size for m in members) > 4 * MAX_BYTES:
            raise SystemExit("the archive unpacks to more than 4 GB")
        for m in members:
            parts = [q for q in re.split(r"[/\\]+", m.filename) if q not in ("", ".", "..")]
            name = "/".join(parts)
            if name in out:
                raise SystemExit(f"the archive holds {name} twice")
            out[name] = archive.read(m)
    return out if any(n.lower().endswith(tuple(endings)) for n in out) else {}


def add(root, source, page, author, licence, name=None, notice=None):
    """A file that a browser saved, or a direct address. Of an archive the media files are kept."""
    if re.match(r"https?://", source):
        blob, base = fetch(source), urllib.parse.unquote(urllib.parse.urlsplit(source).path)
    else:
        path = Path(source).expanduser()
        if not path.is_file():
            raise SystemExit(f"no such file: {source}")
        blob, base = path.read_bytes(), path.name
    base = safe(base)
    files = unzip(blob, MEDIA) if base.lower().endswith(".zip") else {base: blob}
    if not files:
        raise SystemExit(f"no media files in {base}")
    store(root, name or Path(base).stem, files, title=Path(base).stem, author=author, page=page, licence=licence, notice=notice)


def inside(root, rel):
    """A listed path is relative and stays under root, also through links."""
    path = PurePosixPath(rel)
    return bool(path.parts) and not path.is_absolute() and ".." not in path.parts and (root / rel).resolve().is_relative_to(root.resolve())


def check(root, licences=PRODUCT):
    """Every file under root is on the list, unchanged and under an allowed licence; then CREDITS.md is written."""
    root = Path(root)
    rows, bad = load(root), []
    for r in rows:
        if not inside(root, r["file"]):
            bad.append(f"{r['file']}: outside the folder, not read")
            continue
        path = root / r["file"]
        if r.get("licence") not in licences:
            bad.append(f"{r['file']}: licence {r.get('licence')}")
        if not r.get("author") or not r.get("page"):
            bad.append(f"{r['file']}: no author or page")
        if not path.is_file():
            bad.append(f"{r['file']}: missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != r.get("sha256"):
            bad.append(f"{r['file']}: changed after the download")
    known = {r["file"] for r in rows} | {"credits.json", "CREDITS.md"}
    bad += [f"{p.relative_to(root).as_posix()}: not on the list" for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != ".DS_Store" and p.relative_to(root).as_posix() not in known]
    works = {}
    for r in rows:
        key = tuple(r.get(k, "") for k in ("title", "author", "page", "licence", "notice"))
        works[key] = works.get(key, 0) + 1
    cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    lines = ["# Credits", "", "| Work | Author | Licence | Files |", "| --- | --- | --- | --- |"]
    lines += [f"| [{cell(t)}]({p}) | {cell(a)}{'. ' + cell(c) if c else ''} | {l} | {n} |" for (t, a, p, l, c), n in sorted(works.items())]
    notes = {l: LICENCES[l][1] for *_, l, _ in works if l in LICENCES and LICENCES[l][1]}
    lines += [""] + [f"- {l}: {note} ({LICENCES[l][0]})." for l, note in sorted(notes.items())]
    if root.is_dir():
        (root / "CREDITS.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    for line in bad:
        print("BAD", line)
    print(f"{len(rows)} files, {len(works)} works, {len(bad)} problems")
    sys.exit(1 if bad or not rows else 0)


def common(commands, licences=PRODUCT):
    """`add` and `check` have the same arguments in every skill."""
    p = commands.add_parser("add", help="register a file saved by a browser, or fetch a direct https address")
    p.add_argument("source")
    p.add_argument("--page", required=True, help="page where the licence is written")
    p.add_argument("--author", required=True)
    p.add_argument("--licence", required=True, choices=licences)
    p.add_argument("--name", help="folder name")
    p.add_argument("--notice", help="credit line that the author asks for")
    p.add_argument("--out", required=True)
    p = commands.add_parser("check", help="compare the folder with its list and write CREDITS.md")
    p.add_argument("--out", required=True)


def run_common(a, licences=PRODUCT):
    if a.command == "add":
        add(a.out, a.source, a.page, a.author, a.licence, a.name, a.notice)
    elif a.command == "check":
        check(a.out, licences)
