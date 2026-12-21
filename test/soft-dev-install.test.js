import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { sync } from "../dist/commands/sync.js";

test("sync soft-dev, preview once, activate for both agents, and remove without text loss", (t) => {
  const dir = mkdtempSync(join(tmpdir(), "kit-dev-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const original = { "AGENTS.md": "# Team\r\nKeep our policy.", "CLAUDE.md": "# Claude\n" };
  for (const [file, body] of Object.entries(original)) writeFileSync(join(dir, file), body);
  assert.equal(sync({ projectRoot: dir, names: ["soft-dev"] }), 0);
  const setup = (...args) => execFileSync(process.execPath, [".agents/skills/soft-dev-setup/scripts/setup.mjs", ...args], { cwd: dir, encoding: "utf8" });
  const read = (file) => readFileSync(join(dir, file), "utf8");
  assert.match(setup(), /AGENTS\.md/);
  for (const [file, body] of Object.entries(original)) assert.equal(read(file), body);
  setup("--apply");
  for (const [file, body] of Object.entries(original)) {
    const saved = read(file);
    assert.ok(saved.startsWith(body));
    assert.match(saved, /soft-delegation/);
    setup("--apply");
    assert.equal(read(file), saved);
  }
  setup("--remove", "--apply");
  for (const [file, body] of Object.entries(original)) assert.equal(read(file), body);
});

test("soft-dev brings the test and review skills, also next to a project that synced them by name", (t) => {
  const dir = mkdtempSync(join(tmpdir(), "kit-dev-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const skills = ["test-writer", "test-review", "review-code"];
  const present = () => skills.every((name) => [".claude", ".agents"].every((root) => existsSync(join(dir, root, "skills", name, "SKILL.md"))));
  assert.equal(sync({ projectRoot: dir, names: ["soft-dev", ...skills] }), 0);
  assert.ok(present());
  assert.equal(sync({ projectRoot: dir, names: [], remove: skills }), 0);
  assert.ok(present(), "the bundle keeps the skills after their own names are removed");
  assert.equal(sync({ projectRoot: dir, names: ["review-code"], remove: ["soft-dev"] }), 0);
  assert.ok(existsSync(join(dir, ".claude/skills/review-code/SKILL.md")), "a skill synced by name survives removing the bundle");
  assert.ok(!existsSync(join(dir, ".claude/skills/test-writer")));
});
