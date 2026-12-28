import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFile, execFileSync } from "node:child_process";
import { promisify } from "node:util";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SKILL = "collection/skills/astro-preview";
const resources = ["scripts/portal.py", "scripts/test_portal.py", "references/manifest.md", "references/update.md",
  "references/previewing.md", "references/reviews.md"];
const run = (args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });

test("Astro Preview installs complete copies for both providers and passes lint", async () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-astro-preview-"));
  try {
    assert.match(run(["list"]), /astro-preview/);
    assert.match(run(["lint", "astro-preview"]), /No breaking provider-specific tokens found/);
    run(["sync", "astro-preview", "--provider", "claude,codex", "--dest", dir]);
    const suites = [];
    for (const base of [".claude/skills", ".agents/skills"]) {
      const installed = join(dir, base, "astro-preview");
      for (const resource of ["SKILL.md", ...resources]) {
        // Sync points the Codex copy's documented paths at its own skills directory.
        const source = readFileSync(join(ROOT, SKILL, resource), "utf8");
        const expected = base === ".agents/skills" && resource.endsWith(".md")
          ? source.replaceAll(".claude/skills/", ".agents/skills/") : source;
        assert.equal(readFileSync(join(installed, resource), "utf8"), expected, resource);
      }
      // the portal tool's own tests (git repositories in temp folders, a fake claude CLI), from the installed copy
      // in two shares, because the update tests take as long as all the others together
      const names = [...readFileSync(join(installed, "scripts/test_portal.py"), "utf8").matchAll(/^class (\w+)\(/gm)].map(([, n]) => `test_portal.${n}`);
      assert.ok(names.includes("test_portal.Update"));
      for (const share of [names.filter((n) => n === "test_portal.Update"), names.filter((n) => n !== "test_portal.Update")]) {
        suites.push(promisify(execFile)("python3", ["-B", "-m", "unittest", ...share], {
          cwd: join(installed, "scripts"), encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" },
        }));
      }
    }
    await Promise.all(suites); // both copies at the same time
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("Astro Preview skill text has no machine-specific or home skill paths", () => {
  for (const resource of ["SKILL.md", ...resources]) {
    const text = readFileSync(join(ROOT, SKILL, resource), "utf8");
    assert.doesNotMatch(text, /\/Users\/|~\/Documents|~\/\.claude/, resource);
  }
});

test("Astro Preview npm payload includes its scripts and reference, not bytecode", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-astro-preview-pack-"));
  try {
    const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
    delete manifest.scripts;
    writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
    mkdirSync(join(dir, "collection"));
    cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
    cpSync(join(ROOT, SKILL), join(dir, SKILL), { recursive: true });
    mkdirSync(join(dir, SKILL, "scripts/__pycache__"), { recursive: true });
    writeFileSync(join(dir, SKILL, "scripts/__pycache__/portal.pyc"), "fixture");
    const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: dir, encoding: "utf8" }));
    const paths = pack.files.map(({ path }) => path);
    for (const resource of ["SKILL.md", ...resources]) assert.ok(paths.includes(`${SKILL}/${resource}`), `missing ${resource}`);
    assert.ok(!paths.some((p) => p.includes("__pycache__") || p.endsWith(".pyc")));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
