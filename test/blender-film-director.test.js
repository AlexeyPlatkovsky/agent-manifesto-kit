import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync, execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const NAME = "blender-film-director";
const SKILL = join(ROOT, "collection/skills", NAME);
const SCRIPTS = join(SKILL, "scripts");
const blender = process.env.BLENDER || "blender";
const blenderAvailable = spawnSync(blender, ["--version"], { encoding: "utf8" }).status === 0;
const has = (command, ...args) => spawnSync(command, args).status === 0;
const python = has("python3", "-c", "import numpy, PIL");
const numpy = has("python3", "-c", "import numpy");
const ffmpeg = has("ffmpeg", "-version") && has("ffprobe", "-version");
// Bytecode of the kit would land in collection/.
const env = { ...process.env, BLENDER: blender, PYTHONDONTWRITEBYTECODE: "1" };
const py = (args, cwd) => spawnSync("python3", ["-B", ...args], { encoding: "utf8", env, cwd, timeout: 120000 });
const director = (args, cwd) => py([join(SCRIPTS, "director.py"), ...args], cwd);

function temp(fn) {
  const dir = mkdtempSync(join(tmpdir(), "akt-film-"));
  try { return fn(dir); } finally { rmSync(dir, { recursive: true, force: true }); }
}

function walk(dir, base = "") {
  return readdirSync(join(dir, base), { withFileTypes: true }).flatMap((e) => {
    if (e.name === "__pycache__") return [];
    const path = base ? `${base}/${e.name}` : e.name;
    return e.isDirectory() ? walk(dir, path) : [path];
  });
}

test("the installed copy and the npm payload are complete, with LICENSE and NOTICE", () => temp((dir) => {
  execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), "sync", NAME, "--provider", "claude,codex", "--dest", dir]);
  const files = walk(SKILL);
  for (const base of [".claude/skills", ".agents/skills"]) {
    assert.deepEqual(walk(join(dir, base, NAME)).sort(), [...files].sort());
    for (const file of ["LICENSE", "NOTICE"]) {
      assert.deepEqual(readFileSync(join(dir, base, NAME, file)), readFileSync(join(SKILL, file)));
    }
  }
  const pack = join(dir, "pack");
  mkdirSync(join(pack, "collection"), { recursive: true });
  const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
  delete manifest.scripts;
  writeFileSync(join(pack, "package.json"), JSON.stringify(manifest));
  cpSync(join(ROOT, "collection/.npmignore"), join(pack, "collection/.npmignore"));
  cpSync(SKILL, join(pack, "collection/skills", NAME), { recursive: true });
  const [list] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: pack, encoding: "utf8" }));
  const packed = list.files.map((f) => f.path);
  for (const file of files) assert.ok(packed.includes(`collection/skills/${NAME}/${file}`), `not packed: ${file}`);
  assert.match(readFileSync(join(SKILL, "LICENSE"), "utf8"), /Apache License/);
  const notice = readFileSync(join(SKILL, "NOTICE"), "utf8");
  assert.match(notice, /Copyright 2026 NoCodeHack/);
  assert.match(notice, /https:\/\/github\.com\/nocodehack\/film-director/);
  assert.match(notice, /Changed/);
}));

test("the numbers of check find a sliding foot, a missed blow and a jerking camera", { skip: has("python3", "--version") ? false : "python3 not available" }, () => {
  const code = `
import copy, json, sys
sys.path.insert(0, sys.argv[1])
from checks import check
frame = lambda f: dict(shot="01", f=f, t=f / 24, cam=[0, -10, 2], look=[0, 0, 2], points={"hero.head": [0, 0, 1.7]},
    feet={"hero.L": [True, [0, 0, 0]], "hero.R": [True, [.3, 0, 0]]}, ground={"hero.L": 0, "hero.R": 0},
    view=dict(subject=dict(inside=True, blocked=None), refs=[["door", .3]], depth=[.2, .5, .3], inside=None))
film = dict(fps=24, shots=[dict(name="01", first=0, count=12, kind="hold")], frames=[frame(f) for f in range(12)], heights={"hero": 1.75},
    beats={"hit": [.25]}, contacts=[dict(beat="hit", point="hero.hand.R", objects=["bell"], gap=.2, slack=.05, at=.2, before=.9)])
def found(change):
    m = copy.deepcopy(film); change(m); return sorted({(r["level"], r["check"]) for r in check(m)})
def slide(m): m["frames"][6]["feet"]["hero.L"][1][0] = .05
def miss(m): m["contacts"][0]["at"] = .6
def jerk(m): m["frames"][6]["look"] = [3, 0, 2]
def swap(m, cross=False):      # two shots of six frames; the two sides trade places at the cut
    m["shots"] = [dict(name="01", first=0, count=6, kind="hold"), dict(name="02", first=6, count=6, kind="hold", cross=cross)]
    for f in m["frames"]: late = f["f"] > 5; f.update(shot="02" if late else "01", line=[.7, .3, True] if late else [.3, .7, True])
print(json.dumps([found(c) for c in (lambda m: None, slide, miss, jerk, swap, lambda m: swap(m, True))]))`;
  const result = py(["-c", code, SCRIPTS]);
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), [[], [["FAIL", "feet"]], [["FAIL", "contact"]], [["FAIL", "camera"]], [["FAIL", "line"]], []]);
});

test("every built-in sound can be made without Blender", { skip: numpy ? false : "NumPy unavailable to python3" }, () => {
  const code = `
import sys; sys.path.insert(0, sys.argv[1])
import numpy as np, sound
for kind in ("boom", "thud", "crack", "rubble", "whoosh", "bell", "wind", "rumble"):
    x = sound.synth(kind, {"len": .5}, 1)
    assert x.shape == (24000, 2) and np.isfinite(x).all() and .5 < np.abs(x).max() <= 1, kind`;
  const result = py(["-c", code, SCRIPTS]);
  assert.equal(result.status, 0, result.stderr);
});

test("a sound is placed left or right, far away or later in its file, and hush lowers a moment", { skip: numpy ? false : "NumPy unavailable to python3" }, () => temp((dir) => {
  const code = `
import json, sys; sys.path.insert(0, sys.argv[1])
import numpy as np, sound
from pathlib import Path
SR = sound.SR; t = np.arange(SR) / SR; x = np.stack([np.sin(2 * np.pi * 200 * t) + np.sin(2 * np.pi * 8000 * t)] * 2, 1)
assert np.array_equal(sound.place(x, {}), x), "no option, no change"
left, right = sound.place(x, {"pan": -1}), sound.place(x, {"pan": 1})
assert abs(left[:, 1]).max() < 1e-9 and abs(right[:, 0]).max() < 1e-9 and abs(left[:, 0]).max() > 1 and abs(right[:, 1]).max() > 1
power = lambda y, hz: abs(np.fft.rfft(y[:, 0]))[hz]; far = sound.place(x, {"far": 1000})
assert power(far, 8000) < .01 * power(x, 8000) and power(far, 200) > .95 * power(x, 200)
assert np.array_equal(sound.place(x, {"start": .25}), x[SR // 4:])
soft = sound.place(x, {"in": .5}); assert abs(soft[:SR // 100]).max() < .05 and np.array_equal(soft[SR // 2:], x[SR // 2:])
try: sound.place(x, {"start": 2, "synth": "boom"})
except SystemExit as e: assert "nothing in boom after 2 s" in str(e)
else: raise AssertionError("a start behind the end must be refused")
if sys.argv[3:] == ["ffmpeg"]:
    film = Path(sys.argv[2]); (film / "out").mkdir()
    def drop(**hush):                                          # how much louder second 2.0 to 2.3 is than the second before it
        (film / "sound.json").write_text(json.dumps({"beds": [{"synth": "rumble", "gain": -20}], "cues": [{"at": 0, "synth": "rumble", "gain": -20}], **hush}))
        y = sound.read(sound.make(film, {"seconds": 4, "beats": {}})); level = lambda a, b: 20 * np.log10(np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean())); return level(2, 2.3) - level(1, 1.8)
    plain, beds, both = drop(), drop(hush=[{"from": 2, "to": 2.3, "gain": -30}]), drop(hush=[{"from": 2, "to": 2.3, "gain": -30, "all": True}])
    assert both - plain < -28 and both + 10 < beds < plain - 1, (plain, beds, both)
    now = drop(hush=[{"from": 2, "to": 2.3, "gain": -30, "all": True, "back": 0}]); below = drop(hush=[{"from": 2, "to": 2.3, "gain": -30, "all": True, "back": -1}])
    assert now - plain < -28 and abs(now - below) < .01, ("back of 0 or less = at once", now, below)
    try: drop(hush=[{"from": 2.3, "to": 2, "gain": -30}])
    except SystemExit as e: assert "must end after it begins" in str(e)
    else: raise AssertionError("a hush that ends before it begins must be refused")
    import subprocess; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=300:d=1", str(film / "a.wav")], check=True)
    def bed(**b): (film / "sound.json").write_text(json.dumps({"beds": [{"file": "a.wav", **b}]})); return sound.read(sound.make(film, {"seconds": 4, "beats": {}}))
    assert np.array_equal(bed(), bed(**{"in": .5})), "a bed that repeats must not fade in at every repeat"
    assert abs(bed(fade=0)[:SR // 100]).max() > 5 * abs(bed()[:SR // 100]).max(), "a bed without a fade starts at once"`;
  const result = py(["-c", code, SCRIPTS, dir, ...(ffmpeg ? ["ffmpeg"] : [])]);
  assert.equal(result.status, 0, result.stderr);
}));

const noPython = python ? false : "python3 lacks Pillow or NumPy";

test("vignette darkens only the corners, and a look without it stays as it was", { skip: noPython }, () => temp((dir) => {
  const code = `
import sys; sys.path.insert(0, sys.argv[1])
import numpy as np, director
from PIL import Image
p = sys.argv[2] + "/a.png"; Image.fromarray(np.full((180, 320, 3), 200, "u1")).save(p)
draw = lambda **v: np.frombuffer(director.finish((p, dict(base="cel", grain=0, halation=0, bars=0, **v), None)), "u1").reshape(180, 320, 3).astype(int)
assert (draw() == 200).all() and (draw(vignette=0) == 200).all()
a = draw(vignette=.3); assert (a[60:120, 110:210] == 200).all() and a[0, 0].max() < 185 and abs(a[0, 0] - a[-1, -1]).max() <= 1, a[0, 0]`;
  const result = py(["-c", code, SCRIPTS, dir]);
  assert.equal(result.status, 0, result.stderr);
}));

test("new copies the starter film, and sounds do not make old pictures stale", { skip: noPython }, () => temp((dir) => {
  const made = director(["new", "test"], dir);
  assert.equal(made.status, 0, made.stderr);
  const film = join(dir, "film-test");
  for (const file of ["story.md", "story.py", "world.py", "shots.py", "sound.json", "assets"]) assert.ok(existsSync(join(film, file)), file);
  assert.notEqual(director(["new", "test"], dir).status, 0, "an existing film is not overwritten");
  const version = () => py(["-c", "import sys; sys.path.insert(0, sys.argv[1]); import director; from pathlib import Path; print(director.version(Path(sys.argv[2])))",
    SCRIPTS, film]).stdout.trim();
  const before = version();
  assert.match(before, /^[0-9a-f]{8}$/);
  mkdirSync(join(film, "assets/sfx"));
  writeFileSync(join(film, "assets/sfx/credits.json"), "[]");
  assert.equal(version(), before);
  writeFileSync(join(film, "assets/robot.glb"), "model");
  assert.notEqual(version(), before);
}));

test("clean keeps the last complete frames while a new render is unfinished", { skip: noPython }, () => temp((dir) => {
  assert.equal(director(["new", "test"], dir).status, 0);
  const film = join(dir, "film-test");
  const now = py(["-c", "import sys; sys.path.insert(0, sys.argv[1]); import director; from pathlib import Path; print(director.version(Path(sys.argv[2])))",
    SCRIPTS, film]).stdout.trim();
  const info = join(film, "out/info", now);      // the list of shots that Blender would write
  mkdirSync(info, { recursive: true });
  writeFileSync(join(info, "info.json"), JSON.stringify({ shots: [{ name: "01", count: 2 }, { name: "02", count: 2 }] }));
  const put = (kind, shot, version, ...files) => {
    const box = join(film, "out", kind, "draft-A", shot, version);
    mkdirSync(box, { recursive: true });
    for (const file of files) writeFileSync(join(box, file), "");
    return box;
  };
  const unfinished = put("frames", "01", "old", "0000.png", "0001.png");
  put("frames", "01", now, "0000.png");
  const replaced = put("frames", "02", "old", "0000.png", "0001.png");
  put("frames", "02", now, "0000.png", "0001.png");
  const layers = put("layers", "01", "old", "0000.exr");
  const result = director(["clean", "film-test"], dir);
  assert.equal(result.status, 0, result.stderr);
  assert.ok(existsSync(unfinished), "the only complete frames of shot 01");
  assert.ok(!existsSync(replaced) && !existsSync(layers));
}));

const noBlender = blenderAvailable || process.env.BLENDER ? noPython : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`;

test("the starter film passes check, and its sound is mixed to the length of the film", { skip: noBlender }, () => temp((dir) => {
  assert.equal(director(["new", "test"], dir).status, 0);
  const shots = join(dir, "film-test/shots.py");
  writeFileSync(shots, readFileSync(shots, "utf8") + "SHOTS[1].cross = True\n");
  // after_camera belongs to drawn frames only: it runs once the camera stands, and never while check measures.
  const world = join(dir, "film-test/world.py"), log = join(dir, "after_camera.txt"), source = readFileSync(world, "utf8");
  assert.ok(source.includes("return SimpleNamespace("));
  writeFileSync(world, source.replace("return SimpleNamespace(",
    `return SimpleNamespace(after_camera=lambda t, camera, frame: open(${JSON.stringify(log)}, "a").write(f"{t:.2f} {camera.matrix_world.translation.x:.1f} {frame};"), `));
  const check = director(["check", "film-test"], dir);
  assert.equal(check.status, 0, check.stdout + check.stderr);
  assert.ok(!existsSync(log), "check must not call after_camera");
  const still = director(["still", "film-test", "--at", "0"], dir);
  assert.equal(still.status, 0, still.stdout + still.stderr);
  assert.match(readFileSync(log, "utf8"), /^0\.45 4\.5 0;$/);
  assert.match(check.stdout, /\n0 FAIL, \d+ WARN, 10\.42 s, 5 shots/);
  const motion = JSON.parse(readFileSync(join(dir, "film-test/out/motion.json"), "utf8"));
  assert.equal(motion.frames.length, 250);
  assert.equal(motion.contacts.length, 1);
  assert.deepEqual(motion.shots.map((s) => s.cross), [false, true, false, false, false]);
  if (!ffmpeg) return;
  const sound = director(["sound", "film-test"], dir);
  assert.equal(sound.status, 0, sound.stderr);
  const seconds = Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
    join(dir, "film-test/out/mix.wav")], { encoding: "utf8" }));
  assert.ok(Math.abs(seconds - 250 / 24) < 0.05, `${seconds} s`);
}));

test("with motion blur after_camera follows every sub-frame", { skip: noBlender }, () => temp((dir) => {
  assert.equal(director(["new", "blur"], dir).status, 0);
  const film = join(dir, "film-blur"), log = join(dir, "calls.txt"), world = join(film, "world.py"), shots = join(film, "shots.py");
  writeFileSync(shots, readFileSync(shots, "utf8") + `
for style in FILM.looks.values(): style["base"] = "soft"
FILM.size, FILM.blur = (160, 90), 2
SHOTS = [Shot("01", 2 / FILM.fps, SHOTS[0].cam, story=.45, subject="bo.head", keys=[0])]
`);
  writeFileSync(world, readFileSync(world, "utf8").replace("return SimpleNamespace(",
    `return SimpleNamespace(after_camera=lambda t, camera, frame: open(${JSON.stringify(log)}, "a").write(f"{frame} {t:.4f};"), `));
  rmSync(join(film, "sound.json"));
  const drawn = director(["render", "film-blur", "--final", "--workers", "1"], dir);
  assert.equal(drawn.status, 0, drawn.stdout + drawn.stderr);
  const calls = readFileSync(log, "utf8").split(";").filter(Boolean).map((c) => c.split(" ").map(Number)).filter(([frame]) => frame === 0);
  assert.equal(calls.length, 3, "once for the frame and once for each of its two sub-frames");
  assert.ok(calls[0][1] < calls[1][1] && calls[1][1] < calls[2][1], `the seconds must move on: ${calls}`);
}));

test("load() gives a rigged glTF its true height, feet at Z 0 and the kit's facing", { skip: noBlender }, () => temp((dir) => {
  // The importer adds a 2 m ball as a bone shape, and the first frame of a clip can be crouched: neither may count.
  const script = join(dir, "load.py");
  writeFileSync(script, `
import bpy, bmesh, math, os, sys
from mathutils import Matrix
sys.dont_write_bytecode = True      # Blender ignores the environment variable
kit, folder = sys.argv[-2:]; sys.path.insert(0, kit)
bpy.ops.wm.read_factory_settings(use_empty=True)
data = bpy.data.armatures.new("rig"); rig = bpy.data.objects.new("rig", data); bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
bone = data.edit_bones.new("Hips"); bone.head = (0, 0, 0); bone.tail = (0, 0, 1); bpy.ops.object.mode_set(mode="OBJECT")
mesh = bpy.data.meshes.new("body"); bm = bmesh.new()
for size, at in (((.4, .2, 1.6), (0, 0, .8)), ((.1, .4, .1), (0, -.3, 1.4))):      # a body and a nose that points to -Y
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)))
bm.to_mesh(mesh); bm.free(); body = bpy.data.objects.new("body", mesh); bpy.context.scene.collection.objects.link(body); body.parent = rig
body.modifiers.new("rig", "ARMATURE").object = rig; body.vertex_groups.new(name="Hips").add(range(len(mesh.vertices)), 1., "REPLACE")
pose = rig.pose.bones["Hips"]
for frame, y in ((1, -.7), (12, 0.)): pose.location.y = y; pose.keyframe_insert("location", frame=frame)
bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "figure.glb"), export_format="GLB")
bpy.ops.wm.read_factory_settings(use_empty=True)
from filmkit import *; from filmkit import assets, look
assets.FOLDER = folder; look.reset({"line": 0}); load("figure.glb", height=3.2, turn=math.pi)
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE"); rig.data.pose_position = "REST"; bpy.context.view_layer.update()
body = bpy.data.objects["body"].evaluated_get(bpy.context.evaluated_depsgraph_get()); p = [body.matrix_world @ v.co for v in body.data.vertices]
low, high, front, back = min(v.z for v in p), max(v.z for v in p), max(v.y for v in p), min(v.y for v in p)
nose = [v.y for v in p if 2.65 < v.z < 2.95]
assert abs(low) < .01 and abs(high - 3.2) < .01, (low, high)
assert max(nose) == front and front > 0, (front, back, nose)
`);
  const result = spawnSync(blender, ["-b", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", join(SCRIPTS, "blender"), dir],
    { encoding: "utf8", env, timeout: 120000 });
  assert.equal(result.status, 0, result.stdout + result.stderr);
}));

test("knees bend to the front at any height of the leg, dead smoke is gone, pieces are chipped, bounce colours a shadow", { skip: noBlender }, () => temp((dir) => {
  const script = join(dir, "kit.py");
  writeFileSync(script, `
import bpy, math, os, sys
sys.dont_write_bytecode = True      # Blender ignores the environment variable
kit, folder = sys.argv[-2:]; sys.path.insert(0, kit); bpy.ops.wm.read_factory_settings(use_empty=True)
from filmkit import *; from filmkit import look
look.reset({"line": 0, "haze_max": 0, "shade_dark": .5}); b = Biped("hero", 2.)
for turn in (0., 2.):
    side, reach = R(turn, "Z") @ V((1, 0, 0)), .8 * (b.s["thigh"] + b.s["shin"])
    for k in range(-6, 14):                                    # the leg swings from 60 degrees behind to 130 in front
        a = k * math.pi / 18; hip = V((0, 0, 1)) + side * b.s["hip_w"]; p = hip + R(turn, "Z") @ V((0, math.sin(a), -math.cos(a))) * reach
        b.pose(V((0, 0, 1)), (Foot(-side * .12, turn), Foot(p, turn, down=False)), turn=turn, fit=False); hip, knee, end = (b.M[j + ".R"].translation for j in ("thigh", "shin", "foot"))
        assert side.cross(end - hip).dot(knee - hip) > 0, f"the knee is behind the leg at {k * 10} degrees, turn {turn}"
        for bone, d in (("thigh", knee - hip), ("shin", end - knee)): assert side.cross(d).dot(b.M[bone + ".R"].col[1].to_3d()) > 0, f"the {bone} is turned round at {k * 10} degrees, turn {turn}"
def points(o): bpy.context.view_layer.update(); return [v.co.copy() for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
smoke = Dust("smoke", mat("smoke", "#ffffff"), [(1., (0, 0, 0), 2., .5, 1.)], n=10); count = []
for t in (.5, 1.4, 2.5): smoke.pose(t); count.append(len(points(smoke.o)))
assert count[0] == count[2] == 0 < count[1], count
chips = Pieces("chips", mat("chip", "#808080"), [(9., (0, 0, 5), (0, 0, 0), (2., 2., 2.), 1)], hide=False); chips.pose(0.); p = points(chips.o)
assert len(p) > 8 and max(abs(c - q) for v in p for c, q in zip(v, (0, 0, 5))) < 1.03 and max((v - V((0, 0, 5))).length for v in p) < .99 * math.sqrt(3), "a box with whole corners"
bpy.data.objects.remove(smoke.o); bpy.data.objects.remove(chips.o); sun((0, 0, 1), "#ff2020", .25)      # too weak for the lit tone
for x, bounce in ((-1, None), (1, 0.), (3, .8)): box(f"tile {x}", (2, 4, .1), mat(f"tile {x}", "#808080", bounce=bounce), at=(x, 0, 0))
c = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); bpy.context.scene.collection.objects.link(c); c.location = (1, 0, 10); c.data.type = "ORTHO"; c.data.ortho_scale = 6
s = bpy.context.scene; s.camera = c; s.render.resolution_x, s.render.resolution_y = 60, 20; s.view_settings.view_transform = "Standard"; s.render.filepath = os.path.join(folder, "tiles.png"); bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(s.render.filepath); a, b, c = ([im.pixels[(10 * 60 + x) * 4 + k] for k in range(3)] for x in (10, 30, 50))
assert max(abs(x - y) for x, y in zip(a, b)) < .01, ("bounce is off by default", a, b)
assert c[0] - c[2] > b[0] - b[2] + .05, ("the red light must show in the shadow tone", b, c)
`);
  const result = spawnSync(blender, ["-b", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", join(SCRIPTS, "blender"), dir],
    { encoding: "utf8", env, timeout: 120000 });
  assert.equal(result.status, 0, result.stdout + result.stderr);
}));

test("study finds the cuts of a clip and measures its shots", { skip: noPython || (ffmpeg ? false : "ffmpeg not available") }, () => temp((dir) => {
  const part = (source, seconds) => ["-f", "lavfi", "-t", String(seconds), "-i", `${source}=size=320x180:rate=24`];
  const made = spawnSync("ffmpeg", ["-v", "error", ...part("testsrc", 1), ...part("smptebars", 1.5), ...part("mandelbrot", 0.5),
    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0", "-pix_fmt", "yuv420p", join(dir, "clip.mp4")], { encoding: "utf8" });
  assert.equal(made.status, 0, made.stderr);
  const result = director(["study", "clip.mp4"], dir);
  assert.equal(result.status, 0, result.stderr);
  const { shots } = JSON.parse(readFileSync(join(dir, "study-clip/study.json"), "utf8"));
  assert.deepEqual(shots.map((s) => s.seconds), [1, 1.5, 0.5]);
  assert.equal(shots[1].movement, 0);
  assert.ok(existsSync(join(dir, "study-clip/study.jpg")));
  assert.notEqual(director(["study", "none.mp4"], dir).status, 0);
}));

test("layers with neutral settings give the picture of the one-pass render, and a setting equals a real render", { skip: noBlender || (ffmpeg ? false : "ffmpeg not available") }, () => temp((dir) => {
  // The shot has the lantern, ink and haze in the picture. "plain" is the same film really drawn without ink, lamp and haze.
  assert.equal(director(["new", "one"], dir).status, 0);
  const shots = join(dir, "film-one/shots.py");
  writeFileSync(shots, readFileSync(shots, "utf8") + 'SHOTS = [Shot("01", .125, SHOTS[0].cam, story=.45, subject="bo.head", keys=[0])]\n');
  rmSync(join(dir, "film-one/sound.json"));
  for (const name of ["layers", "plain"]) cpSync(join(dir, "film-one"), join(dir, `film-${name}`), { recursive: true });
  const change = (file, from, to) => {
    const path = join(dir, "film-plain", file), text = readFileSync(path, "utf8");
    assert.ok(text.includes(from), from);
    writeFileSync(path, text.replace(from, to));
  };
  change("shots.py", 'base="cel", line=2.4', 'base="cel", line=0');
  change("shots.py", "haze_max=.72", "haze_max=0");
  change("world.py", "bulb=.15)", "bulb=.15); lantern.hide_render = True");
  const run = (...args) => { const r = director([...args, "--workers", "1"], dir); assert.equal(r.status, 0, r.stdout + r.stderr); return r; };
  run("render", "film-one", "--shots", "01");
  run("render", "film-plain", "--shots", "01");
  run("render", "film-layers", "--shots", "01", "--layers", "line,lantern");
  const compare = (a, b) => {
    const code = `
import glob, json, sys
import numpy as np
from PIL import Image
a, b = ([np.asarray(Image.open(p).convert("RGB")).astype(int) for p in sorted(glob.glob(f"{x}/out/frames/draft-A/01/*/[0-9]*.png"))] for x in sys.argv[1:3])
assert len(a) == len(b) == 3, (len(a), len(b))
d = np.abs(np.array(a) - np.array(b)); print(json.dumps([int(d.max()), float(d.mean())]))`;
    const r = py(["-c", code, join(dir, a), join(dir, b)]);
    assert.equal(r.status, 0, r.stderr);
    return JSON.parse(r.stdout);
  };
  const [most] = compare("film-one", "film-layers");
  assert.ok(most <= 2, `a pixel is ${most} of 255 away from the one-pass render`);
  assert.ok(compare("film-one", "film-plain")[1] > 2, "the two films must differ, or the next comparison proves nothing");
  const settings = join(dir, "film-layers/layers.json");
  writeFileSync(settings, JSON.stringify({ "01": { line: 0, haze_max: 0, lights: { lantern: 0 } } }));
  run("assemble", "film-layers", "--shots", "01");
  const [, mean] = compare("film-plain", "film-layers");
  assert.ok(mean < 0.3, `mean difference ${mean} of 255`);
  writeFileSync(settings, JSON.stringify({ all: { rim: 1, glow: 1, trail: 1, trail_frames: 2, haze_near: 2 } }));
  run("assemble", "film-layers", "--shots", "01");
  assert.ok(compare("film-one", "film-layers")[1] > 0.3, "rim, glow and nearer haze change the picture");
  assert.doesNotMatch(run("cut", "film-layers").stdout, /layers\.json is not/);
  writeFileSync(settings, JSON.stringify({ "01": { line: 0.5 } }));
  assert.match(run("cut", "film-layers").stdout, /layers\.json is not in the picture of shots 01/, "changed, but not assembled");
  writeFileSync(join(dir, "film-one/layers.json"), JSON.stringify({ "01": { line: 0.5 } }));
  assert.match(run("cut", "film-one").stdout, /layers\.json is not in the picture of shots 01/, "a plain render ignores the settings");
  writeFileSync(settings, JSON.stringify({ all: { rimm: 1 } }));
  assert.match(director(["assemble", "film-layers", "--shots", "01"], dir).stderr, /no setting rimm/);
  assert.match(director(["render", "film-layers", "--shots", "01", "--layers", "torch"], dir).stderr, /there is no layer torch\. Possible: line, lantern, sun/);
}));
