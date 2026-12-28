import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, linkSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFile, execFileSync, spawnSync } from "node:child_process";
import { promisify } from "node:util";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SKILLS = {
  "concept-scene-builder": ["references/field-lessons.md", "references/foundations.md",
    "references/kit-and-layout.md", "references/assets.md", "references/defect-pass.md",
    "references/assembly-and-look.md", "scripts/snapshot.sh", "scripts/grid_overlay.py", "scripts/crop.py",
    "scripts/blend.py", "scripts/test_tools.py", "agents/openai.yaml"],
  "blender-machine": ["assets/spec.example.yaml", "scripts/validate.py", "scripts/solidkit.py", "scripts/section.py",
    "scripts/mesh_fidelity.py", "references/brief.md", "references/solids.md", "references/generated-mesh.md",
    "references/field-lessons.md", "references/foundations.md", "references/concept.md", "references/profiles.md",
    "references/blueprint.md", "references/detailing.md", "references/review.md",
    "references/export-and-validation.md", "references/game-mesh.md", "scripts/snapshot.sh", "agents/openai.yaml"],
  "blender-hero-prop": ["references/reference-and-spec.md", "references/wear-description.md",
    "references/build-and-transfer.md", "references/review.md", "references/wear-language.md", "references/field-lessons.md",
    "references/examples/postbox_blender.py", "assets/templates/agent_brief.md", "assets/templates/rubric.json",
    "assets/templates/zones.json", "scripts/init_workspace.sh", "scripts/wear_stats.py", "scripts/overlay_masks.py", "scripts/codex_review.sh",
    "scripts/measure_silhouette.py", "scripts/blender/studio.py", "scripts/threejs/studio.js", "scripts/godot/capture.gd",
    "scripts/test_tools.py", "agents/openai.yaml"],
  "blender-realistic-model": ["references/production.md", "references/tools.md", "scripts/algorithms.py",
    "scripts/audit.py", "scripts/landmarks.py", "agents/openai.yaml"],
};
const PY_TESTED = new Set(["concept-scene-builder", "blender-hero-prop"]);
const run = (args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });
const python = (args) => execFileSync("python3", ["-B", ...args], {
  encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" }, stdio: "pipe",
});
const blender = process.env.BLENDER || "blender";
const blenderAvailable = spawnSync(blender, ["--version"], { encoding: "utf8" }).status === 0;

for (const [name, resources] of Object.entries(SKILLS)) {
  test(`${name} installs complete copies for both providers and passes lint`, async () => {
    const dir = mkdtempSync(join(tmpdir(), `akt-${name}-`));
    try {
      assert.match(run(["list"]), new RegExp(name));
      assert.match(run(["lint", name]), /No breaking provider-specific tokens found/);
      run(["sync", name, "--provider", "claude,codex", "--dest", dir]);
      const suites = [];
      for (const base of [".claude/skills", ".agents/skills"]) {
        const installed = join(dir, base, name);
        for (const resource of ["SKILL.md", ...resources]) {
          // Sync points the Codex copy's documented paths at its own skills directory.
          const source = readFileSync(join(ROOT, "collection/skills", name, resource), "utf8");
          const expected = base === ".agents/skills" && resource.endsWith(".md")
            ? source.replaceAll(".claude/skills/", ".agents/skills/") : source;
          assert.equal(readFileSync(join(installed, resource), "utf8"), expected, resource);
        }
        if (PY_TESTED.has(name)) suites.push(promisify(execFile)("python3", ["-B", "-m", "unittest", "discover", "-s", join(installed, "scripts")],
          { encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } }));
        else for (const script of resources.filter((r) => r.endsWith(".py"))) {
          python(["-c", "import ast,sys; ast.parse(open(sys.argv[1]).read())", join(installed, script)]);
        }
      }
      await Promise.all(suites); // both copies at the same time
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });

  test(`${name} npm payload includes its resources, not bytecode`, () => {
    const dir = mkdtempSync(join(tmpdir(), `akt-${name}-pack-`));
    const skill = `collection/skills/${name}`;
    try {
      const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
      delete manifest.scripts;
      writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
      mkdirSync(join(dir, "collection"));
      cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
      cpSync(join(ROOT, skill), join(dir, skill), { recursive: true });
      mkdirSync(join(dir, skill, "scripts/__pycache__"), { recursive: true });
      writeFileSync(join(dir, skill, "scripts/__pycache__/x.pyc"), "fixture");
      const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: dir, encoding: "utf8" }));
      const paths = pack.files.map(({ path }) => path);
      for (const resource of ["SKILL.md", ...resources]) assert.ok(paths.includes(`${skill}/${resource}`), `missing ${resource}`);
      assert.ok(!paths.some((p) => p.includes("__pycache__") || p.endsWith(".pyc")));
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });
}

test("blender-machine validate.py passes a sound unit and fails a colliding one", {
  skip: blenderAvailable || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`,
  timeout: 180000,
}, () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-machine-validate-"));
  const fixture = fileURLToPath(new URL("./fixtures/blender-machine-unit.py", import.meta.url));
  const validate = join(ROOT, "collection/skills/blender-machine/scripts/validate.py");
  const blend = (args) => spawnSync(blender, ["-b", "--factory-startup", ...args], { encoding: "utf8", timeout: 60000 });
  try {
    const spec = join(dir, "spec.json");
    writeFileSync(spec, JSON.stringify({
      profile: "walker", hardpoints: [{ id: "gun" }], budgets: { tris_lod0: 1000 }, min_support_margin_m: 0.1,
      test_poses: { lean: { torso: [10, 0, 0] } },
      sweeps: { twist: { bone: "torso", axis: "y", from: -90, to: 90, step: 90 } },
    }));
    for (const [mode, status] of [["ok", 0], ["collide", 1]]) {
      const file = join(dir, `${mode}.blend`);
      assert.equal(blend(["--python-exit-code", "1", "--python", fixture, "--", file, mode]).status, 0, `fixture ${mode}`);
      const out = join(dir, `${mode}.json`);
      const result = blend([file, "--python", validate, "--", "--spec", spec, "--out", out]);
      assert.equal(result.status, status, result.stdout + result.stderr);
      const report = JSON.parse(readFileSync(out, "utf8"));
      assert.equal(report.passed, status === 0);
      assert.deepEqual(Object.keys(report.poses), ["rest", "lean", "twist@-90", "twist@0", "twist@90"]);
      if (mode === "ok") assert.ok(report.poses.rest.support_margin_m > 0.1);
      else assert.ok(report.failures.every((f) => /colliding pairs/.test(f)));
    }
    // A bad spec is a failure, never a silent pass: exit 1 and the old passing report is replaced.
    const out = join(dir, "ok.json");
    const bad = join(dir, "bad.json");
    writeFileSync(bad, JSON.stringify({ test_poses: { reach: { no_such_bone: [10, 0, 0] } } }));
    const result = blend([join(dir, "ok.blend"), "--python", validate, "--", "--spec", bad, "--out", out]);
    assert.equal(result.status, 1, result.stdout + result.stderr);
    const report = JSON.parse(readFileSync(out, "utf8"));
    assert.equal(report.passed, false);
    assert.match(report.failures[0], /unknown bone no_such_bone/);
    // A pose named "rest" would replace the baseline of the joint check.
    writeFileSync(bad, JSON.stringify({ test_poses: { rest: { arm: [180, 0, 0] } } }));
    assert.equal(blend([join(dir, "ok.blend"), "--python", validate, "--", "--spec", bad, "--out", out]).status, 1);
    assert.match(JSON.parse(readFileSync(out, "utf8")).failures[0], /test_poses\.rest: the name is taken/);
    // --out must not overwrite the spec, under its own name or through a link.
    const before = readFileSync(spec, "utf8");
    const link = join(dir, "link.json");
    linkSync(spec, link);
    for (const target of [spec, link]) {
      const refused = blend([join(dir, "ok.blend"), "--python", validate, "--", "--spec", spec, "--out", target]);
      assert.match(refused.stdout + refused.stderr, /--out names the spec file/);
      assert.equal(readFileSync(target, "utf8"), before);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("blender-machine validate.py sees joint collisions, poses the rig does not reach and clip frames", {
  skip: blenderAvailable || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`,
  timeout: 240000,
}, () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-machine-joints-"));
  const fixture = fileURLToPath(new URL("./fixtures/blender-machine-unit.py", import.meta.url));
  const validate = join(ROOT, "collection/skills/blender-machine/scripts/validate.py");
  const blend = (args) => spawnSync(blender, ["-b", "--factory-startup", ...args], { encoding: "utf8", timeout: 60000 });
  const check = (mode, name, spec) => {
    const file = join(dir, `${mode}.blend`);
    const out = join(dir, `${name}.json`);
    writeFileSync(join(dir, `${name}.spec.json`), JSON.stringify({ profile: "walker", ...spec }));
    const result = blend([file, "--python", validate, "--", "--spec", join(dir, `${name}.spec.json`), "--out", out]);
    return { status: result.status, log: result.stdout + result.stderr, ...JSON.parse(readFileSync(out, "utf8")) };
  };
  try {
    for (const mode of ["ok", "limited", "clip", "hidden", "excluded"]) {
      assert.equal(blend(["--python-exit-code", "1", "--python", fixture, "--", join(dir, `${mode}.blend`), mode]).status, 0, mode);
    }
    // The arm hangs on the torso bone: folded back by half a turn it ends up inside the torso.
    const fold = { test_poses: { fold: { arm: [180, 0, 0] } } };
    const joint = check("ok", "joint", fold);
    assert.equal(joint.status, 1, joint.log);
    assert.deepEqual(joint.poses.fold.collisions, []);
    assert.deepEqual(joint.poses.fold.joint_collisions.map((p) => p.sort()), [["ct__torso", "ra__arm"]]);
    assert.deepEqual(joint.failures, ["pose fold: 1 pairs collide at a joint: ct__torso x ra__arm"]);
    const allowed = check("ok", "allowed", { ...fold, allowed_contacts: [["ra__arm", "ct__torso"]] });
    assert.equal(allowed.status, 0, allowed.log);

    // Blender does not move a hidden object with its bone, so the check has to show it first.
    const hidden = check("hidden", "hidden", fold);
    assert.deepEqual(hidden.failures, joint.failures, hidden.log);
    const excluded = check("excluded", "excluded", {});
    assert.equal(excluded.status, 1, excluded.log);
    assert.deepEqual(excluded.static.parts_in_hidden_collections, ["ra__arm"]);

    const held = check("limited", "held", fold);
    assert.equal(held.status, 1, held.log);
    assert.match(held.failures.join("\n"), /pose fold: bone arm does not reach it \(off by 150\.0 degrees/);
    const within = check("limited", "within", { test_poses: { lift: { arm: [20, 0, 0] } } });
    assert.equal(within.status, 0, within.log);

    const clip = check("clip", "clip", { clips: { fold: { step: 4 } } });
    assert.equal(clip.status, 1, clip.log);
    assert.deepEqual(Object.keys(clip.poses), ["rest", "fold#1", "fold#5", "fold#9", "fold#11"]);
    assert.equal(clip.poses["fold#1"].joint_collisions.length, 0);
    assert.equal(clip.poses["fold#11"].joint_collisions.length, 1);
    const missing = check("clip", "missing", { clips: { walk: {} } });
    assert.match(missing.failures[0], /no action 'walk'/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("blender-machine mesh_fidelity.py counts kept vertices and surface deviation", {
  skip: blenderAvailable || process.env.BLENDER ? false : `Blender unavailable (${blender}); set BLENDER or add blender to PATH`,
  timeout: 120000,
}, () => {
  const fixture = fileURLToPath(new URL("./fixtures/blender-machine-fidelity.py", import.meta.url));
  const scripts = join(ROOT, "collection/skills/blender-machine/scripts");
  const result = spawnSync(blender, ["-b", "--factory-startup", "--python-exit-code", "1", "--python", fixture, "--", scripts],
    { encoding: "utf8", timeout: 60000 });
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /FIDELITY TEST OK/);
});
