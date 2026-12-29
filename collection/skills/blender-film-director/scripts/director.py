#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""director.py COMMAND [FILM] [options]      every step of a film, from an empty folder to the video. Run with: uv run director.py ...

  doctor                     what is installed, what is missing
  new NAME                   a new folder film-NAME with the starter film to learn from
  still FILM --at 3.2,hit    single pictures. A moment is a second of the film, a beat name, or SHOT:second
  looks FILM --at 3.2        the same moment in every look of shots.py, on one page          (step 2)
  poses FILM [--who hero]    all poses of a character on one page                            (step 3)
  light FILM --name lamp --at 3.2   the same picture with that light on and off              (step 3)
  board FILM                 the storyboard: one picture for every key of every shot         (step 4)
  animatic FILM              the whole film in quick grey, with shot names and time          (step 5)
  check FILM                 feet, camera, contact, size, line ... in numbers, no pictures   (steps 5 and 6)
  strip FILM --shot 03 [--every 2]   the frames of one shot side by side, to see the movement
  render FILM [--final] [--shots 02,03] [--look B] [--workers 2]   draft in half size, or the full film
  render FILM --shots 04 --layers line,lantern [--final]   the same frames in layers, then assembled (references/compositing.md)
  assemble FILM --shots 04 [--final]   the layers put together again after a change in layers.json, without a render
  cut FILM [--final]         frames + sound.json -> the video. Says which shots are from older code
  study VIDEO                cuts, shot lengths and rhythm of a reference clip (references/reference-video.md)
  sound FILM                 sound.json -> out/mix.wav
  open FILM --at 3.2         saves this moment as a .blend file, to look around by hand
Pictures of old code are never mixed in silently: every version of the code has its own folder. `clean FILM` deletes all but the newest."""
import argparse, concurrent.futures as cf, glob, hashlib, json, math, os, platform, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
# Settings of layers.json, {"all": {...}, "04": {...}}, with their neutral values. None: the value of the look.
SETTINGS = dict(line=1, lights={}, haze_max=None, haze=None, haze_near=1, rim=0, rim_color="#fff1d6", rim_from=[1, 1], rim_width=6, glow=0, glow_size=.03, trail=0, trail_frames=8)
QUALITY = {"look": (1280, 16), "board": (960, 10), "animatic": (640, 6), "draft": (960, 12), "final": (None, 32)}      # width, samples


def die(*a): print(*a, file=sys.stderr); sys.exit(1)


# ---------- Blender ----------
def blender():
    """$BLENDER, or the newest Blender this computer has."""
    if os.environ.get("BLENDER"): return os.environ["BLENDER"]
    c = [shutil.which("blender")] + glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender") + glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe") + glob.glob("/opt/blender*/blender") + glob.glob(os.path.expanduser("~/blender*/blender")); best = ((0,), None)
    for p in filter(None, c):
        try: v = tuple(map(int, re.search(r"Blender (\d+)\.(\d+)\.?(\d*)", subprocess.run([p, "--version"], capture_output=True, text=True, timeout=60).stdout).groups("0")))
        except Exception: continue
        if v > best[0]: best = (v, p)
    if not best[1]: die("Blender is missing. Get it from https://www.blender.org/download/ or set BLENDER=/path/to/blender")
    if best[0] < (5, 0): die(f"Blender {best[0]} is too old, this kit needs 5.0 or newer (tested with 5.2 and 5.3).")
    os.environ["BLENDER"] = best[1]; return best[1]


def run(film, mode, out, frames=(), quiet=False, workers=1, **job):
    """Start Blender with a job. Several workers draw every n-th frame each."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); frames = [f for f in frames]; parts = [frames[i::workers] for i in range(workers)] if frames else [[]]; procs = []; t = time.time()
    for i, part in enumerate(p for p in parts if p or not frames):
        j = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8"); json.dump(dict(film=str(film), mode=mode, out=str(out), frames=part, **job), j); j.close()
        procs.append((subprocess.Popen([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(HERE / "blender" / "run.py"), "--", j.name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"), j.name))
    bad = []

    def follow(k):
        p, name = procs[k]; tail = []; err = []
        for line in p.stdout:
            tail = (tail + [line.rstrip()])[-30:]
            if line.startswith("FILM| ERROR"): err.append(line[12:].rstrip())
            elif line.startswith("FILM| frame") and not quiet and k == 0:
                a = line.split(); done, n, sec = int(a[2]), int(a[3]), float(a[4]); print(f"  {done * len(procs)}/{n * len(procs)} frames, {sec / len(procs):.2f} s per frame, about {(n - done) * sec / 60:.1f} min left", flush=True)
        os.unlink(name)
        if p.wait(): bad.append("\n".join(err or tail))
    with cf.ThreadPoolExecutor(len(procs)) as ex: list(ex.map(follow, range(len(procs))))
    if bad: die("Blender stopped:\n" + bad[0])
    return time.time() - t


# ---------- the film folder ----------
def film_dir(x):
    p = Path(x).resolve(); p = p if p.is_dir() else Path(f"film-{x}").resolve()
    for f in ("world.py", "story.py", "shots.py"):
        if not (p / f).exists(): die(f"{p} is not a film: {f} is missing. Start one with: director.py new NAME")
    return p


def version(film):
    h = hashlib.sha1()
    for f in sorted([*film.glob("*.py"), film / "voice.words.json", *(HERE / "blender").rglob("*.py")]):
        if f.exists(): h.update(f.read_bytes())
    for f in sorted((film / "assets").rglob("*")) if (film / "assets").exists() else []:
        if f.is_file() and not {"sfx", "music", "voice"} & set(f.relative_to(film / "assets").parts[:-1]) and f.suffix.lower() not in (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aif", ".aiff", ".md", ".txt") and f.name != ".DS_Store": h.update(f"{f.name}{f.stat().st_size}".encode())      # a new sound, or its list of licences, doesn't change a picture
    return h.hexdigest()[:8]


def info(film):
    p = film / "out" / "info" / version(film)
    if not (p / "info.json").exists(): run(film, "info", p, quiet=True)
    return json.loads((p / "info.json").read_text())


def moments(film, text, I=None):
    I = I or info(film); out = []
    for x in filter(None, str(text).split(",")):
        x = x.strip(); n = sum(s["count"] for s in I["shots"])
        if ":" in x:
            a, b = x.split(":", 1); s = next((s for s in I["shots"] if s["name"] == a), None) or die(f"There is no shot {a}. Shots: {', '.join(s['name'] for s in I['shots'])}"); f = s["first"] + min(round(float(b) * I["fps"]), s["count"] - 1)
        elif re.fullmatch(r"[\d.]+", x): f = min(round(float(x) * I["fps"]), n - 1)
        elif x in I["beats"]: f = round(I["beats"][x][0] * I["fps"])
        else: die(f"There is no beat {x} in the picture. Beats: {', '.join(I['beats'])}")
        s = next(s for s in I["shots"] if s["first"] <= f < s["first"] + s["count"]); out.append((f, f"{s['name']}  {f / I['fps']:.2f} s" + (f"  {x}" if x in I["beats"] else "")))
    return out


def dims(I, q, look=None):
    w, n = QUALITY[q]; W, H = I["size"]; w = min(w or W, W); return [w // 2 * 2, round(w * H / W / 2) * 2], n


# ---------- pages of pictures ----------
def font(n): return ImageFont.load_default(size=n)
def sheet(files, out, columns=0, width=2400, notes=()):
    """files = [(path, label)] on one page, the label over the picture, the note under it."""
    k = columns or (1 if len(files) == 1 else 2 if len(files) <= 4 else 3 if len(files) <= 9 else 4 if len(files) <= 24 else 6); w = width // k; ims = [Image.open(p).convert("RGB") for p, _ in files]; h = round(w * ims[0].height / ims[0].width); foot = max(26, w // 16) if notes else 0; s = Image.new("RGB", (k * w, math.ceil(len(files) / k) * (h + foot)), "#17171b"); d = ImageDraw.Draw(s); f = font(max(15, w // 26))
    for i, (im, (_, label)) in enumerate(zip(ims, files)):
        x, y = i % k * w, i // k * (h + foot); s.paste(im.resize((w - 4, h - 4), Image.LANCZOS), (x + 2, y + 2)); d.text((x + 9, y + 6), label, fill="#ffe97a", font=f, stroke_width=2, stroke_fill="#000")
        if notes:
            n = notes[i]; g = font(max(12, w // 34)); 
            while n and d.textlength(n, font=g) > w - 16: n = n[:-2]
            d.text((x + 9, y + h + 3), n, fill="#c9c9d2", font=g)
    s.save(out, quality=88); print(f"{len(files)} pictures -> {out}")


# ---------- the 2D pass: speed lines, light around bright things, grain, bars ----------
def finish(args):
    path, look, label = args; im = Image.open(path).convert("RGB"); w, h = im.size; meta = json.loads(Path(str(path)[:-4] + ".json").read_text()) if Path(str(path)[:-4] + ".json").exists() else {}; a = np.asarray(im, "f4") / 255; r = np.random.default_rng(meta.get("frame", 0) * 7 + 1)
    if meta.get("rays"):                                       # on black they are white, on white black: so they always stay behind the figure
        cx, cy = meta["rays"][0] * w, meta["rays"][1] * h; k = Image.new("L", (w, h), 0); d = ImageDraw.Draw(k); far = math.hypot(w, h)
        for i in range(90):
            q = (i + r.random()) / 90 * 2 * math.pi; e = r.uniform(.002, .011) * 3; s = h * r.uniform(.24, .62); d.polygon([(cx + math.cos(q) * s, cy + math.sin(q) * s), (cx + math.cos(q - e) * far, cy + math.sin(q - e) * far), (cx + math.cos(q + e) * far, cy + math.sin(q + e) * far)], fill=255)
        k = np.asarray(k, "f4")[..., None] / 255; a = np.maximum(a, k) if meta["flash"] == 1 else np.minimum(a, 1 - k)
    if look and look["base"] != "clay" and not meta.get("flash"):
        if look["halation"]:
            y = a @ np.array([.3, .59, .11], "f4"); hot = a * np.clip((y - .72) / .28, 0, 1)[..., None]; s = Image.fromarray((np.clip(hot, 0, 1) * 255).astype("u1")).resize((w // 4, h // 4), Image.BILINEAR); from PIL import ImageFilter
            g = sum(np.asarray(s.filter(ImageFilter.GaussianBlur(h / 4 * z)).resize((w, h), Image.BILINEAR), "f4") / 255 for z in (.012, .045)) * np.array([1., .62, .45], "f4") * look["halation"]; a = 1 - (1 - a) * (1 - np.clip(g, 0, 1))
        if look["grain"]: n = r.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype("f4"); n = np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)); y = a.mean(2); a = a + (n * look["grain"] * (.35 + 1.3 * y * (1 - y) * 2))[..., None]
    if look and look.get("vignette") and look["base"] != "clay" and not meta.get("flash"): v, u = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype("f4"); a = a * (1 - look["vignette"] * np.clip((u * u * .62 + v * v * .50) ** .5 - .45, 0, 1) ** 1.5)[..., None]      # the corners step back
    if look and look["bars"]: b = int((h - w / look["bars"]) / 2) if look["bars"] > w / h else 0; c = int((w - h * look["bars"]) / 2) if look["bars"] < w / h else 0; a[:b] = 0; a[h - b:] = 0; a[:, :c] = 0; a[:, w - c:] = 0
    out = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("u1"))
    if label: d = ImageDraw.Draw(out); d.text((10, h - 26), label, fill="#ffe97a", font=font(16), stroke_width=2, stroke_fill="#000")
    return out.tobytes()


def polish(files, look):
    """The 2D pass for single pictures, in place."""
    for p in files: im = Image.open(p); Image.frombytes("RGB", im.size, finish((p, look, None))).save(p)


def video(files, fps, size, look, out, labels=None, sound=None, crf=16):
    w, h = size; cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"] + (["-i", str(sound), "-af", "apad", "-c:a", "aac", "-b:a", "224k"] if sound else [])
    cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-t", f"{len(files) / fps:.5f}", "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)]; p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with cf.ProcessPoolExecutor(max(os.cpu_count() - 2, 1)) as ex:
        for b in ex.map(finish, [(f, look, labels[i] if labels else None) for i, f in enumerate(files)], chunksize=4): p.stdin.write(b)
    p.stdin.close()
    if p.wait(): die("ffmpeg could not make the video.")
    n = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(out)], text=True).strip().strip(","))
    print(f"{out}: {n} frames, {n / fps:.2f} s, {os.path.getsize(out) / 1e6:.1f} MB", "" if n == len(files) else f"-> WRONG, there are {len(files)} pictures")


# ---------- commands ----------
def frame_path(film, q, look, shot, v, f): return film / "out" / "frames" / f"{q}-{look}" / shot / v / f"{f:04d}.png"


def draw_film(film, I, q, look, shots, workers):
    v = version(film); size, n = dims(I, q); todo = [(s["first"] + f, str(p)) for s in I["shots"] if not shots or s["name"] in shots for f in range(s["count"]) if not (p := frame_path(film, q, look, s["name"], v, f)).exists()]
    if todo: print(f"{len(todo)} frames, {size[0]}x{size[1]}, look {look}, {workers} Blender"); t = run(film, "frames", film / "out", todo, workers=min(workers, len(todo)), size=size, samples=n, look=look, quick=q != "final"); print(f"drawn in {t / 60:.1f} min")


def layer_path(film, q, look, shot, v, f): return film / "out" / "layers" / f"{q}-{look}" / shot / v / f"{f:04d}.exr"


def settings(film, I, look):
    """layers.json -> all settings of every shot, neutral where nothing is said."""
    p = film / "layers.json"; text = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; L = I["looks"][look]; names = [s["name"] for s in I["shots"]]
    for k, v in text.items():
        if k != "all" and k not in names: die(f"layers.json: there is no shot {k}")
        for x in v: x in SETTINGS or die(f"layers.json: there is no setting {x}. Settings: {', '.join(SETTINGS)}")
    base = {**SETTINGS, "haze_max": L["haze_max"], "haze": L["haze"]}
    return {n: {**base, **text.get("all", {}), **text.get(n, {}), "lights": {**text.get("all", {}).get("lights", {}), **text.get(n, {}).get("lights", {})}} for n in names}


def draw_layers(film, I, q, look, shots, names, workers):
    if q == "final" and I["looks"][look]["base"] == "soft" and I["blur"] > 1: die(f"Layers have no motion blur of {I['blur']} sub-frames. Render this film in one pass, or set blur=1.")
    v = version(film); size, n = dims(I, q); todo = []
    for s in I["shots"]:
        for f in range(s["count"]) if s["name"] in shots else ():
            p = layer_path(film, q, look, s["name"], v, f); j = p.with_suffix(".json"); have = json.loads(j.read_text())["layers"] if j.exists() else None
            if have is None or not set(names) <= set(have): todo.append((s["first"] + f, str(p), sorted({*names, *(have or [])})))
    if not todo: return
    names = todo[0][2]; print(f"{len(todo)} frames in layers, {size[0]}x{size[1]}, look {look}, {1 + len(names)} renders each")
    t = run(film, "frames", film / "out", [x[:2] for x in todo], workers=min(workers, len(todo)), size=size, samples=n, look=look, quick=q != "final", layers=names); print(f"drawn in {t / 60:.1f} min")


def assemble(film, I, q, look, shots, workers):
    v = version(film); size, _ = dims(I, q); S = settings(film, I, look); todo = []
    for s in I["shots"]:
        for f in range(s["count"]) if s["name"] in shots else ():
            p = layer_path(film, q, look, s["name"], v, f)
            if not p.with_suffix(".json").exists(): die(f"Shot {s['name']} has no complete layers of this code in {q}. Run: director.py render {film.name}{' --final' if q == 'final' else ''} --shots {s['name']} --layers base")
            todo.append((str(p), str(frame_path(film, q, look, s["name"], v, f)), S[s["name"]]))
    t = run(film, "assemble", film / "out", todo, workers=min(workers, len(todo)), size=size, look=I["looks"][look], quiet=True); print(f"{len(todo)} frames assembled in {t:.0f} s")


# ---------- a reference clip ----------
def study(path):
    """Cuts and movement of a video in numbers, and one page with the first, middle and last frame of every shot. Reads the clip only."""
    path = Path(path); path.is_file() or die(f"There is no video {path}"); w, h = 160, 90
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate,width,height", "-of", "json", str(path)]))["streams"]
    if not probe: die(f"{path} has no picture")
    a, b = map(int, probe[0]["avg_frame_rate"].split("/")); fps = a / b; raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-fps_mode", "passthrough", "-"], stdout=subprocess.PIPE, check=True).stdout
    x = np.frombuffer(raw, "u1").reshape(-1, h, w, 3).astype("f4"); n = len(x); d = np.r_[0, np.abs(np.diff(x, axis=0)).mean((1, 2, 3))] if n > 1 else np.zeros(1)
    around = np.array([np.median(np.delete(d[max(i - 6, 1):i + 7], min(i - 1, 6))) if n > 3 and i else 0 for i in range(n)]); cuts = [0] + [i for i in range(1, n) if d[i] > 18 and d[i] > 4 * around[i] + 4 and d[i] == d[max(i - 2, 0):i + 3].max()]
    out = Path.cwd() / f"study-{path.stem}"; out.mkdir(exist_ok=True); rows = []; files = []
    for k, (p, q) in enumerate(zip(cuts, cuts[1:] + [n]), 1):
        m = d[p + 1:q]; rows.append(dict(shot=k, start=round(p / fps, 2), seconds=round((q - p) / fps, 2), movement=round(float(m.mean()), 1) if len(m) else 0., strongest=round((p + 1 + int(m.argmax())) / fps, 2) if len(m) else round(p / fps, 2)))
        for name, f in (("start", p), ("middle", (p + q) // 2), ("end", q - 1)):
            file = out / f"{k:02d}-{name}.png"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(f - .25, 0) / fps:.4f}", "-i", str(path), "-frames:v", "1", str(file)], check=True)
            if file.exists(): files.append((file, f"{k:02d} {name}  {f / fps:.2f} s"))
    (out / "study.json").write_text(json.dumps(dict(video=path.name, fps=round(fps, 3), seconds=round(n / fps, 2), shots=rows), indent=1)); print(f"{n / fps:.2f} s, {fps:.3g} fps, {len(rows)} shots\nshot  start  seconds  movement  strongest at")
    for r in rows: print(f"{r['shot']:4d} {r['start']:6.2f} {r['seconds']:8.2f} {r['movement']:9.1f} {r['strongest']:8.2f}")
    sheet(files, out / "study.jpg", columns=3)


def complete(folder, count): return folder.is_dir() and all((folder / f"{f:04d}.png").exists() for f in range(count))


def newest(film, I, q, look):
    """The best frames for every shot: today's code if they are complete, else the newest complete version. Returns files and the names of old shots."""
    v = version(film); files, old = [], []
    for s in I["shots"]:
        box = film / "out" / "frames" / f"{q}-{look}" / s["name"]; full = [d for d in (box.iterdir() if box.exists() else []) if complete(d, s["count"])]
        if not full: die(f"Shot {s['name']} has no complete frames in {q}. Run: director.py render {film.name}{' --final' if q == 'final' else ''} --shots {s['name']}")
        d = next((d for d in full if d.name == v), None) or max(full, key=lambda d: d.stat().st_mtime); old += [s["name"]] if d.name != v else []; files += [d / f"{f:04d}.png" for f in range(s["count"])]
    return files, old


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command"); p.add_argument("film", nargs="?")
    for a in ("--at", "--look", "--name", "--who", "--shot", "--shots", "--layers"): p.add_argument(a)
    p.add_argument("--every", type=int, default=2); p.add_argument("--workers", type=int, default=2); p.add_argument("--final", action="store_true"); p.add_argument("--no-sound", action="store_true"); A = p.parse_args(); c = A.command

    if c == "doctor":
        b = blender(); print("Blender ", subprocess.run([b, "--version"], capture_output=True, text=True).stdout.split("\n")[0], b); ok = True
        for x in ("ffmpeg", "ffprobe"): w = shutil.which(x); ok &= bool(w); print(f"{x:8}", w or "MISSING. Mac: brew install ffmpeg, Linux: apt install ffmpeg, Windows: winget install ffmpeg")
        print("free disk", f"{shutil.disk_usage('.').free / 1e9:.0f} GB,", platform.platform()); sys.exit(not ok)
    if not A.film: die("Which film? For example: director.py", c, "film-bell")
    if c == "new":
        d = Path(A.film if A.film.startswith("film-") else f"film-{A.film}"); 
        if d.exists(): die(f"{d} exists already")
        shutil.copytree(HERE.parent / "starter", d, ignore=shutil.ignore_patterns("out", "__pycache__")); (d / "assets").mkdir(exist_ok=True); print(f"{d}/ is ready. It holds the starter film: look at it, learn the method, then replace the character, the place, the story and the look."); return
    if c == "study": study(A.film); return
    film = film_dir(A.film); out = film / "out"; out.mkdir(exist_ok=True)
    if c == "clean":
        v = version(film); count = {s["name"]: s["count"] for s in info(film)["shots"]}      # an interrupted render leaves a folder with some of the frames: cut still needs the old ones
        gone = [d for d in (out / "frames").glob("*/*/*") if d.is_dir() and d.name != v and d.parent.name in count and complete(d.parent / v, count[d.parent.name])]
        gone += [d for d in (out / "layers").glob("*/*/*") if d.is_dir() and d.name != v]                        # assemble takes only layers of the present code
        [shutil.rmtree(d) for d in gone]; print(f"{len(gone)} old versions deleted. Shots without all new frames keep their old ones."); return

    I = info(film); look = A.look or I["look"]; L = I["looks"].get(look) or (dict(base="clay", grain=0, halation=0, bars=0) if look == "clay" else die(f"There is no look {look}. Looks: {', '.join(I['looks'])}"))
    if c in ("still", "looks", "light", "board", "open", "strip"):
        at = [] if c in ("board", "strip") else moments(film, A.at or die("Add a moment, for example --at 3.2 or --at hit"), I); size, n = dims(I, "look"); d = out / c
        if c == "open": run(film, "save", out, [(at[0][0], "")], look=look); print(out / "look_inside.blend"); return
        shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
        if c == "still": f = [(k, str(d / f"{i:02d}.png")) for i, (k, _) in enumerate(at)]; run(film, "frames", d, f, size=size, samples=n, look=look, quiet=True); polish([x for _, x in f], L); sheet([(x, l) for (_, x), (_, l) in zip(f, at)], out / "still.jpg")
        if c == "looks":
            files = []
            for name, style in I["looks"].items():
                f = [(k, str(d / f"{name}-{i:02d}.png")) for i, (k, _) in enumerate(at)]; run(film, "frames", d, f, size=size, samples=n, look=name, quiet=True); polish([x for _, x in f], style); files += [(x, f"look {name}   {l}") for (_, x), (_, l) in zip(f, at)]
            sheet(files, out / "looks.jpg", columns=len(at) if len(at) > 1 else 0)
        if c == "light":
            files = []
            for k, mute in (("on", []), ("off", [A.name or die("Which light? --name sun")])): f = [(m, str(d / f"{i:02d}-{k}.png")) for i, (m, _) in enumerate(at)]; run(film, "frames", d, f, size=size, samples=n, look=look, mute=mute, quiet=True); files.append([(x, f"{A.name} {k}   {l}") for (_, x), (_, l) in zip(f, at)])
            x, y = (np.asarray(Image.open(files[i][0][0]).convert("RGB"), "f4") for i in (0, 1)); share = float((np.abs(x - y).max(2) > 12).mean()); sheet([z for pair in zip(*files) for z in pair], out / "light.jpg", columns=2); print(f"{A.name} changes {share:.1%} of the picture." + (" Very little. If this is not a tiny thing far away, it lights only itself and will look like a sticker." if share < .02 else ""))
        if c == "board": size, n = dims(I, "board"); f = [(k["frame"], str(d / f"{i:02d}.png")) for i, k in enumerate(I["keys"])]; run(film, "frames", d, f, size=size, samples=n, look=look, quiet=True); polish([x for _, x in f], L); sheet([(x, f"{k['shot']}  {k['frame'] / I['fps']:.1f} s  {k['what'] if k['what'] in I['beats'] else ''}") for (_, x), k in zip(f, I["keys"])], out / "board.jpg", notes=[k["note"] for k in I["keys"]])
        if c == "strip":
            s = next((s for s in I["shots"] if s["name"] == A.shot), None) or die(f"Which shot? --shot {I['shots'][0]['name']}"); size, n = dims(I, "animatic"); f = [(s["first"] + k, str(d / f"{k:03d}.png")) for k in range(0, s["count"], A.every)]; run(film, "frames", d, f, size=size, samples=n, look=look, quiet=True); sheet([(x, f"{s['name']} +{F - s['first']}") for F, x in f], out / f"strip-{s['name']}.jpg", columns=6)
        return
    if c == "poses":
        d = out / f"poses-{A.who or 0}"; shutil.rmtree(d, ignore_errors=True); run(film, "poses", d, size=[800, 800], samples=16, look=look, who=A.who, quiet=True); f = json.loads((d / "labels.json").read_text()); who = f"-{A.who}" if A.who else ""
        for key, name in (("file", "poses"), ("dark", "shapes")): sheet([(d / x[key], x["label"]) for x in f], out / f"{name}{who}.jpg", columns=4)
        return
    if c == "check":
        from checks import report
        run(film, "measure", out, size=dims(I, "draft")[0], look="clay", quiet=True); m = json.loads((out / "motion.json").read_text()); r, text = report(m); (out / "check.txt").write_text(text + "\n"); print(text); bad = sum(k["level"] == "FAIL" for k in r); print(f"\n{bad} FAIL, {len(r) - bad} WARN, {m['seconds']:.2f} s, {len(m['shots'])} shots"); sys.exit(bool(bad))
    if c == "sound":
        import sound; print(sound.make(film, I)); return
    q = "animatic" if c == "animatic" else "final" if A.final else "draft"; look = "clay" if c == "animatic" and not A.look else look; L = I["looks"].get(look, dict(base="clay", grain=0, halation=0, bars=0)); shots = A.shots.split(",") if A.shots else None
    for s in shots or []: s in [k["name"] for k in I["shots"]] or die(f"There is no shot {s}")
    if c == "assemble" or c == "render" and A.layers:
        if look not in I["looks"]: die(f"Layers need a look of shots.py: {', '.join(I['looks'])}")
        some = shots or [s["name"] for s in I["shots"]]
        if c == "render": draw_layers(film, I, q, look, some, [x for x in A.layers.split(",") if x and x != "base"], A.workers)
        assemble(film, I, q, look, some, A.workers)
    elif c in ("animatic", "render"): draw_film(film, I, q, look, shots, A.workers)
    elif c != "cut": die(f"Unknown command {c}\n\n{__doc__}")
    if c in ("render", "assemble") and shots:
        for s in I["shots"]:
            if s["name"] in shots: video([frame_path(film, q, look, s["name"], version(film), f) for f in range(s["count"])], I["fps"], dims(I, q)[0], L, out / f"{q}-{s['name']}.mp4")
        return
    files, old = newest(film, I, q, look); wav = None
    if (film / "sound.json").exists() and not A.no_sound: import sound; wav = sound.make(film, I)
    if look in I["looks"] and (film / "layers.json").exists():      # frames of a plain render, or assembled before the last change of layers.json
        want, plain = settings(film, I, look), {**SETTINGS, "haze_max": L["haze_max"], "haze": L["haze"]}; lost = [s["name"] for s in I["shots"] if json.loads(files[s["first"]].with_suffix(".json").read_text()).get("settings", plain) != want[s["name"]]]
        if lost: print(f"layers.json is not in the picture of shots {', '.join(lost)}. Run assemble for them, or render with --layers if the code has changed.")
    if old: print(f"From older code: shots {', '.join(old)}. Render them again if the change touches them.")
    labels = [f"{s['name']} {s['kind']}   {(s['first'] + f) / I['fps']:.2f} s   {s['note']}"[:110] for s in I["shots"] for f in range(s["count"])] if q == "animatic" else None
    video(files, I["fps"], dims(I, q)[0], L, out / {"animatic": "animatic.mp4", "draft": "draft.mp4", "final": f"{film.name}.mp4"}[q], labels, wav, 20 if q == "animatic" else 16)


if __name__ == "__main__": main()
