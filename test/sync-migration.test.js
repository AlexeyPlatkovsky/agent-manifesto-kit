import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const CLI = fileURLToPath(new URL("../dist/cli.js", import.meta.url));
const LOCK = ".agentkit-lock.json";
const sha = (text) => createHash("sha256").update(text).digest("hex");

/** A project as an older kit left it: `files` maps a path to [item, provider, text on disk?]. */
function project(t, { providers = ["claude", "codex"], items, files = {} }) {
  const dir = mkdtempSync(join(tmpdir(), "akt-migrate-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const entries = {};
  for (const [path, [item, provider, edited]] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, path)), { recursive: true });
    writeFileSync(join(dir, path), edited ?? "old text\n");
    entries[path] = { sha256: sha("old text\n"), item, provider };
  }
  writeFileSync(join(dir, LOCK), JSON.stringify({ version: 1, kitVersion: "1.8.8", providers, items, files: entries }));
  return dir;
}

function agentkit(...args) {
  const r = spawnSync(process.execPath, [CLI, ...args], { encoding: "utf8" });
  return { code: r.status, out: r.stdout + r.stderr };
}
const lockOf = (dir) => JSON.parse(readFileSync(join(dir, LOCK), "utf8"));

test("an old lock file moves to the current names, drops what is gone and says so", (t) => {
  const dir = project(t, {
    items: ["machine-builder", "session-retro", "self-reflection", "refactor-code", "taskpilot"],
    files: {
      ".claude/skills/machine-builder/SKILL.md": ["machine-builder", "claude"],
      ".agents/skills/machine-builder/scripts/validate.py": ["machine-builder", "codex"],
      ".claude/agents/retro-analyst.md": ["session-retro", "claude"],
      ".claude/skills/refactor-code/SKILL.md": ["refactor-code", "claude"],
      ".claude/skills/taskpilot/SKILL.md": ["taskpilot", "claude"],
    },
  });
  const dry = agentkit("sync", "--dry-run", "--dest", dir);
  assert.equal(dry.code, 0, dry.out);
  assert.ok(existsSync(join(dir, ".claude/skills/machine-builder/SKILL.md")), "a dry run changes nothing");
  assert.equal(lockOf(dir).kitVersion, "1.8.8");

  const { code, out } = agentkit("sync", "--dest", dir);
  assert.equal(code, 0, out);
  assert.match(out, /renamed: "machine-builder" is now "blender-machine"/);
  assert.match(out, /renamed: "session-retro" is now "self-reflection"/);
  assert.match(out, /removed: "refactor-code" is no longer in the kit/);
  assert.deepEqual(lockOf(dir).items, ["self-reflection", "blender-machine"]);
  for (const gone of [".claude/skills/machine-builder", ".agents/skills/machine-builder", ".claude/agents/retro-analyst.md", ".claude/skills/refactor-code"]) {
    assert.ok(!existsSync(join(dir, gone)), gone);
  }
  for (const root of [".claude", ".agents"]) assert.ok(existsSync(join(dir, root, "skills/blender-machine/SKILL.md")));
  assert.ok(existsSync(join(dir, ".claude/skills/taskpilot/SKILL.md")), "a skill the kit never shipped stays with the project");
  assert.ok(!Object.values(lockOf(dir).files).some((f) => f.item === "taskpilot"));
  assert.doesNotMatch(agentkit("sync", "--dest", dir).out, /renamed|removed:/, "the second run has nothing to migrate");
});

test("every former name in a lock file syncs without an error", (t) => {
  const names = Object.keys(JSON.parse(readFileSync(new URL("../collection/renames.json", import.meta.url), "utf8")));
  const { code, out } = agentkit("sync", "--dry-run", "--dest", project(t, { items: names }));
  assert.equal(code, 0, out);
  for (const name of names) assert.ok(out.includes(`"${name}" is `), name);
});

test("a locally edited skill keeps all its files when it is renamed", (t) => {
  const dir = project(t, {
    providers: ["claude"],
    items: ["machine-builder"],
    files: {
      ".claude/skills/machine-builder/SKILL.md": ["machine-builder", "claude", "my edit\n"],
      ".claude/skills/machine-builder/scripts/validate.py": ["machine-builder", "claude"],
    },
  });
  const { code, out } = agentkit("sync", "--dest", dir);
  assert.equal(code, 1, "kept edits are reported");
  assert.match(out, /kept .claude\/skills\/machine-builder\/SKILL\.md \(modified locally.*move your changes to blender-machine\)/);
  assert.equal(readFileSync(join(dir, ".claude/skills/machine-builder/SKILL.md"), "utf8"), "my edit\n");
  assert.ok(existsSync(join(dir, ".claude/skills/machine-builder/scripts/validate.py")), "the edited skill is not left without its script");
  assert.ok(existsSync(join(dir, ".claude/skills/blender-machine/SKILL.md")));
});

test("a run for one provider migrates only that provider", (t) => {
  const dir = project(t, {
    providers: ["codex"],
    items: ["machine-builder", "roadmap"],
    files: { ".agents/skills/machine-builder/SKILL.md": ["machine-builder", "codex"] },
  });
  const { code, out } = agentkit("sync", "handoff", "--provider", "claude", "--dest", dir);
  assert.equal(code, 0, out);
  assert.doesNotMatch(out, /\n- /);
  assert.ok(existsSync(join(dir, ".agents/skills/machine-builder/SKILL.md")));
  assert.deepEqual(lockOf(dir).itemProviders, { "machine-builder": ["codex"], roadmap: ["codex"], handoff: ["claude"] });
  assert.equal(agentkit("sync", "--dest", dir).code, 0);
  assert.deepEqual(lockOf(dir).itemProviders, { roadmap: ["codex"], handoff: ["claude"], "blender-machine": ["codex"] });
  assert.ok(!existsSync(join(dir, ".agents/skills/machine-builder")));
});

test("former names work on the command line of sync, adopt and list", (t) => {
  const dir = project(t, { providers: ["claude"], items: [] });
  assert.match(agentkit("sync", "realistic-reference-blender", "--dest", dir).out, /is now "blender-realistic-model"/);
  assert.deepEqual(lockOf(dir).items, ["blender-realistic-model"]);
  const warned = agentkit("sync", "--remove", "realistic-reference-blender", "--dest", dir);
  assert.match(warned.out, /not in the sync set: realistic-reference-blender \(now "blender-realistic-model"\)/);
  assert.deepEqual(lockOf(dir).items, ["blender-realistic-model"], "a removal never reaches a name that was not typed");
  assert.equal(agentkit("sync", "refactor-code", "--dest", dir).code, 1);

  assert.match(agentkit("adopt", "concept-asset-builder", "--dest", dir).out, /is now "blender-hero-prop"/);
  assert.ok(existsSync(join(dir, ".claude/skills/blender-hero-prop/SKILL.md")));
  const gone = agentkit("adopt", "refactor-code", "--dest", dir);
  assert.equal(gone.code, 1);
  assert.match(gone.out, /no longer in the kit/);

  assert.match(agentkit("list", "machine-builder").out, /is now "blender-machine"/);
  const skills = agentkit("list", "skills").out;
  assert.match(skills, /mixamo .*\n\s+in bundles: .*assets.*blender-3d/);
});

test("a settings file that calls a script of a removed skill is named", (t) => {
  const dir = project(t, {
    providers: ["claude"],
    items: ["session-retro"],
    files: { ".claude/skills/session-retro/scripts/retro_hook.py": ["session-retro", "claude"] },
  });
  writeFileSync(join(dir, ".claude/settings.json"), '{"hooks":{"Stop":[{"command":"python3 .claude/skills/session-retro/scripts/retro_hook.py"}]}}');
  assert.match(agentkit("sync", "--dry-run", "--dest", dir).out, /settings\.json still calls \.claude\/skills\/session-retro\/scripts\/retro_hook\.py/);
});

test("a skill installed alone says what only its bundle has, and only when the skill needs it", (t) => {
  const dir = project(t, { providers: ["claude"], items: [] });
  assert.match(agentkit("sync", "sdd-doc-author", "--dest", dir).out, /also needs convention sdd-doc-set.*agentkit adopt sdd/);
  assert.doesNotMatch(agentkit("sync", "test-writer", "--dest", dir).out, /"test-writer" is installed alone/);
});

test("a skill that a bundle brought under its former name is announced, and an edit gets its new place", (t) => {
  const dir = project(t, {
    providers: ["claude"],
    items: ["blender-3d"],
    files: {
      ".claude/skills/blender-reference-model/SKILL.md": ["blender-3d", "claude", "my edit\n"],
      ".claude/skills/blender-reference-model/scripts/zoom.py": ["blender-3d", "claude"],
    },
  });
  const { out } = agentkit("sync", "--dry-run", "--dest", dir);
  assert.match(out, /renamed: "blender-reference-model" is now "blender-model-from-sheet"/);
  assert.match(out, /blender-reference-model\/SKILL\.md \(modified locally.*move your changes to blender-model-from-sheet/);
});

test("providers can be switched and dropped without losing the sync set", (t) => {
  const dir = project(t, { providers: ["claude"], items: [] });
  agentkit("sync", "brainstorm", "handoff", "--provider", "claude", "--dest", dir);
  const moved = agentkit("sync", "--provider", "codex", "--drop-provider", "claude", "--dest", dir);
  assert.equal(moved.code, 0, moved.out);
  assert.deepEqual([lockOf(dir).items, lockOf(dir).providers], [["brainstorm", "handoff"], ["codex"]]);
  assert.ok(existsSync(join(dir, ".agents/skills/brainstorm/SKILL.md")) && !existsSync(join(dir, ".claude/skills")));

  agentkit("sync", "--drop-provider", "codex", "--dest", dir);
  assert.deepEqual(lockOf(dir).items, []);
  assert.equal(agentkit("sync", "brainstorm", "--drop-provider", "codex", "--provider", "codex", "--dest", dir).code, 1);
  assert.match(agentkit("sync", "brainstorm", "--dest", dir).out, /Synced 1 item\(s\) for claude, codex/, "an empty provider list means the default again");
});

test("files the kit cannot restore stay when their provider is dropped, unless they are removed by name", (t) => {
  const files = { ".agents/skills/taskpilot/SKILL.md": ["taskpilot", "codex"] };
  const dropped = project(t, { providers: ["claude", "codex"], items: ["taskpilot"], files });
  agentkit("sync", "--drop-provider", "codex", "--dest", dropped);
  assert.ok(existsSync(join(dropped, ".agents/skills/taskpilot/SKILL.md")));
  const removed = project(t, { providers: ["codex"], items: ["taskpilot"], files });
  agentkit("sync", "--remove", "taskpilot", "--dest", removed);
  assert.ok(!existsSync(join(removed, ".agents/skills/taskpilot")));
});

test("bytecode does not keep the folder of a removed skill alive", (t) => {
  const dir = project(t, { providers: ["claude"], items: ["machine-builder"], files: { ".claude/skills/machine-builder/scripts/validate.py": ["machine-builder", "claude"] } });
  mkdirSync(join(dir, ".claude/skills/machine-builder/scripts/__pycache__"));
  writeFileSync(join(dir, ".claude/skills/machine-builder/scripts/__pycache__/validate.pyc"), "x");
  agentkit("sync", "--dest", dir);
  assert.ok(!existsSync(join(dir, ".claude/skills/machine-builder")));
});

test("adopt deletes nothing before every question is answered, and leaves a current copy alone", (t) => {
  const dir = project(t, { items: [] });
  assert.equal(agentkit("adopt", "soft-dev", "--dest", dir).code, 0);
  const edited = [".claude/skills/test-writer/SKILL.md", ".claude/skills/test-review/SKILL.md"];
  for (const file of edited) writeFileSync(join(dir, file), "my edit\n");
  const r = spawnSync(process.execPath, [CLI, "adopt", "soft-dev", "--dest", dir], { encoding: "utf8", input: "r\n" });
  assert.equal(r.status, 1, "an unanswered question is an error");
  assert.match(r.stderr, /no answer was given; nothing was replaced/);
  for (const file of edited) assert.equal(readFileSync(join(dir, file), "utf8"), "my edit\n");
  const single = agentkit("adopt", "review-code", "--dest", dir);
  assert.equal(single.code, 0);
  assert.match(single.out, /already installed and current/);
});
