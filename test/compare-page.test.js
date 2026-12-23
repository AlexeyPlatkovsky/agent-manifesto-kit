import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SKILL = join(ROOT, "collection/skills/compare-page");
const walk = (dir) => readdirSync(dir).flatMap((e) => (statSync(join(dir, e)).isDirectory() ? walk(join(dir, e)) : [join(dir, e)]));

/** A .glb whose one mesh of two triangles is used by two nodes. */
function glb(extra = {}) {
  const gltf = {
    asset: { version: "2.0" }, nodes: [{ mesh: 0 }, { mesh: 0 }], materials: [{}],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }], accessors: [{ count: 4 }, { count: 6 }], ...extra,
  };
  let json = JSON.stringify(gltf);
  json += " ".repeat((4 - (json.length % 4)) % 4);
  const head = Buffer.alloc(20);
  head.write("glTF");
  [2, 20 + json.length, json.length, 0x4e4f534a].forEach((v, i) => head.writeUInt32LE(v, 4 + i * 4));
  return Buffer.concat([head, Buffer.from(json)]);
}

function setup(t) {
  const dir = mkdtempSync(join(tmpdir(), "akt-compare-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  mkdirSync(join(dir, "src"));
  writeFileSync(join(dir, "src/a.glb"), glb());
  const page = join(dir, "site/topic");
  const make = (items, group = {}, spec = {}) => {
    writeFileSync(join(dir, "src/spec.json"), JSON.stringify({ title: "T", groups: [{ type: "model", items, ...group }], ...spec }));
    return spawnSync("python3", ["-B", join(SKILL, "scripts/make_page.py"), join(dir, "src/spec.json"), page], { encoding: "utf8" });
  };
  return { dir, page, make };
}
const pair = [{ name: "Before", file: "a.glb" }, { name: "After", file: "a.glb", facts: { GPU: "5 ms" } }];

test("compare-page builds a self-contained page with measured facts and can rebuild it", (t) => {
  const { dir, page, make } = setup(t);
  for (let round = 0; round < 2; round += 1) {
    const done = make(pair);
    assert.equal(done.status, 0, done.stderr);
  }
  const [group] = JSON.parse(readFileSync(join(page, "data.json"), "utf8")).groups;
  assert.deepEqual(group.modes, ["cards", "slider"]);
  assert.equal(group.items[0].facts.Triangles, "4", "a mesh used by two nodes counts twice");
  assert.equal(group.items[1].facts.GPU, "5 ms");
  for (const name of ["index.html", "app.js", "models.js", "media/0_0.glb", "media/0_1.glb"]) assert.ok(existsSync(join(page, name)), name);
  assert.ok(existsSync(join(dir, "site/compare-page-lib/three.module.js")));
});

test("compare-page refuses input it cannot show and folders it did not make", (t) => {
  const { dir, page, make } = setup(t);
  assert.match(make([{ name: "x", file: "missing.glb" }]).stderr, /missing file/);
  assert.match(make(pair, { type: "sound" }).stderr, /type must be/);
  assert.match(make(pair, { pair: [0, 5] }).stderr, /valid pair/);
  for (const modes of [["card"], [], "slider", ["cards", "sliders"]]) assert.match(make(pair, { modes }).stderr, /modes must be/, JSON.stringify(modes));
  writeFileSync(join(dir, "src/packed.glb"), glb({ extensionsRequired: ["KHR_draco_mesh_compression"] }));
  assert.match(make([{ name: "x", file: "packed.glb" }]).stderr, /without compression/);
  assert.ok(!existsSync(page), "a refused spec writes nothing");
  writeFileSync(join(dir, "src/split.glb"), glb({ images: [{ uri: "tex.png" }] }));
  assert.match(make([{ name: "x", file: "split.glb" }]).stderr, /self-contained/);
  mkdirSync(join(dir, "site/compare-page-lib"), { recursive: true });
  assert.match(make(pair).stderr, /did not make/, "a library folder without the marker is not ours");
  rmSync(join(dir, "site/compare-page-lib"), { recursive: true });
  mkdirSync(page, { recursive: true });
  writeFileSync(join(page, "data.json"), "{}");
  writeFileSync(join(page, "mine.txt"), "user");
  assert.match(make(pair).stderr, /did not make/);
  assert.equal(readFileSync(join(page, "mine.txt"), "utf8"), "user");
});

test("compare-page ships its viewer with the license and no machine paths or remote code", () => {
  assert.match(readFileSync(join(SKILL, "assets/lib/LICENSE"), "utf8"), /MIT License/);
  for (const file of walk(SKILL).filter((f) => !f.includes("/lib/"))) {
    assert.ok(!/\/Users\/|IdeaProjects/.test(readFileSync(file, "utf8")), file);
  }
  assert.ok(!/https?:/.test(readFileSync(join(SKILL, "assets/index.html"), "utf8")));
  for (const name of ["app.js", "models.js"]) {
    execFileSync(process.execPath, ["--input-type=module", "--check"], { input: readFileSync(join(SKILL, "assets", name)) });
  }
});

test("compare-page does not warn about sizes it cannot read", (t) => {
  const { dir, make } = setup(t);
  const png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";
  writeFileSync(join(dir, "src/a.png"), Buffer.from(png, "base64"));
  writeFileSync(join(dir, "src/b.svg"), '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>');
  const done = make([{ name: "PNG", file: "a.png" }, { name: "SVG", file: "b.svg" }], { type: "image" });
  assert.equal(done.status, 0, done.stderr);
  assert.doesNotMatch(done.stdout, /sizes differ/);
});

test("compare-page installs complete, working copies for both providers", (t) => {
  const { dir } = setup(t);
  execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), "sync", "compare-page", "--provider", "claude,codex", "--dest", dir]);
  const sources = walk(SKILL).filter((f) => !f.includes("__pycache__"));
  for (const base of [".claude/skills", ".agents/skills"]) {
    const installed = join(dir, base, "compare-page");
    for (const file of sources) {
      const copy = join(installed, relative(SKILL, file));
      assert.ok(existsSync(copy), copy);
      if (!file.endsWith(".md")) assert.deepEqual(readFileSync(copy), readFileSync(file), copy);
    }
    const text = readFileSync(join(installed, "SKILL.md"), "utf8");
    assert.ok(text.includes(`${base}/compare-page/scripts/make_page.py`));
    assert.doesNotMatch(text, /\.(claude|codex|ai)\/launch\.json/, "the launch file is not a provider path");
    writeFileSync(join(dir, "src/spec.json"), JSON.stringify({ title: "T", groups: [{ type: "model", items: pair }] }));
    execFileSync("python3", ["-B", join(installed, "scripts/make_page.py"), join(dir, "src/spec.json"), join(dir, base, "site/topic")]);
  }
});

test("compare-page npm payload includes the nested viewer files", (t) => {
  const { dir } = setup(t);
  const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
  delete manifest.scripts;
  writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
  mkdirSync(join(dir, "collection"));
  cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
  const target = join(dir, "collection/skills/compare-page");
  cpSync(SKILL, target, { recursive: true });
  const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: dir, encoding: "utf8" }));
  const paths = new Set(pack.files.map(({ path }) => path));
  for (const file of walk(SKILL).filter((f) => !f.includes("__pycache__"))) {
    assert.ok(paths.has(`collection/skills/compare-page/${relative(SKILL, file).split("\\").join("/")}`), file);
  }
});
