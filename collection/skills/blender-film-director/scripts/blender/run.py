"""Runs inside Blender: blender -b --factory-startup -P run.py -- job.json   (director.py writes the job and starts this)
A film folder holds world.py (how things look), story.py (what moves when), shots.py (cuts and cameras)."""
import bpy, importlib, json, math, os, sys, time, traceback
sys.dont_write_bytecode = True                                 # Blender ignores PYTHONDONTWRITEBYTECODE; keep the skill and the film folder clean
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
say = lambda *a: print("FILM|", *a, flush=True)


def scene(film, job):
    S = bpy.context.scene; r = S.render; r.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in type(r).bl_rna.properties["engine"].enum_items] or bpy.app.version >= (5, 0) else "BLENDER_EEVEE_NEXT"
    r.resolution_x, r.resolution_y = job.get("size", film.size); r.resolution_percentage = 100; r.fps = film.fps; r.use_motion_blur = False; r.film_transparent = False; r.image_settings.file_format = "PNG"; r.image_settings.compression = 20; r.use_persistent_data = True
    S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.eevee.taa_render_samples = job.get("samples", 24); S.render.dither_intensity = .6; S.eevee.use_shadows = True
    d = bpy.data.cameras.new("camera"); d.clip_start = .05; d.clip_end = 20000; d.sensor_width = 36; d.sensor_fit = "HORIZONTAL"; c = bpy.data.objects.new("camera", d); S.collection.objects.link(c); S.camera = c; return c


def plain(x):
    if isinstance(x, dict): return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [plain(v) for v in x]
    return x if isinstance(x, (bool, int, str)) or x is None else [round(v, 5) for v in x] if hasattr(x, "__len__") else round(x, 5)


class Runner:
    def __init__(self, job):
        import filmkit; from filmkit import assets, look, shots; self.job, self.look, self.M = job, look, filmkit.measure; folder = job["film"]; assets.FOLDER = folder; sys.path.insert(0, folder); bpy.ops.wm.read_factory_settings(use_empty=True)
        text = importlib.import_module("shots"); self.film = f = text.FILM; name = job.get("look") or f.look
        style = dict(f.looks[name if name in f.looks else f.look]);
        if name in ("clay",): style["base"] = "clay"
        if job["mode"] == "measure": style["line"] = 0         # ink lines are extra geometry and would disturb the distances
        if job["mode"] == "poses": style["alone"] = True       # world.py may leave out the scenery then
        look.reset(style); self.cam = scene(f, job); self.size = job.get("size", f.size); t = time.time(); quick = job["mode"] == "info"             # the list of shots needs no models
        self.w = None if quick else importlib.import_module("world").build(); self.story = story = importlib.import_module("story"); self.pose = None if quick else story.start(self.w)
        self.tl = shots.Timeline(f, text.SHOTS, story.BEATS); [self.w_mute(n) for n in job.get("mute", ())]; self.refs = None; self.last = None; say("ready", f"{time.time() - t:.1f}s", len(bpy.data.objects), "objects", f"{self.tl.seconds():.2f}s film")

    def w_mute(self, name):
        hit = [o for o in bpy.data.objects if o.get("light") == name]
        if not hit: raise ValueError(f"no light is called {name}. Lights: {sorted({o['light'] for o in bpy.data.objects if o.get('light')})}")
        for o in hit: o.hide_render = True

    def points(self, t):
        t = round(t, 6)
        if self.last is None or self.last[0] != t: self.last = (t, self.pose(t))
        return self.last[1]

    def P(self, t):
        def get(name):
            p = self.points(t)
            if name not in p: raise KeyError(f"nobody tracks a point called {name}. There are: {', '.join(sorted(k for k in p if not k.startswith('_')))}")
            return p[name].copy()
        return get

    def apply(self, F, clean=False):
        s, f = self.tl.frames[F]; cam = self.tl.camera(s, f, self.P(s.T[f]), clean); rays = None; flash = self.tl.flash_at(s, f); pts = self.points(self.tl.pose_time(s, f))
        self.cam.matrix_world = cam.matrix(); d = self.cam.data; d.lens = cam.lens; w, h = self.size
        if s.fstop and self.look.LOOK["base"] == "soft": d.dof.use_dof = True; d.dof.focus_distance = (cam.look - cam.pos).length; d.dof.aperture_fstop = s.fstop
        else: d.dof.use_dof = False
        self.look.per_frame(cam.lens, w, h, flash); self.after_camera(self.tl.pose_time(s, f), F)
        if flash and s.rays: x, y, _ = self.M.view(cam, self.size)(pts[s.rays]); rays = [x, 1 - y]
        return s, f, cam, pts, dict(flash=flash, rays=rays)

    def after_camera(self, t, F):
        """Rain, drops on the lens: things of the film that belong to the camera of this frame."""
        hook = getattr(self.w, "after_camera", None)
        if hook and self.job["mode"] != "measure": hook(t, self.cam, F)

    def shoot(self, path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

    def draw(self, F, path):
        if "layers" in self.job:
            import layers; s, f, *_, meta = self.apply(F); layers.draw(self.shoot, path, self.job["layers"], dict(frame=F, shot=s.name, t=round(s.T[f], 4), **meta)); return
        n = self.film.blur if self.look.LOOK["base"] == "soft" and not self.job.get("quick") else 1; s, f, *_, meta = self.apply(F)
        if n == 1: self.shoot(path + ".tmp.png")
        else:
            import numpy as np; total = None; e = bpy.context.scene.eevee; full = e.taa_render_samples; e.taa_render_samples = max(full // n, 6); step = (s.T[min(f + 1, s.count - 1)] - s.T[max(f - 1, 0)]) / 2
            for k in range(n):
                t = s.T[f] + step * .5 * (k + .5) / n; self.pose(t); self.last = None; self.after_camera(t, F); self.shoot(path + ".sub.png"); im = bpy.data.images.load(path + ".sub.png", check_existing=False); im.colorspace_settings.name = "Non-Color"; a = np.empty(len(im.pixels), "f4"); im.pixels.foreach_get(a); total = a if total is None else total + a; bpy.data.images.remove(im)
            e.taa_render_samples = full; w, h = self.size; im = bpy.data.images.new("sum", w, h); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(total / n); im.filepath_raw = path + ".tmp.png"; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); os.remove(path + ".sub.png")
        json.dump(dict(frame=F, shot=s.name, t=round(s.T[f], 4), **meta), open(path[:-4] + ".json", "w")); os.replace(path + ".tmp.png", path)

    def info(self):
        tl = self.tl; keys = []
        for s in tl.shots:
            for x in (s.keys if s.keys is not None else [s.seconds / 2]):
                k = tl.find(s, x)
                if k is None: raise ValueError(f"shot {s.name}: the beat {x} is not inside this shot")
                keys.append(dict(frame=s.first + k, shot=s.name, note=s.note, what=x if isinstance(x, str) else f"{x:.1f}s"))
        return dict(fps=tl.film.fps, size=tl.film.size, blur=tl.film.blur, seconds=tl.seconds(), look=tl.film.look, looks={k: {**self.look.DEFAULT, **v} for k, v in tl.film.looks.items()}, title=tl.film.title, beats=tl.film_beats(), story_beats=tl.beats, keys=keys, shots=[dict(name=s.name, first=s.first, count=s.count, kind=s.kind, cross=s.cross, note=s.note, story=[s.T[0], s.T[-1]]) for s in tl.shots])

    def measure(self):
        import filmkit; from mathutils import Vector; tl, film, story = self.tl, self.film, self.story; dg = lambda: bpy.context.evaluated_depsgraph_get(); out = self.info(); rows = []; every = self.job.get("every", 4); self.refs = [(o.name, o["ref"], max(v[2] for v in o.bound_box) * o.matrix_world.to_scale().z) for o in bpy.data.objects if o.get("ref")]
        for F, (s, f) in enumerate(tl.frames):
            t = s.T[f]; cam = tl.camera(s, f, self.P(t), clean=True); pts = self.points(t); row = dict(shot=s.name, f=f, t=t, cam=list(cam.pos), look=list(cam.look), lens=cam.lens, points={k: [round(x, 5) for x in v] for k, v in pts.items() if not k.startswith("_")})
            for k in ("_feet", "_balance", "_short"):
                if k in pts: row[k[1:]] = plain(pts[k])
            g = getattr(story, "GROUND", 0.); row["ground"] = {k: float(g(v[1][0], v[1][1]) if callable(g) else g) for k, v in pts.get("_feet", {}).items()}
            if f % every == 0 or f == s.count - 1: self.apply(F, clean=True); bpy.context.view_layer.update(); row["view"] = filmkit.measure.look_around(dg(), cam, self.size, self.points(tl.pose_time(s, f)), s.subject, self.refs)
            if film.line: v = filmkit.measure.view(cam, self.size); a, b = (v(pts[n]) for n in film.line); row["line"] = [a[0], b[0], bool(a[2] > 0 and b[2] > 0)]
            rows.append(row)
        out["frames"] = rows; out["contacts"] = []
        for c in getattr(story, "CONTACTS", ()):
            def far(t): p = self.points(t); bpy.context.view_layer.update(); return filmkit.measure.distance(p[c.point], c.objects, dg())
            b = story.BEATS[c.beat]; out["contacts"].append(dict(beat=c.beat, point=c.point, objects=c.objects, gap=c.gap, slack=c.slack, at=far(b), before=far(b - c.early), deepest=min(far(b + k / film.fps) for k in range(-3, 4))))
        out["heights"] = getattr(story, "HEIGHTS", {}); return out

    def poses(self):
        """Every pose of story.POSES alone on an empty background, plus front, side and back of the first one, and all of them once more as black shapes.
        POSES = {name: story second or function(w)}, or one such dictionary for every character: {"hero": {...}, "beast": {...}}."""
        from mathutils import Vector; from filmkit.shots import Cam; poses = getattr(self.story, "POSES", None); out = self.job["out"]
        if not poses: raise ValueError("story.py has no POSES = {'name': story second or function(w)}")
        who = self.job.get("who") or next(iter(getattr(self.story, "HEIGHTS", {"": 0}))); keep = [o for o in bpy.data.objects if o.get("char") == who]
        if isinstance(next(iter(poses.values())), dict): poses = poses.get(who) or {}
        if not keep or not poses: raise ValueError(f"no object or no pose belongs to {who}. Biped.attach marks objects, or set obj['char'] = '{who}'")
        others = [o for o in bpy.data.objects if o.type == "MESH" and o not in keep]
        g = bpy.data.node_groups.get("FilmAir"); [setattr(n.nodes["haze_max"].outputs[0], "default_value", 0.) for n in (g, bpy.data.node_groups.get("FilmAirInk")) if n]; self.look.sky("#cfd3d8", "#e9e4da"); files = []; w, h = self.size; bpy.context.view_layer.update(); fixed = None
        jobs = [(n, f, a) for i, (n, f) in enumerate(poses.items()) for a in ((0, 90, 180, 35) if i == 0 else (35,))]
        for i, (name, fn, a) in enumerate(jobs):
            fn(self.w) if callable(fn) else self.pose(float(fn))
            for o in others: o.hide_render = True              # again for every pose: the story may switch things on
            bpy.context.view_layer.update(); p = [o.matrix_world @ Vector(c) for o in keep if o.type == "MESH" and not o.hide_render for c in o.bound_box]; lo, hi = Vector(map(min, zip(*p))), Vector(map(max, zip(*p))); mid = (lo + hi) / 2; r = (hi - lo).length / 2; fixed = max(fixed or 0, r) if i else r
            ang = math.radians(a) + self.job.get("front", 0.); d = Vector((math.sin(ang), math.cos(ang), .12)).normalized(); cam = Cam(mid + d * r * 3.5, mid, 70); self.cam.matrix_world = cam.matrix(); self.cam.data.lens = 70; path = f"{out}/{i:03d}.png"
            for flash, end in ((0, ".png"), (2, "s.png")): self.look.per_frame(70, w, h, flash); self.shoot(path[:-4] + end)
            files.append(dict(file=f"{i:03d}.png", dark=f"{i:03d}s.png", label=f"{name} {({0: 'front', 90: 'side', 180: 'back'}.get(a, ''))}".strip()))
        json.dump(files, open(f"{out}/labels.json", "w"))


def main():
    job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8")); mode = job["mode"]
    if mode == "assemble": import layers; layers.assemble(job); say("done"); return
    r = Runner(job); os.makedirs(job["out"], exist_ok=True)
    if "layers" in job: import layers; layers.check_names(job["layers"])
    if mode == "info": json.dump(r.info(), open(job["out"] + "/info.json", "w"))
    elif mode == "measure": json.dump(r.measure(), open(job["out"] + "/motion.json", "w"))
    elif mode == "poses": r.poses()
    elif mode == "save": r.apply(job["frames"][0][0]); bpy.ops.wm.save_as_mainfile(filepath=job["out"] + "/look_inside.blend")
    else:
        t = time.time()
        for k, (F, path) in enumerate(job["frames"], 1):
            os.makedirs(os.path.dirname(path), exist_ok=True); r.draw(F, path)
            if k % 10 == 0 or k == len(job["frames"]): say("frame", k, len(job["frames"]), f"{(time.time() - t) / k:.2f}")
    say("done")


try: main()
except Exception:
    for line in traceback.format_exc().splitlines(): say("ERROR", line)
    sys.exit(1)
