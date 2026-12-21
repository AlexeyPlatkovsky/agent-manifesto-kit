import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

// Catalog, lint, sync and npm payload coverage for this skill lives in game-art-skills.test.js.
const scripts = fileURLToPath(new URL("../collection/skills/realistic-reference-blender/scripts/", import.meta.url));
const fixture = (name) => fileURLToPath(new URL(`./fixtures/${name}`, import.meta.url));
const numpyAvailable = spawnSync("python3", ["-c", "import numpy"]).status === 0;
const blender = process.env.BLENDER || "blender";
const blenderAvailable = spawnSync(blender, ["--version"]).status === 0;

test("realistic-reference-blender algorithms.py", {
  skip: numpyAvailable ? false : "NumPy unavailable to python3",
}, () => {
  const result = spawnSync("python3", ["-B", fixture("realistic-reference-algorithms.py"), join(scripts, "algorithms.py")], {
    encoding: "utf8", timeout: 60000,
  });
  assert.equal(result.status, 0, result.stdout + result.stderr);
});

test("realistic-reference-blender audit.py and landmarks.py in Blender", {
  skip: blenderAvailable || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`,
  timeout: 180000,
}, async (t) => {
  const dir = mkdtempSync(join(tmpdir(), "akt-realistic-"));
  const run = (blend, script, args) => {
    const result = spawnSync(blender, ["-b", "--factory-startup", "--disable-autoexec", ...(blend ? [blend] : []),
      "--python-exit-code", "1", "--python", script, "--", ...args], { encoding: "utf8", timeout: 60000 });
    assert.ifError(result.error);
    return { ...result, output: result.stdout + result.stderr };
  };
  const read = (file) => JSON.parse(readFileSync(file, "utf8"));
  try {
    const blend = join(dir, "scene.blend");
    const built = run(null, fixture("realistic-reference-scene.py"), [blend]);
    assert.equal(built.status, 0, built.output);
    let n = 0;
    const audit = (args) => {
      const report = join(dir, `audit-${++n}.json`);
      return { ...run(blend, join(scripts, "audit.py"), ["--report", report, ...args]), report };
    };

    await t.test("landmarks behind, beyond clipping or outside the frame are not inside", () => {
      const spec = join(dir, "points.json");
      const report = join(dir, "projected.json");
      writeFileSync(spec, JSON.stringify({
        image_px: [1600, 900], subject_box_px: [0, 0, 1600, 900],
        points: ["front", "behind", "too far", "off frame"].map((name) => ({ label: name, object: name, xy: [800, 450] })),
      }));
      const result = run(blend, join(scripts, "landmarks.py"), ["--spec", spec, "--report", report]);
      assert.equal(result.status, 0, result.output);
      const data = read(report);
      const points = Object.fromEntries(data.points.map((point) => [point.label, point]));
      assert.equal(points.front.inside_frame, true);
      assert.ok(points.front.error_fraction < 1e-4);
      // The point behind the camera projects to the centre too, so only the depth sign can reject it.
      assert.ok(points.behind.error_fraction < 1e-4);
      for (const name of ["behind", "too far", "off frame"]) assert.equal(points[name].inside_frame, false, name);
      assert.equal(data.outside, 3);
    });

    await t.test("audit counts an exact collection and measures the motion", () => {
      const contacts = join(dir, "contacts.json");
      writeFileSync(contacts, JSON.stringify([["foot", 1, 5], ["foot", 5, 11]]));
      const counted = audit(["--collection", "Asset"]);
      assert.equal(counted.status, 0, counted.output);
      assert.equal(read(counted.report).triangles, 1);
      assert.equal(read(counted.report).motion, undefined);
      const moved = audit(["--rig", "Rig", "--root", "root", "--period", "10", "--contacts", contacts]);
      assert.equal(moved.status, 0, moved.output);
      const { motion, frame } = read(moved.report);
      assert.equal(frame, 3);
      assert.ok(Math.abs(motion.travel[0] - 2) < 1e-4, JSON.stringify(motion.travel));
      assert.ok(motion.max_endpoint_position_error < 1e-4);
      assert.ok(motion.stance_drift[0].max_distance < 1e-4);
      assert.ok(Math.abs(motion.stance_drift[1].max_distance - 2) < 1e-4);
    });

    await t.test("audit rejects every partial motion request", () => {
      const contacts = join(dir, "partial.json");
      writeFileSync(contacts, "[]");
      for (const args of [
        ["--rig", "Rig"], ["--root", "root"], ["--period", "10"], ["--contacts", contacts],
        ["--rig", "Rig", "--root", "root"], ["--rig", "Rig", "--period", "10"], ["--root", "root", "--period", "10"],
        ["--rig", "Rig", "--root", "root", "--period", "0"],
      ]) {
        const result = audit(args);
        assert.notEqual(result.status, 0, args.join(" "));
        assert.match(result.output, /Supply --rig, --root and positive --period together/, args.join(" "));
        assert.ok(!existsSync(result.report), args.join(" "));
      }
    });
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
