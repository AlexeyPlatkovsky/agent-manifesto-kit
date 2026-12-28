#!/usr/bin/env python3
"""Client for Mixamo's web API (unofficial: the calls the mixamo.com page makes).

  mixamo.py token                          is a token configured and fresh (local check, no network)
  mixamo.py check                          does Mixamo accept it (one request, prints no account data)
  mixamo.py raw GET|POST|PUT <path> [json] one call, prints status and body (for exploring)
  mixamo.py primary                        the account's current character
  mixamo.py search <words> [--limit N] [--character]   animations, or Mixamo's own characters, by name
  mixamo.py upload <model.fbx|obj|zip>     upload a character; prints its id and its bounds in marker space
  mixamo.py bounds <character-id>          bounds of an uploaded, not yet rigged character
  mixamo.py rig <character-id> <markers.json> [--lod ""|ThumbIndexRing|ThumbIndex|NoFingers]
  mixamo.py status <character-id>          needs_rigging | ready
  mixamo.py download <character-id> <product-id|exact name> <out.fbx> [--skin] [--in-place] [--fps 30]
      writes <out.fbx> and <out.fbx>.json (name, product id, settings, sha256); never overwrites a file

Every command accepts --token-file PATH. The token is taken from the first of: --token-file, the MIXAMO_TOKEN
environment variable (the token itself), the MIXAMO_TOKEN_FILE environment variable, ~/.config/mixamo/token.
A token file holds the raw bearer token or a line `token=...`. The token is never printed and is only sent to
mixamo.com. It lives about a day; a file's modification time says how old it is.
"""
import hashlib, json, math, mimetypes, os, re, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, uuid

API = "https://www.mixamo.com/api/v1"
DEFAULT_TOKEN_FILE = "~/.config/mixamo/token"
MAX_AGE_HOURS = 23
MARKERS = ("chin", "larm", "rarm", "lelbow", "relbow", "lknee", "rknee", "groin")
LODS = ("", "ThumbIndexRing", "ThumbIndex", "NoFingers")   # the page's labels: 65, 49, 41 and 25 joints
BAD_TOKEN = re.compile(r"(invalid[_ -](access[_ -])?token|token[_ -]expired|expired[_ -](access[_ -])?token)", re.I)

_token_flag = None   # --token-file, set by main
_token = None        # cached after the first read


def token_source(flag=None, env=None):
    """Where the token comes from: ("file", path) or ("env", "MIXAMO_TOKEN"). Never returns the token."""
    env = os.environ if env is None else env
    if flag:
        return "file", os.path.expanduser(flag)
    if env.get("MIXAMO_TOKEN", "").strip():
        return "env", "MIXAMO_TOKEN"
    return "file", os.path.expanduser(env.get("MIXAMO_TOKEN_FILE") or DEFAULT_TOKEN_FILE)


def parse_token(text):
    """The bearer token in a token file's text (raw, `token=...` or `Bearer ...`), or None."""
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line.split(".")[0]:
            line = line.split("=", 1)[1].strip()
        line = line.removeprefix("Bearer ").strip()
        return line or None
    return None


def file_age_hours(path, now=None):
    return ((time.time() if now is None else now) - os.path.getmtime(path)) / 3600


def load_token(flag=None, env=None, now=None):
    """(token, age in hours or None). Exits with TOKEN_MISSING / TOKEN_STALE; messages never contain the token."""
    env = os.environ if env is None else env
    kind, where = token_source(flag, env)
    if kind == "env":
        return env["MIXAMO_TOKEN"].strip().removeprefix("Bearer ").strip(), None
    if not os.path.isfile(where):
        sys.exit(f"TOKEN_MISSING: no token file at {where}; ask the user to save a fresh Mixamo token there "
                 "or to set MIXAMO_TOKEN_FILE")
    age = file_age_hours(where, now)
    if age > MAX_AGE_HOURS:
        sys.exit(f"TOKEN_STALE: {where} is {age:.1f} h old; ask the user to replace the token")
    with open(where, encoding="utf-8") as handle:
        token = parse_token(handle.read())
    if not token:
        sys.exit(f"TOKEN_MISSING: {where} holds no token")
    return token, age


def read_token():
    global _token
    if _token is None:
        _token = load_token(_token_flag)[0]
    return _token


def redact(text, token=None):
    """Text with every occurrence of the token replaced, for anything printed."""
    token = token if token is not None else _token
    return text.replace(token, "<redacted>") if token else text


def safe_output(text):
    """Text for a log or a reply: without the token and without the query of any link (export links are signed)."""
    return re.sub(r"""(https?://[^\s"'<>?]+)\?[^\s"'<>]*""", r"\1?<hidden>", redact(text).replace("\\/", "/"))


def api_url(path):
    """Absolute URL for an API path. The bearer token goes to mixamo.com only, never to another host."""
    if not path.startswith(("http://", "https://")):
        return API + ("" if path.startswith("/") else "/") + path
    parts = urllib.parse.urlsplit(path)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not (host == "mixamo.com" or host.endswith(".mixamo.com")):
        sys.exit(f"REFUSED: the token is only sent to https://*.mixamo.com, not {parts.scheme}://{host}")
    return path


def call(method, path, body=None, files=None, raw=False):
    url = api_url(path)
    headers = {"X-Api-Key": "mixamo2", "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
    data = None
    if files:
        boundary = uuid.uuid4().hex
        parts = []
        for name, value in (body or {}).items():
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        for name, filepath in files.items():
            ctype = mimetypes.guess_type(filepath)[0] or "application/octet-stream"
            with open(filepath, "rb") as handle:
                content = handle.read()
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{os.path.basename(filepath)}"\r\n'
                         f'Content-Type: {ctype}\r\n\r\n'.encode() + content + b"\r\n")
        data = b"".join(parts) + f"--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    request.add_unredirected_header("Authorization", "Bearer " + read_token())   # a redirect target never gets it
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            status, text = response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode("utf-8", "replace")
    except OSError as error:    # URLError and timeouts
        sys.exit(f"NETWORK_ERROR: {type(error).__name__} while contacting Mixamo; this says nothing about the token")
    if raw:
        return status, safe_output(text)
    if status == 401 or (status in (400, 403) and BAD_TOKEN.search(text)):
        sys.exit(f"TOKEN_REJECTED: Mixamo answered {status} (the token expired or is wrong); ask the user to replace it")
    if status >= 400:
        sys.exit(f"HTTP {status} {method} {safe_output(path)}: {safe_output(text)[:600]}")
    try:
        return json.loads(text) if text.strip() else {}
    except ValueError:
        sys.exit(f"MIXAMO_RESPONSE: {method} {safe_output(path)} did not answer with JSON; the API may have changed")


def monitor(character_id, what="job", timeout=600):
    start = time.time()
    while time.time() - start < timeout:
        state = call("GET", f"/characters/{character_id}/monitor")
        if state.get("status") == "completed":
            return state
        if state.get("status") == "failed":
            sys.exit(f"{what} failed: {safe_output(json.dumps(state))[:600]}")
        time.sleep(4)
    sys.exit(f"{what} timed out")


def search(words, limit=24, kind="Motion"):
    query = urllib.parse.urlencode({"page": 1, "limit": limit, "order": "", "type": kind, "query": words})
    return call("GET", f"/products?{query}").get("results", [])


def is_product_id(value):
    return len(value) == 36 and value.count("-") == 4


def product_by_name(name):
    """The id of the one animation with exactly this name; Mixamo has different animations with the same name."""
    results = search(name, 48)
    found = [r for r in results if r["name"].lower() == name.lower()]
    if len(found) == 1:
        return found[0]["id"]
    rows = "".join(f"\n  {r['id']} | {r['name']} | {r.get('description', '')}" for r in (found or results)[:12])
    sys.exit(f"{len(found)} animations are called {name!r}; choose one by its id:{rows or ' nothing similar found'}")


def save_fbx(link, out):
    """Download to a temporary file, check that it is FBX, then put it in place. Returns its sha256."""
    if not isinstance(link, str) or not link.startswith("https://"):
        sys.exit("EXPORT_ERROR: Mixamo returned no download link")
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    temporary, digest = None, hashlib.sha256()
    try:    # a signed link; no token is sent with it
        with urllib.request.urlopen(link, timeout=120) as source, \
                tempfile.NamedTemporaryFile(dir=folder, delete=False) as target:
            temporary = target.name
            chunk = source.read(1 << 16)
            if not chunk.startswith((b"Kaydara FBX Binary", b"; FBX")):
                sys.exit("EXPORT_ERROR: the download is not an FBX file; nothing saved")
            while chunk:
                digest.update(chunk)
                target.write(chunk)
                chunk = source.read(1 << 16)
        os.chmod(temporary, 0o644)
        os.replace(temporary, out)
        temporary = None
    except OSError as error:
        sys.exit(f"DOWNLOAD_ERROR: {type(error).__name__}; nothing saved")
    finally:
        if temporary:
            os.unlink(temporary)
    return digest.hexdigest()


def download_animation(character_id, product, out, skin=False, in_place=False, fps=30):
    if fps <= 0:
        sys.exit("--fps must be positive")
    for path in (out, out + ".json"):
        if os.path.exists(path):
            sys.exit(f"{path} exists; choose another name")
    if not is_product_id(product):
        product = product_by_name(product)
    detail = call("GET", f"/products/{product}?similar=0&character_id={character_id}")
    gms = detail["details"]["gms_hash"]
    gms["params"] = ",".join(str(p[1]) for p in gms["params"])
    gms["overdrive"] = 0
    if in_place and "inplace" in gms:
        gms["inplace"] = True
    body = {"character_id": character_id, "gms_hash": [gms], "product_name": detail["name"], "type": "Motion",
            "preferences": {"format": "fbx7_2019", "skin": "true" if skin else "false", "fps": str(fps), "reducekf": "0"}}
    call("POST", "/animations/export", body)
    result = monitor(character_id, "export")
    record = {"source": "Mixamo", "name": detail["name"], "product_id": product, "character_id": character_id, "fps": fps,
              "skin": bool(skin), "in_place": gms.get("inplace"), "sha256": save_fbx(result.get("job_result"), out)}
    with open(out + ".json", "w", encoding="utf-8") as handle:
        handle.write(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    return detail["name"], gms.get("inplace")


def bounds(character_id):
    for asset in call("GET", f"/characters/{character_id}/assets/unrigged/verold.json"):
        box = asset.get("payload", {}).get("boundingbox")
        if box and "modelData" in asset["payload"]:
            return box
    sys.exit("no bounding box in the unrigged asset")


def upload(path):
    job = call("POST", "/characters", files={"file": path})
    monitor(job["uuid"], "upload")
    return job["uuid"]


def rig_inputs(markers, lod=""):
    """The rigging_inputs body for eight [x, y] markers in the uploaded model's space."""
    if not isinstance(markers, dict):
        sys.exit("markers must be an object: {name: [x, y]}")
    missing = [m for m in MARKERS if m not in markers]
    if missing:
        sys.exit(f"markers missing: {missing}")
    for name in MARKERS:
        pair = markers[name]
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(
                type(n) in (int, float) and math.isfinite(n) for n in pair):
            sys.exit(f"marker {name} must be two finite numbers [x, y]")
    if lod not in LODS:
        sys.exit(f"--lod must be one of {list(LODS)}")
    inputs = {m: {"x": markers[m][0], "y": markers[m][1], "z": 0} for m in MARKERS}
    inputs.update({"orientation": {"x": 0, "y": 0, "z": 0, "w": 1}, "symmetric": True, "for": "both", "skeleton-lod": lod})
    return inputs


def rig(character_id, markers, lod=""):
    call("PUT", f"/characters/{character_id}/rig", {"rigging_inputs": rig_inputs(markers, lod)})
    monitor(character_id, "rig")
    status = call("GET", f"/characters/{character_id}")["status"]
    if status != "ready":
        sys.exit(f"rig finished but the character is {status}: move the markers and try again")
    return status


def main(argv):
    global _token_flag, _token
    _token = None
    args = list(argv)
    flag = lambda name: name in args and (args.remove(name) or True)
    def option(name, default):
        if name in args:
            i = args.index(name)
            if i + 1 >= len(args):
                sys.exit(f"{name} needs a value")
            value = args[i + 1]; del args[i:i + 2]; return value
        return default
    _token_flag = option("--token-file", None)
    if not args:
        sys.exit(__doc__)
    command, args = args[0], args[1:]
    if command == "token":
        kind, where = token_source(_token_flag)
        _, age = load_token(_token_flag)
        if kind == "env":
            print("TOKEN_OK: from MIXAMO_TOKEN (age unknown; a 401 means it expired)")
        else:
            print(f"TOKEN_OK: {where} is {age:.1f} h old")
    elif command == "raw":
        status, text = call(args[0], args[1], json.loads(args[2]) if len(args) > 2 else None, raw=True)
        print(status); print(text[:6000])
    elif command == "check":
        call("GET", "/characters/primary")
        print("TOKEN_OK: Mixamo accepted it")
    elif command == "primary":
        character = call("GET", "/characters/primary")
        print(json.dumps({k: v for k, v in character.items() if k in (
            "id", "uuid", "name", "status", "type", "primary_character_id", "primary_character_name")}, indent=1))
    elif command == "upload":
        cid = upload(args[0]); print("character", cid); print("bounds", json.dumps(bounds(cid)))
    elif command == "bounds":
        print(json.dumps(bounds(args[0])))
    elif command == "status":
        print(call("GET", f"/characters/{args[0]}")["status"])
    elif command == "rig":
        lod = option("--lod", "")
        with open(args[1], encoding="utf-8") as handle:
            print(rig(args[0], json.load(handle), lod))
    elif command == "search":
        limit, kind = int(option("--limit", 24)), "Character" if flag("--character") else "Motion"
        for r in search(" ".join(args), limit, kind):
            print(r["id"], "|", r["name"], "|", r.get("description", ""))
    elif command == "download":
        skin, in_place, fps = flag("--skin"), flag("--in-place"), int(option("--fps", 30))
        name, inplace = download_animation(args[0], args[1], args[2], skin, in_place, fps)
        print(f"saved {args[2]} ({name}, in place: {inplace}, {os.path.getsize(args[2])} bytes)")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
