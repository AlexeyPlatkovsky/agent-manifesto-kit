import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const MAX_BYTES = 8192;
const MAX_DESCRIPTION = 500;

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)]);
}

const files = ["collection", ".claude/skills"].flatMap((d) => walk(join(ROOT, d)));
const skills = files.filter((f) => basename(f) === "SKILL.md");

/** Parse the flat frontmatter the kit uses; throws where a strict YAML parser would. */
function frontmatter(text) {
  const head = /^---\n([\s\S]*?)\n---\n/.exec(text);
  assert.ok(head, "frontmatter block is missing");
  const out = {};
  for (const line of head[1].split("\n")) {
    const match = /^([\w-]+):(?: (.*))?$/.exec(line);
    if (!match) continue; // nested or folded values are not used for name and description
    let value = (match[2] ?? "").trim();
    if (/^"/.test(value)) value = JSON.parse(value);
    else if (/^'/.test(value)) assert.match(value, /^'(?:[^']|'')*'$/, `${match[1]}: unbalanced quotes`);
    else {
      assert.ok(!/: | #|:$/.test(value), `${match[1]}: quote a value with ": " or " #"`);
      assert.ok(!/^[[\]{}>|*&!%@`,?-]/.test(value) || match[1] !== "description", `${match[1]}: quote a value that starts with a YAML indicator`);
    }
    out[match[1]] = value;
  }
  return out;
}

test("every skill fits the size limit and has valid frontmatter", () => {
  assert.ok(skills.length > 25);
  for (const file of skills) {
    const where = relative(ROOT, file);
    const size = statSync(file).size;
    assert.ok(size <= MAX_BYTES, `${where}: ${size} bytes, limit ${MAX_BYTES}; move detail to references/`);
    let meta;
    try { meta = frontmatter(readFileSync(file, "utf8")); } catch (error) { assert.fail(`${where}: ${error.message}`); }
    assert.equal(meta.name, basename(dirname(file)), where);
    assert.ok(meta.description, `${where}: description is missing`);
    assert.ok(meta.description.length <= MAX_DESCRIPTION, `${where}: description ${meta.description.length} characters`);
  }
});

test("frontmatter check rejects an unquoted colon", () => {
  assert.throws(() => frontmatter("---\nname: x\ndescription: from a concept: spec\n---\n"), /quote a value/);
});

test("links inside skill folders resolve, and SKILL.md names every reference", () => {
  for (const file of skills) {
    const dir = dirname(file);
    for (const md of walk(dir).filter((f) => f.endsWith(".md"))) {
      for (const [, target] of readFileSync(md, "utf8").matchAll(/\]\(<?([^)>#\s]+)[^)]*\)/g)) {
        if (/^[a-z]+:/.test(target) || /^(\.\.\/){2}/.test(target)) continue;
        assert.ok(existsSync(join(dirname(md), target)), `${relative(ROOT, md)} links to missing ${target}`);
      }
    }
    const text = readFileSync(file, "utf8");
    const refs = join(dir, "references");
    if (!existsSync(refs)) continue;
    for (const name of readdirSync(refs).filter((n) => n.endsWith(".md"))) {
      assert.ok(text.includes(`references/${name}`), `${relative(ROOT, file)} does not mention references/${name}`);
    }
  }
});

test("the copies of snapshot.sh are identical and restore a working tree", () => {
  const copies = files.filter((f) => basename(f) === "snapshot.sh");
  assert.equal(copies.length, 3);
  for (const copy of copies) assert.deepEqual(readFileSync(copy), readFileSync(copies[0]), relative(ROOT, copy));
  const dir = mkdtempSync(join(tmpdir(), "akt-snapshot-"));
  try {
    const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith("GIT_")));
    const git = (...args) => execFileSync("git", args, { cwd: dir, encoding: "utf8", env });
    const snap = (...args) => execFileSync("sh", [copies[0], ...args], { cwd: dir, encoding: "utf8", env, stdio: "pipe" }).trim();
    git("init", "-q");
    writeFileSync(join(dir, "tracked.txt"), "one\n");
    git("add", ".");
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "init", "--no-verify");
    writeFileSync(join(dir, "untracked.txt"), "user\n");
    const status = git("status", "--short");
    const id = snap("take");
    writeFileSync(join(dir, "tracked.txt"), "two\n");
    writeFileSync(join(dir, "added.txt"), "new\n");
    rmSync(join(dir, "untracked.txt"));
    assert.match(snap("diff", id, snap("take")), /added\.txt/);
    snap("restore", id);
    assert.equal(readFileSync(join(dir, "tracked.txt"), "utf8"), "one\n");
    assert.equal(readFileSync(join(dir, "untracked.txt"), "utf8"), "user\n");
    assert.ok(!existsSync(join(dir, "added.txt")));
    assert.equal(git("status", "--short"), status, "the project's index is untouched");

    // docs/art/ holds the records: neither a commit in between nor edits there may be touched by a restore.
    mkdirSync(join(dir, "docs/art"), { recursive: true });
    writeFileSync(join(dir, "docs/art/units.md"), "v1\n");
    const commit = () => { git("add", "docs", "tracked.txt"); git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "art", "--no-verify"); };
    commit();
    const before = snap("take");
    writeFileSync(join(dir, "docs/art/units.md"), "v2\n");
    writeFileSync(join(dir, "docs/art/new.md"), "new\n");
    writeFileSync(join(dir, "tracked.txt"), "three\n");
    commit();
    writeFileSync(join(dir, "docs/art/units.md"), "v3\n");
    for (const [key, value] of [["color.ui", "always"], ["diff.noprefix", "true"], ["diff.external", "false"]]) git("config", key, value);
    assert.match(snap("restore", before), /restored/);
    assert.equal(readFileSync(join(dir, "tracked.txt"), "utf8"), "one\n");
    assert.equal(readFileSync(join(dir, "docs/art/units.md"), "utf8"), "v3\n");
    assert.ok(existsSync(join(dir, "docs/art/new.md")));
    assert.match(snap("restore", before), /already at/);
    git("rm", "-rq", "--cached", "docs");
    writeFileSync(join(dir, ".gitignore"), "docs/\n");
    assert.match(snap("take"), /^[0-9a-f]{40,}$/, "an ignored docs/art/ does not break take");
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
