import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const source = fileURLToPath(new URL("../collection/skills/blender-voxel-character/scripts/", import.meta.url));
const fixture = fileURLToPath(new URL("./fixtures/blender-voxel-character-figure.py", import.meta.url));
const blender = process.env.BLENDER || "blender";
const blenderAvailable = spawnSync(blender, ["--version"]).status === 0;
const python = (...args) => {
  const result = spawnSync("python3", ["-B", ...args], { encoding: "utf8", timeout: 60000 });
  return { ...result, output: result.stdout + result.stderr };
};
const pythonAvailable = spawnSync("python3", ["--version"]).status === 0;
const pillowAvailable = spawnSync("python3", ["-c", "import PIL"]).status === 0;

test("blender-voxel-character reads GLB files and joins frames in plain Python", {
  skip: pythonAvailable ? false : "python3 not available",
}, async (t) => {
  const dir = mkdtempSync(join(tmpdir(), "akt-voxel-py-"));
  try {
    await t.test("read_glb names what is wrong with a file", () => {
      const json = Buffer.from('{"asset":{"version":"2.0"}} ');
      const header = Buffer.alloc(20);
      header.write("glTF", 0);
      header.writeUInt32LE(2, 4);
      header.writeUInt32LE(20 + json.length, 8);
      header.writeUInt32LE(json.length, 12);
      header.write("JSON", 16);
      const good = Buffer.concat([header, json]);
      writeFileSync(join(dir, "good.glb"), good);
      writeFileSync(join(dir, "cut.glb"), good.subarray(0, good.length - 4));
      writeFileSync(join(dir, "text.glb"), '{"asset":{}}');
      const read = (name) => python("-c",
        "import sys; sys.path.insert(0, sys.argv[1]); from voxel_common import read_glb; print(read_glb(sys.argv[2])[0]['asset'])",
        source, join(dir, name));
      assert.match(read("good.glb").stdout, /'version': '2\.0'/);
      for (const [name, message] of [["cut.glb", /not a complete GLB 2 file/], ["text.glb", /not a GLB file/], ["none.glb", /no such file/]]) {
        const result = read(name);
        assert.equal(result.status, 1, name);
        assert.match(result.stderr, message);
        assert.doesNotMatch(result.stderr, /Traceback/);
      }
    });

    await t.test("join_clip_frames explains missing input", () => {
      const join_ = join(source, "join_clip_frames.py");
      mkdirSync(join(dir, "none"));
      mkdirSync(join(dir, "partial"));
      writeFileSync(join(dir, "partial/clips.json"), JSON.stringify({ clips: [{ name: "Walk", frames: [{ file: "Walk_0.png" }] }] }));
      for (const [args, message] of [[[], /frames_dir/], [[join(dir, "absent"), "x.png"], /no such folder/],
        [[join(dir, "none"), "x.png"], /no <clip>_<number>\.png frames/], [[join(dir, "partial"), "x.png"], /missing: Walk_0\.png/]]) {
        const result = python(join_, ...args);
        assert.equal(result.status, 1, result.output);
        assert.match(result.stderr, message);
        assert.doesNotMatch(result.stderr, /Traceback/);
      }
    });

    await t.test("join_clip_frames makes a row per clip and leaves out frames of an earlier run", {
      skip: pillowAvailable ? false : "Pillow unavailable to python3",
    }, () => {
      const frames = join(dir, "frames");
      mkdirSync(frames);
      const made = python("-c", "import sys\nfrom PIL import Image\nfor n in ('Walk_0','Walk_1','Walk_2','run_fast_0'):\n    Image.new('RGB', (50, 50), 'red').save(f'{sys.argv[1]}/{n}.png')", frames);
      assert.equal(made.status, 0, made.output);
      const sheet = () => {
        const out = join(dir, "sheets/sheet.png");
        const result = python(join(source, "join_clip_frames.py"), frames, out);
        assert.equal(result.status, 0, result.output);
        const png = readFileSync(out);
        return [png.readUInt32BE(16), png.readUInt32BE(20), result.stdout];
      };
      assert.deepEqual(sheet().slice(0, 2), [780, 520]);
      writeFileSync(join(frames, "clips.json"), JSON.stringify({ clips: [
        { name: "run/fast", frames: [{ file: "run_fast_0.png" }] },
        { name: "Walk", frames: [{ file: "Walk_0.png" }, { file: "Walk_1.png" }] }] }));
      const [width, height, printed] = sheet();
      assert.deepEqual([width, height], [520, 520]);
      assert.match(printed, /\['run\/fast', 'Walk'\]/);
    });
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("blender-voxel-character audits and renders an exported figure in Blender", {
  skip: blenderAvailable || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`,
  timeout: 180000,
}, async (t) => {
  const dir = mkdtempSync(join(tmpdir(), "akt-voxel-"));
  // The scripts run from a copy outside the repository: the skill must work when it is installed alone.
  const scripts = join(dir, "skill");
  cpSync(source, scripts, { recursive: true, filter: (path) => !path.includes("__pycache__") });
  const run = (script, ...args) => {
    const result = spawnSync(blender, ["-b", "--factory-startup", "--python-exit-code", "1", "--python", script, "--", ...args],
      { encoding: "utf8", timeout: 60000, maxBuffer: 4 * 1024 * 1024 });
    assert.ifError(result.error);
    return { ...result, output: result.stdout + result.stderr };
  };
  const file = (name) => join(dir, "fixture", name);
  const audit = (name, ...args) => {
    const result = run(join(scripts, "audit_glb.py"), file(name), "--cell", "0.025", ...args);
    const json = /^\{\n[\s\S]*?^\}$/m.exec(result.stdout);
    return { ...result, report: json && JSON.parse(json[0]) };
  };
  try {
    const built = run(fixture, join(dir, "fixture"));
    assert.equal(built.status, 0, built.output);

    await t.test("audit passes a figure on the lattice and names the part that is off", () => {
      const good = audit("hero.glb", "--height", "1.8", "--grounded", "--materials", "1", "--rest-only");
      assert.equal(good.status, 0, good.output);
      assert.equal(good.report.meshes, 4, "the display shape of bones is not counted");
      assert.equal(good.report.triangles, 48);
      assert.ok(good.report.max_grid_error_m < 1e-6);
      const off = audit("offgrid.glb");
      assert.equal(off.status, 1, off.output);
      assert.deepEqual(off.report.off_grid_meshes, ["Boot_L"]);
      assert.ok(Math.abs(off.report.max_grid_error_m - 0.01) < 1e-5);
    });

    await t.test("audit measures the default pose of an animated file, not its first clip", () => {
      const moving = audit("hero_anim.glb", "--height", "1.8", "--grounded");
      assert.equal(moving.status, 0, moving.output);
      assert.deepEqual(moving.report.clips, ["Walk", "walk", "Slash/Up"]);
      const strict = audit("hero_anim.glb", "--rest-only", "--materials", "1", "--height", "1.7");
      assert.equal(strict.status, 1);
      assert.deepEqual(strict.report.errors, ["Height differs from the requested height", "Unexpected material count",
        "Animation clips in rest-only deliverable"]);
    });

    await t.test("wrong input ends with one clear message", () => {
      for (const [script, args, message] of [
        ["audit_glb.py", [file("empty.glb"), "--cell", "0.025"], /empty\.glb has no character or equipment meshes/],
        ["audit_glb.py", [file("hero.glb"), "--cell", "0"], /use a positive --cell/],
        ["render_model_views.py", [file("sword.glb"), join(dir, "big"), "--height", "180"], /180\.00 m tall/],
        ["render_glb_clips.py", [file("hero.glb"), join(dir, "still")], /hero\.glb has no animation clips/],
      ]) {
        const result = run(join(scripts, script), ...args);
        assert.notEqual(result.status, 0, `${script} ${args.join(" ")}`);
        assert.match(result.output, message);
        assert.doesNotMatch(result.output, /Traceback/);
      }
    });

    await t.test("views have the stated scale and take the colour from the palette or the vertices", () => {
      const views = (name, ...args) => {
        const out = join(dir, "views", name);
        const result = run(join(scripts, "render_model_views.py"), file(name), out, ...args);
        assert.equal(result.status, 0, result.output);
        assert.doesNotMatch(result.output, /DeprecationWarning/);
        const side = (view) => readFileSync(join(out, `${view}.png`)).readUInt32BE(16);
        return { side, stats: JSON.parse(readFileSync(join(out, "stats.json"), "utf8")) };
      };
      const hero = views("hero_anim.glb", "--game-ppm", "60");
      assert.deepEqual(hero.stats.size_m, [0.55, 0.3, 1.8]);
      assert.equal(hero.stats.colour_shown_as, "TEXTURE");
      for (const view of ["front", "left", "back", "iso"]) assert.equal(hero.side(view), 1076, view);
      assert.equal(hero.side("game"), 124);
      assert.equal(views("sword.glb").stats.colour_shown_as, "VERTEX");
    });

    await t.test("each clip moves the rig with its own keys and gets its own files", () => {
      const out = join(dir, "clips");
      const result = run(join(scripts, "render_glb_clips.py"), file("hero_anim.glb"), out, "3");
      assert.equal(result.status, 0, result.output);
      const { clips } = JSON.parse(readFileSync(join(out, "clips.json"), "utf8"));
      assert.deepEqual(clips.map((c) => c.name), ["Walk", "walk", "Slash/Up"]);
      assert.deepEqual(clips.map((c) => c.frames[0].file), ["Walk_0.png", "walk-2_0.png", "Slash_Up_0.png"]);
      for (const clip of clips) for (const frame of clip.frames) assert.ok(existsSync(join(out, frame.file)), frame.file);
      const [walk, nod] = clips.map((c) => c.frames);
      assert.deepEqual(walk.map((f) => f.seconds), [0, 0.3333, 0.6667]);
      // The action holds a slot for the lantern before the slot of the rig: the leg must still swing forward or back.
      assert.ok(walk[1].high_m[1] > 0.6, JSON.stringify(walk[1]));
      assert.ok(Math.abs(walk[2].high_m[2] - 2.1) < 1e-3, "the lantern rises by 1 m");
      assert.ok(nod.every((f) => f.high_m[2] < 2), "the lantern is back in its place in the next clip");
    });

    assert.ok(!existsSync(join(scripts, "__pycache__")), "the scripts leave no bytecode in the skill");
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
