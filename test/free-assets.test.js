import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const SKILLS = fileURLToPath(new URL("../collection/skills/", import.meta.url));
const SOUNDS = join(SKILLS, "free-sounds/scripts/sounds.py");
const ASSETS = join(SKILLS, "free-3d-assets/scripts/assets.py");
const ANIMS = join(SKILLS, "free-animations/scripts/anims.py");
const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1" };
const run = (...args) => spawnSync("python3", args, { encoding: "utf8", env });

function inFolder(body) {
  const dir = mkdtempSync(join(tmpdir(), "akt-free-"));
  try { body(dir); } finally { rmSync(dir, { recursive: true, force: true }); }
}

test("all three skills ship the same ledger.py", () => {
  const copy = (name) => readFileSync(join(SKILLS, name, "scripts/ledger.py"));
  for (const name of ["free-3d-assets", "free-animations"]) assert.deepEqual(copy(name), copy("free-sounds"), name);
});

test("a Pixabay file is registered from its name and check notices changes", () => {
  inFolder((dir) => {
    const file = join(dir, "some_author-loud-shot-102801.mp3");
    const out = join(dir, "out");
    writeFileSync(file, "sound");
    assert.equal(run(SOUNDS, "pixabay", file, "--out", out).status, 0);
    const [row] = JSON.parse(readFileSync(join(out, "credits.json"), "utf8"));
    assert.equal(row.author, "some_author");
    assert.equal(row.page, "https://pixabay.com/sound-effects/loud-shot-102801/");
    assert.equal(row.licence, "Pixabay");
    assert.equal(run(SOUNDS, "check", "--out", out).status, 0);
    assert.match(readFileSync(join(out, "CREDITS.md"), "utf8"), /some_author.*Pixabay/);

    writeFileSync(join(out, "stray.wav"), "x");
    writeFileSync(join(out, row.file), "other");
    const bad = run(SOUNDS, "check", "--out", out);
    assert.equal(bad.status, 1);
    assert.match(bad.stdout, /stray\.wav: not on the list/);
    assert.match(bad.stdout, /changed after the download/);

    const again = run(SOUNDS, "pixabay", file, "--out", out);
    assert.notEqual(again.status, 0);
    assert.equal(readFileSync(join(out, row.file), "utf8"), "other", "nothing is overwritten");
  });
});

test("unknown licences, plain http and odd names are refused", () => {
  inFolder((dir) => {
    const file = join(dir, "a.mp3");
    const out = join(dir, "out");
    writeFileSync(file, "x");
    for (const args of [
      [ASSETS, "add", file, "--page", "https://e.org", "--author", "a", "--licence", "CC-BY-NC-4.0", "--out", out],
      [ASSETS, "add", "http://e.org/a.png", "--page", "https://e.org", "--author", "a", "--licence", "MIT", "--out", out],
      [SOUNDS, "pixabay", file, "--out", out],
      [SOUNDS, "get", "opengameart", "../x", "--out", out],
      [ASSETS, "get", "polyhaven", "../x", "--out", out],
    ]) assert.notEqual(run(...args).status, 0, args.join(" "));
    assert.ok(!existsSync(out));
  });
});

test("an archive cannot write outside its folder and keeps only media", () => {
  inFolder((dir) => {
    const zip = join(dir, "pack.zip");
    const out = join(dir, "deep/out");
    mkdirSync(join(dir, "deep"));
    const made = run("-c", "import sys, zipfile\nz = zipfile.ZipFile(sys.argv[1], 'w')\nz.writestr('../../evil.wav', 'x')\nz.writestr('a/hit.wav', '1')\nz.writestr('b/hit.wav', '2')\nz.writestr('run.sh', 'x')\nz.close()", zip);
    assert.equal(made.status, 0, made.stderr);
    const added = run(ASSETS, "add", zip, "--page", "https://e.org", "--author", "a", "--licence", "CC0-1.0", "--out", out);
    assert.equal(added.status, 0, added.stderr);
    const files = JSON.parse(readFileSync(join(out, "credits.json"), "utf8")).map((r) => r.file).sort();
    assert.equal(files.length, 3);
    assert.ok(files.every((f) => f.startsWith("pack/") && f.endsWith(".wav") && !f.includes("..")), files.join());
    assert.ok(!existsSync(join(dir, "evil.wav")) && !existsSync(join(dir, "deep/evil.wav")));
  });
});

const add = (out, file, ...more) => run(ASSETS, "add", file, "--page", "https://e.org", "--author", "a", "--licence", "MIT", "--out", out, ...more);
const list = (out) => JSON.parse(readFileSync(join(out, "credits.json"), "utf8"));

test("a zipped model keeps its folders and the licence text", () => {
  inFolder((dir) => {
    const zip = join(dir, "chair.zip");
    run("-c", "import sys, zipfile\nz = zipfile.ZipFile(sys.argv[1], 'w')\nfor n in ('chair.gltf', 'textures/a.png', 'LICENSE.txt', 'run.sh'): z.writestr(n, n)\nz.close()", zip);
    const out = join(dir, "out");
    assert.equal(add(out, zip).status, 0);
    assert.deepEqual(list(out).map((r) => r.file).sort(), ["chair/LICENSE.txt", "chair/chair.gltf", "chair/textures/a.png"]);
  });
});

test("a credit line is printed, and a listed file keeps its author and licence", () => {
  inFolder((dir) => {
    const file = join(dir, "a.png");
    const out = join(dir, "out");
    writeFileSync(file, "x");
    assert.equal(add(out, file, "--notice", "Credit Jane Roe").status, 0);
    assert.equal(run(ASSETS, "check", "--out", out).status, 0);
    assert.match(readFileSync(join(out, "CREDITS.md"), "utf8"), /Credit Jane Roe/);
    assert.notEqual(run(ASSETS, "add", file, "--page", "https://e.org", "--author", "other", "--licence", "CC0-1.0", "--out", out).status, 0);
    assert.equal(list(out)[0].author, "a");
  });
});

test("a web page or two names that differ only in case write nothing", () => {
  inFolder((dir) => {
    const page = join(dir, "page.mp3");
    const zip = join(dir, "case.zip");
    const out = join(dir, "out");
    writeFileSync(page, "<!DOCTYPE html><html>");
    run("-c", "import sys, zipfile\nz = zipfile.ZipFile(sys.argv[1], 'w')\nz.writestr('Hit.wav', '1')\nz.writestr('hit.wav', '2')\nz.close()", zip);
    assert.notEqual(add(out, page).status, 0);
    assert.notEqual(add(out, zip).status, 0);
    assert.ok(!existsSync(out));
  });
});

test("a Pixabay author with a hyphen is given by hand", () => {
  inFolder((dir) => {
    const file = join(dir, "dragon-studio-gun-shot-359196.mp3");
    const out = join(dir, "out");
    writeFileSync(file, "x");
    assert.equal(run(SOUNDS, "pixabay", file, "--author", "dragon-studio", "--out", out).status, 0);
    assert.equal(list(out)[0].author, "dragon-studio");
    assert.equal(list(out)[0].page, "https://pixabay.com/sound-effects/gun-shot-359196/");
  });
});

test("clips lists animations and bones of a glTF file", () => {
  inFolder((dir) => {
    const file = join(dir, "hero.gltf");
    writeFileSync(file, JSON.stringify({
      nodes: [{ name: "hips" }, { name: "spine" }], skins: [{ name: "Rig", joints: [0, 1] }], accessors: [{ max: [1.5] }],
      animations: [{ name: "Walk", samplers: [{ input: 0 }], channels: [{ target: { node: 0 } }] }],
    }));
    const shown = run(ANIMS, "clips", file);
    assert.equal(shown.status, 0, shown.stderr);
    assert.match(shown.stdout, /2 bones: hips, spine/);
    assert.match(shown.stdout, /Walk {2}1\.50 s {2}1 bones/);
  });
});

test("clips refuses FBX with a plain message", () => {
  inFolder((dir) => {
    const file = join(dir, "walk.fbx");
    writeFileSync(file, Buffer.from([0x4b, 0xff, 0xfe]));
    const shown = run(ANIMS, "clips", file);
    assert.notEqual(shown.status, 0);
    assert.match(shown.stderr, /only \.glb and \.gltf/);
    assert.doesNotMatch(shown.stderr, /Traceback/);
  });
});

test("both OpenGameArt labels for a credit line are read", () => {
  const code = `import sys; sys.path.insert(0, sys.argv[1]); import sounds
box = lambda label, text: f'<div class="field-label">{label}:</div><div class="field-items"><div class="field-item even"><p>{text}</p></div></div></div>'
print(sounds.credit_line(box("Copyright/Attribution Notice", "Credit Ann") + box("Attribution Instructions", "Link Bob &amp; Co")))`;
  const shown = run("-c", code, join(SKILLS, "free-sounds/scripts"));
  assert.equal(shown.stdout.trim(), "Credit Ann Link Bob & Co", shown.stderr);
});
