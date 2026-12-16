import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SKILLS = {
  "sfx-creator": ["references/recipes.md", "agents/openai.yaml"],
  mixamo: ["scripts/mixamo.py", "scripts/test_mixamo.py", "agents/openai.yaml"],
};
const dirOf = (name) => `collection/skills/${name}`;
const run = (args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });
const walk = (dir) => readdirSync(dir).flatMap((entry) => {
  const p = join(dir, entry);
  return statSync(p).isDirectory() ? walk(p) : [p];
});

test("sfx-creator and mixamo are listed and pass lint", () => {
  const listing = run(["list"]);
  for (const name of Object.keys(SKILLS)) {
    assert.match(listing, new RegExp(`\\b${name}\\b`));
    assert.match(run(["lint", name]), /No breaking provider-specific tokens found/);
  }
});

test("sfx-creator and mixamo install complete copies for both providers; mixamo's tests run from the copy", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-sfx-mixamo-"));
  try {
    run(["sync", ...Object.keys(SKILLS), "--provider", "claude,codex", "--dest", dir]);
    for (const base of [".claude/skills", ".agents/skills"]) {
      for (const [name, resources] of Object.entries(SKILLS)) {
        const installed = join(dir, base, name);
        for (const resource of ["SKILL.md", ...resources]) {
          // Sync points the Codex copy's documented paths at its own skills directory.
          const source = readFileSync(join(ROOT, dirOf(name), resource), "utf8");
          const expected = base === ".agents/skills" && resource.endsWith(".md")
            ? source.replaceAll(".claude/skills/", ".agents/skills/") : source;
          assert.equal(readFileSync(join(installed, resource), "utf8"), expected, `${base}/${name}/${resource}`);
        }
      }
      // network-free tests of the token handling and request helpers, run from the installed copy
      const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1" };
      for (const key of ["MIXAMO_TOKEN", "MIXAMO_TOKEN_FILE"]) delete env[key];
      execFileSync("python3", ["-B", "-m", "unittest", "discover", "-s", join(dir, base, "mixamo/scripts")], {
        encoding: "utf8", env, stdio: "pipe",
      });
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("sfx-creator and mixamo carry no machine paths, owner game names or tokens", () => {
  for (const name of Object.keys(SKILLS)) {
    for (const file of walk(join(ROOT, dirOf(name)))) {
      const text = readFileSync(file, "utf8");
      const where = relative(ROOT, file);
      assert.ok(!text.includes("/Users/"), `${where} contains /Users/`);
      assert.ok(!/metal-squad|last-man|IdeaProjects/i.test(text), `${where} names an owner project`);
      assert.ok(!/eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}/.test(text), `${where} looks like it holds a token`);
      assert.ok(!/\.properties\b/.test(text), `${where} names a token properties file`);
    }
  }
  const sfx = readFileSync(join(ROOT, dirOf("sfx-creator"), "SKILL.md"), "utf8");
  assert.match(sfx, /SFX_FACTORY/);
  assert.match(sfx, /paths\.sfx_factory/);
  assert.match(sfx, /stop and ask the user/);
  const mixamo = readFileSync(join(ROOT, dirOf("mixamo"), "SKILL.md"), "utf8");
  for (const key of ["--token-file", "MIXAMO_TOKEN", "MIXAMO_TOKEN_FILE"]) assert.ok(mixamo.includes(key), key);
});

test("sfx-creator and mixamo npm payload includes their resources, not bytecode", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-sfx-mixamo-pack-"));
  try {
    const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
    delete manifest.scripts;
    writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
    mkdirSync(join(dir, "collection"));
    cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
    for (const name of Object.keys(SKILLS)) cpSync(join(ROOT, dirOf(name)), join(dir, dirOf(name)), { recursive: true });
    mkdirSync(join(dir, dirOf("mixamo"), "scripts/__pycache__"), { recursive: true });
    writeFileSync(join(dir, dirOf("mixamo"), "scripts/__pycache__/mixamo.cpython-312.pyc"), "fixture");
    const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: dir, encoding: "utf8" }));
    const paths = pack.files.map(({ path }) => path);
    for (const [name, resources] of Object.entries(SKILLS)) {
      for (const resource of ["SKILL.md", ...resources]) assert.ok(paths.includes(`${dirOf(name)}/${resource}`), `missing ${name}/${resource}`);
    }
    assert.ok(!paths.some((p) => p.includes("__pycache__") || p.endsWith(".pyc")));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
