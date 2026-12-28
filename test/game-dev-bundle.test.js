import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const BUNDLE = "collection/bundles/game-dev";
const SETUP = "collection/skills/game-dev-setup";
const SKILLS = ["game-dev-setup", "game-planning", "game-code", "game-testing", "game-delegation", "game-performance",
  "game-playtest"];
const AGENTS = ["game-code-reviewer", "game-visual-reviewer", "game-image-generator"];
const SETUP_RESOURCES = ["scripts/audit.py", "scripts/install.py", "scripts/check.py", "scripts/delegate.py",
  "scripts/balance.py", "scripts/pyramid.py", "scripts/instruction_size.py", "scripts/code_size.py", "scripts/gamedev_config.py",
  "scripts/test_game_dev.py", "scripts/prompts/code_review.md", "scripts/prompts/visual_review.md",
  "scripts/prompts/image.md", "assets/agents-section.md", "references/config.md", "agents/openai.yaml"];
const run = (args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });
const py = (args, opts = {}) => execFileSync("python3", ["-B", ...args], {
  encoding: "utf8", stdio: "pipe", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" }, ...opts,
});

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)]);
}

test("game-dev bundle is listed with its skills and agents and passes lint", () => {
  const listing = run(["list", "bundles"]);
  assert.match(listing, /game-dev/);
  for (const name of [...SKILLS, ...AGENTS]) assert.match(listing, new RegExp(name));
  assert.match(run(["lint"]), /No breaking provider-specific tokens found/);
  assert.ok(existsSync(join(ROOT, BUNDLE, "RECOMMENDS.md")));
});

test("game-dev sync installs complete copies for both providers and the runtime tests pass there", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-game-dev-"));
  try {
    run(["sync", "game-dev", "--provider", "claude,codex", "--dest", dir]);
    for (const base of [".claude/skills", ".agents/skills"]) {
      for (const skill of SKILLS) assert.ok(existsSync(join(dir, base, skill, "SKILL.md")), `${base}/${skill}`);
      const setup = join(dir, base, "game-dev-setup");
      for (const resource of SETUP_RESOURCES) {
        assert.equal(readFileSync(join(setup, resource), "utf8"),
          readFileSync(join(ROOT, SETUP, resource), "utf8"), resource);
      }
      py(["-m", "unittest", "discover", "-s", join(setup, "scripts")]);
    }
    for (const agent of AGENTS) {
      assert.ok(existsSync(join(dir, ".claude/agents", `${agent}.md`)), agent);
      assert.ok(existsSync(join(dir, ".codex/agents", `${agent}.toml`)), agent);
    }
    // Reviewer agents run another CLI and write their packet to the temp folder.
    assert.match(readFileSync(join(dir, ".codex/agents/game-code-reviewer.toml"), "utf8"),
      /sandbox_mode = "workspace-write"/);
    // The Codex copy points its documented script paths at its own skills directory.
    assert.match(readFileSync(join(dir, ".agents/skills/game-dev-setup/SKILL.md"), "utf8"),
      /\.agents\/skills\/game-dev-setup\/scripts\/audit\.py/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("game-dev setup installs a lean, idempotent configuration into a Godot project", () => {
  const project = mkdtempSync(join(tmpdir(), "akt-game-dev-project-"));
  const scripts = join(ROOT, SETUP, "scripts");
  try {
    writeFileSync(join(project, "project.godot"), "");
    writeFileSync(join(project, "AGENTS.md"), "# Game\n\nProject rule.\n");
    // The bundle's own installed skills must pass the instruction-size check it ships.
    run(["sync", "game-dev", "--provider", "claude,codex", "--dest", project]);
    const audit = JSON.parse(py([join(scripts, "audit.py"), "--project", project, "--json"]));
    assert.equal(audit.engine, "godot");
    const args = [join(scripts, "install.py"), "--project", project, "--engine", "godot", "--genre", "tactics"];
    py(args);
    const agents = readFileSync(join(project, "AGENTS.md"), "utf8");
    assert.match(agents, /Project rule\./);
    assert.ok(agents.split("\n").length <= 40, "AGENTS.md stays short");
    const config = JSON.parse(readFileSync(join(project, "game-dev.json"), "utf8"));
    assert.equal(config.models.code_review.tool, "codex");
    assert.equal(config.models.image.effort, "high");
    py(args);
    assert.equal(readFileSync(join(project, "AGENTS.md"), "utf8"), agents);
    const check = py([join(project, "tools/game-dev/check.py"), "--project", project]);
    assert.match(check, /\[pass\] test pyramid/);
    assert.match(check, /\[pass\] balance data/);
    assert.match(check, /\[pass\] instruction size/);
    assert.match(check, /\[pass\] code size/);
  } finally { rmSync(project, { recursive: true, force: true }); }
});

test("game-dev and its always-offered companions stay within the bundle's own instruction limits", () => {
  const skills = [...SKILLS.map((n) => join(ROOT, "collection/skills", n, "SKILL.md")),
    ...["roadmap", "astro-preview", "self-reflection"].map((n) => join(ROOT, "collection/skills", n, "SKILL.md"))];
  for (const file of skills) {
    const text = readFileSync(file, "utf8");
    assert.ok(text.length <= 10000, `${file}: ${text.length} chars`);
    const description = /^description: (.*)$/m.exec(text)[1];
    assert.ok(description.length <= 400, `${file}: description ${description.length} chars`);
  }
});

test("game-dev text carries no machine paths and the runtime hard-codes no model", () => {
  const files = [walk(join(ROOT, BUNDLE)), ...SKILLS.map((n) => walk(join(ROOT, "collection/skills", n))),
    AGENTS.map((n) => join(ROOT, "collection/agents", `${n}.md`))].flat();
  for (const file of files) {
    const text = readFileSync(file, "utf8");
    assert.ok(!/\/Users\/|~\/Documents/.test(text), `machine path in ${file}`);
    if (file.endsWith(".py") && !file.endsWith("gamedev_config.py") && !file.endsWith("test_game_dev.py")) {
      assert.ok(!/gpt-\d|claude-(opus|sonnet|haiku)/.test(text), `model name in ${file}`);
    }
  }
});

test("game-dev npm payload includes the runtime and prompts, not bytecode", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-game-dev-pack-"));
  try {
    const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
    delete manifest.scripts;
    writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
    mkdirSync(join(dir, "collection/skills"), { recursive: true });
    cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
    cpSync(join(ROOT, SETUP), join(dir, SETUP), { recursive: true });
    mkdirSync(join(dir, SETUP, "scripts/__pycache__"), { recursive: true });
    writeFileSync(join(dir, SETUP, "scripts/__pycache__/audit.pyc"), "fixture");
    const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"],
      { cwd: dir, encoding: "utf8" }));
    const paths = pack.files.map(({ path }) => path);
    for (const resource of SETUP_RESOURCES) {
      assert.ok(paths.includes(`${SETUP}/${resource}`), `missing ${resource}`);
    }
    assert.ok(!paths.some((p) => p.includes("__pycache__") || p.endsWith(".pyc")));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
