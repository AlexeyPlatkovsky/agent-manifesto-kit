import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { scanBundles, scanCatalog } from "../dist/catalog.js";
import { readRenames } from "../dist/renames.js";
import { sync } from "../dist/commands/sync.js";
import { adopt } from "../dist/commands/adopt.js";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const bundles = scanBundles();
const catalog = scanCatalog();

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    if (e.name.startsWith(".") || e.name === "__pycache__") return [];
    return e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)];
  });
}

async function quiet(fn) {
  const saved = [console.log, console.warn, console.error];
  const out = [];
  console.log = console.warn = console.error = (...a) => out.push(a.join(" "));
  try { return { code: await fn(), out: out.join("\n") }; } finally { [console.log, console.warn, console.error] = saved; }
}

function tempDir(t) {
  const dir = mkdtempSync(join(tmpdir(), "akt-lists-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return dir;
}

/** Relative path -> content of everything installed below a project. */
const tree = (dir) => new Map(walkAll(dir).map((f) => [f.slice(dir.length + 1), readFileSync(f, "utf8")]));
const walkAll = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walkAll(join(dir, e.name)) : [join(dir, e.name)]))
  .filter((f) => basename(f) !== ".agentkit-lock.json");

/** Names from the first column of a RECOMMENDS.md table; a recommended bundle covers what it lists. */
function companions(bundle) {
  if (!bundle.recommendsPath) return new Set();
  const names = [...readFileSync(bundle.recommendsPath, "utf8").matchAll(/^\|\s*`([^`]+)`\s*\|/gm)].map(([, name]) => name);
  return new Set(names.flatMap((name) => [name, ...(bundles.find((b) => b.name === name)?.items.map((i) => i.name) ?? [])]));
}

/** Pool names a capability's files mention: `name`, skills/name/, ../name/, or a hyphenated name in plain text. */
function mentions(item, names) {
  const files = item.isDir ? walk(item.sourceCopyPath).filter((f) => /\.(md|ya?ml|json|py|mjs|sh)$/.test(f)) : [item.sourceCopyPath];
  const found = new Set();
  for (const file of files) {
    const text = readFileSync(file, "utf8");
    for (const [, name] of text.matchAll(/(?:`|skills\/|\.\.\/|\$)([a-z][a-z0-9-]+)(?=[`/\s"',.)])/g)) if (names.has(name)) found.add(name);
    for (const [name] of text.matchAll(/(?<![\w./-])[a-z][a-z0-9]*(?:-[a-z0-9]+)+(?![\w-])/g)) if (names.has(name)) found.add(name);
  }
  found.delete(item.name);
  return found;
}

/** Words that are a skill's name and also mean something else in a bundle: sdd's `roadmap` is a document kind. */
const NOT_A_SKILL = new Set(["sdd: roadmap"]);

test("a bundle has or recommends every skill and agent that its skills name", () => {
  const names = new Set(catalog.filter((c) => c.type === "skill" || c.type === "agent").map((c) => c.name));
  const missing = [];
  for (const bundle of bundles) {
    const known = new Set([...bundle.items.map((i) => i.name), ...companions(bundle)]);
    for (const item of bundle.items) {
      for (const name of mentions(item, names)) if (!known.has(name) && !NOT_A_SKILL.has(`${bundle.name}: ${name}`)) missing.push(`${bundle.name}: ${item.name} names ${name}`);
    }
  }
  assert.deepEqual(missing, [], "add the skill to bundle.json, or to the bundle's RECOMMENDS.md as optional");
});

test("RECOMMENDS.md names only what the kit has and what the bundle does not install", () => {
  for (const bundle of bundles.filter((b) => b.recommendsPath)) {
    for (const [, name] of readFileSync(bundle.recommendsPath, "utf8").matchAll(/^\|\s*`([^`]+)`\s*\|/gm)) {
      const external = new RegExp(`^\\|\\s*\`${name}\`\\s*\\|[^|]*\\|\\s*https://`, "m").test(readFileSync(bundle.recommendsPath, "utf8"));
      assert.ok(external || catalog.some((c) => c.name === name) || bundles.some((b) => b.name === name), `${bundle.name}: unknown companion ${name}`);
      assert.ok(!bundle.items.some((i) => i.name === name), `${bundle.name}: ${name} is installed already`);
    }
  }
});

test("a bundle folder with its own skill is refused with the way to fix it", (t) => {
  const kit = tempDir(t);
  mkdirSync(join(kit, "collection/bundles/old/skills/own"), { recursive: true });
  writeFileSync(join(kit, "collection/bundles/old/skills/own/SKILL.md"), "---\nname: own\ndescription: x\n---\n");
  assert.throws(() => scanBundles(kit), /bundle "old" has a folder skills\/; move it to collection\/skills\/ and name the items in bundle\.json/);
});

test("bundles own no skills or agents, and every README names what its bundle installs", () => {
  for (const bundle of bundles) {
    for (const folder of ["skills", "agents"]) assert.ok(!existsSync(join(bundle.dir, folder)), `${bundle.name}/${folder} belongs in the pool`);
    const readme = readFileSync(join(bundle.dir, "README.md"), "utf8");
    for (const { name } of bundle.items) assert.ok(readme.includes(name), `${bundle.name}/README.md does not name ${name}`);
  }
});

test("every former name leads to a name that exists, and no former name is in use", () => {
  const known = new Set([...catalog.map((c) => c.name), ...bundles.map((b) => b.name)]);
  const renames = readRenames();
  assert.ok(renames.size > 15);
  for (const { from, to, since } of renames.values()) {
    assert.ok(!known.has(from), `${from} is in use`);
    if (to) assert.ok(known.has(to), `${from} -> ${to}, which does not exist`);
    assert.match(since, /^\d+\.\d+\.\d+$/);
  }
  const current = catalog.map((c) => c.sourcePath).filter((f) => /SKILL\.md$/.test(f));
  for (const file of current) {
    for (const { from } of renames.values()) {
      const text = readFileSync(file, "utf8").replaceAll("references/session-retro.md", "").replaceAll("[session-retro.md]", "");
      if (from.includes("-")) assert.ok(!new RegExp(`(?<![\\w-])${from}(?![\\w-])`).test(text), `${file} names ${from}`);
    }
  }
});

const PORTABLE = ["assets", "blender-3d", "blender-film"];

test("each portable bundle installs into an empty project, alone and for both providers", async (t) => {
  for (const name of PORTABLE) {
    const dir = tempDir(t);
    const { code, out } = await quiet(() => sync({ names: [name], projectRoot: dir }));
    assert.equal(code, 0, out);
    const { items } = bundles.find((b) => b.name === name);
    assert.ok(items.length >= 8, `${name} lists its skills`);
    for (const { name: item, type } of items) {
      if (type === "skill") for (const root of [".claude", ".agents"]) assert.ok(existsSync(join(dir, root, "skills", item, "SKILL.md")), `${name}: ${item}`);
      else for (const file of [`.claude/agents/${item}.md`, `.codex/agents/${item}.toml`]) assert.ok(existsSync(join(dir, file)), `${name}: ${file}`);
    }
  }
});

test("the portable bundles share skills without conflicts, and removing one leaves the others whole", async (t) => {
  const all = tempDir(t);
  const { code, out } = await quiet(() => sync({ names: PORTABLE, projectRoot: all }));
  assert.equal(code, 0, out);
  assert.doesNotMatch(out, /! kept/);
  for (const gone of PORTABLE) {
    const rest = PORTABLE.filter((n) => n !== gone);
    const [removed, fresh] = [tempDir(t), tempDir(t)];
    await quiet(() => sync({ names: PORTABLE, projectRoot: removed }));
    assert.equal((await quiet(() => sync({ names: [], remove: [gone], projectRoot: removed }))).code, 0);
    await quiet(() => sync({ names: rest, projectRoot: fresh }));
    assert.deepEqual([...tree(removed).keys()].sort(), [...tree(fresh).keys()].sort(), `without ${gone}`);
    assert.deepEqual(tree(removed), tree(fresh), `without ${gone}`);
  }
});

test("adopting a second bundle does not ask about or rewrite the skills both have", async (t) => {
  const dir = tempDir(t);
  assert.equal((await quiet(() => adopt({ name: "blender-3d", provider: "claude", projectRoot: dir }))).code, 0);
  const before = tree(dir);
  const { code, out } = await quiet(() => adopt({ name: "assets", provider: "claude", projectRoot: dir }));
  assert.equal(code, 0);
  assert.match(out, /= skill mixamo \(already installed\)/);
  const after = tree(dir);
  for (const [file, text] of before) assert.equal(after.get(file), text, file);
});

test("links in the README files, the changelog and the notice resolve", () => {
  const files = ["README.md", "CHANGELOG.md", "collection/NOTICE.md",
    ...bundles.flatMap((b) => ["README.md", "RECOMMENDS.md"].map((f) => join("collection/bundles", b.name, f)))];
  for (const file of files.filter((f) => existsSync(join(ROOT, f)))) {
    for (const [, target] of readFileSync(join(ROOT, file), "utf8").matchAll(/\]\(<?([^)>#\s]+)/g)) {
      if (!/^[a-z]+:/.test(target)) assert.ok(existsSync(join(ROOT, dirname(file), target)), `${file} links to missing ${target}`);
    }
  }
});

test("npm ships the pool, the lists and the rename map", () => {
  assert.ok(JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8")).files.includes("collection"));
  assert.ok(existsSync(join(ROOT, "collection/renames.json")));
});
