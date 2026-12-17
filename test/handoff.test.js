import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SKILL = "collection/skills/handoff";
const resources = ["scripts/handoff.py", "scripts/test_handoff.py", "assets/template.md", "agents/openai.yaml"];
const run = (args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });

test("Handoff installs complete runnable copies for both providers", () => {
  const dir = mkdtempSync(join(tmpdir(), "akt-handoff-"));
  try {
    assert.match(run(["list"]), /handoff/);
    run(["sync", "handoff", "--provider", "claude,codex", "--dest", dir]);
    for (const base of [".claude/skills", ".agents/skills"]) {
      const installed = join(dir, base, "handoff");
      for (const resource of resources) {
        assert.equal(readFileSync(join(installed, resource), "utf8"),
          readFileSync(join(ROOT, SKILL, resource), "utf8"), resource);
      }
      // the documented command must point at the copy it ships with
      const skill = readFileSync(join(installed, "SKILL.md"), "utf8");
      assert.ok(skill.includes(`python3 ${base}/handoff/scripts/handoff.py prune`));
      const path = execFileSync("python3", ["-B", `${base}/handoff/scripts/handoff.py`, "path", "--model", "Opus 5.5"],
        { cwd: dir, encoding: "utf8" }).trim();
      assert.match(path, /^docs\/handoffs\/opus-5\.5_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}\.md$/);
      execFileSync("python3", ["-B", "-m", "unittest", "discover", "-s", join(installed, "scripts")],
        { encoding: "utf8", stdio: "pipe" });
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
