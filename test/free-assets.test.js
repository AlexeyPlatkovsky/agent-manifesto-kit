import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from "node:fs";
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
      [SOUNDS, "get", "freesound", "../x", "--out", out],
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

test("no script searches Freesound or opens OpenGameArt, and requests carry a name of our own", () => {
  inFolder((dir) => {
    const out = join(dir, "out");
    for (const args of [["search", "freesound", "door"], ["get", "opengameart", "some-pack", "--out", out]]) {
      const refused = run(SOUNDS, ...args);
      assert.equal(refused.status, 2, args.join(" "));
      assert.match(refused.stderr, /invalid choice/);
    }
    // urlopen is replaced: an address that is let through is recorded, nothing leaves the computer.
    const code = `import json, sys; sys.path.insert(0, sys.argv[1]); import ledger
sent = []
class Reply:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n): return b"x"
ledger.urllib.request.urlopen = lambda request, timeout: sent.append(request.get_header("User-agent")) or Reply()
refused = []
for url in ("https://opengameart.org/a.zip", "https://www.OpenGameArt.org./a.zip", "https://notopengameart.org/a.wav", "https://freesound.org/s/1/"):
    try: ledger.fetch(url)
    except SystemExit as error: refused.append(str(error))
print(json.dumps([len(refused), "browser" in refused[0], sent]))`;
    const shown = run("-c", code, join(SKILLS, "free-sounds/scripts"));
    assert.equal(shown.status, 0, shown.stderr);
    const [refused, says, sent] = JSON.parse(shown.stdout);
    assert.equal(refused, 2);
    assert.ok(says);
    assert.equal(sent.length, 2);
    for (const name of sent) assert.match(name, /^agentkit-assets\/\d+\.\d+\.\d+$/);
  });
});

test("an empty author, page or archive writes nothing and gives a plain message", () => {
  inFolder((dir) => {
    const file = join(dir, "a.png");
    const out = join(dir, "out");
    writeFileSync(file, "x");
    const zips = {
      "page.zip": "open(p, 'w').write('<!DOCTYPE html><html>')",
      "text.zip": "z = zipfile.ZipFile(p, 'w'); z.writestr('LICENSE.txt', 'x'); z.close()",
      "damaged.zip": "z = zipfile.ZipFile(p, 'w'); z.writestr('a.png', 'abcdef'); z.close(); b = open(p, 'rb').read().replace(b'abcdef', b'abcdeX'); open(p, 'wb').write(b)",
      "locked.zip": "z = zipfile.ZipFile(p, 'w'); z.writestr('a.png', 'x'); z.close(); b = bytearray(open(p, 'rb').read()); b[6] |= 1; b[b.index(b'PK\\x01\\x02') + 8] |= 1; open(p, 'wb').write(b)",
    };
    const results = [
      run(ASSETS, "add", file, "--page", "https://e.org", "--author", " ", "--licence", "MIT", "--out", out),
      run(ASSETS, "add", file, "--page", "", "--author", "a", "--licence", "MIT", "--out", out),
    ];
    for (const [name, code] of Object.entries(zips)) {
      const made = run("-c", `import sys, zipfile; p = sys.argv[1]; ${code}`, join(dir, name));
      assert.equal(made.status, 0, made.stderr);
      results.push(add(out, join(dir, name)));
    }
    results.push(run("-c", "import sys; sys.path.insert(0, sys.argv[1]); import ledger; ledger.store(sys.argv[2], 'x', {}, title='t', author='a', page='p', licence='MIT')", join(SKILLS, "free-sounds/scripts"), out));
    for (const r of results) {
      assert.notEqual(r.status, 0);
      assert.doesNotMatch(r.stderr, /Traceback/);
    }
    assert.ok(!existsSync(out));
  });
});

test("only free-sounds accepts the Pixabay licence", () => {
  inFolder((dir) => {
    const file = join(dir, "a.png");
    writeFileSync(file, "x");
    const args = (out) => ["add", file, "--page", "https://e.org", "--author", "a", "--licence", "Pixabay", "--out", join(dir, out)];
    assert.equal(run(SOUNDS, ...args("s")).status, 0);
    for (const script of [ASSETS, ANIMS]) {
      assert.notEqual(run(script, ...args("o")).status, 0);
      assert.equal(run(script, "check", "--out", join(dir, "s")).status, 1);
    }
  });
});

test("check does not read listed paths outside the folder", () => {
  inFolder((dir) => {
    const file = join(dir, "a.png");
    const out = join(dir, "out");
    writeFileSync(file, "x");
    assert.equal(add(out, file).status, 0);
    const [row] = list(out);
    for (const outside of ["../a.png", file]) {
      writeFileSync(join(out, "credits.json"), JSON.stringify([row, { ...row, file: outside }]));
      const checked = run(ASSETS, "check", "--out", out);
      assert.equal(checked.status, 1);
      assert.match(checked.stdout, /outside the folder/);
    }
    writeFileSync(join(out, "credits.json"), JSON.stringify([{ ...row, author: undefined }]));
    const checked = run(ASSETS, "check", "--out", out);
    assert.match(checked.stdout, /no author or page/);
    assert.doesNotMatch(checked.stderr, /Traceback/);
  });
});

test("clips reads a binary GLB", () => {
  inFolder((dir) => {
    const file = join(dir, "hero.glb");
    let json = JSON.stringify({ nodes: [{ name: "hips" }], skins: [{ joints: [0] }], accessors: [{ max: [2] }],
      animations: [{ name: "Idle", samplers: [{ input: 0 }], channels: [{ target: { node: 0 } }] }] });
    json += " ".repeat((4 - (json.length % 4)) % 4);
    const head = Buffer.alloc(20);
    head.write("glTF", 0);
    head.writeUInt32LE(2, 4);
    head.writeUInt32LE(20 + json.length, 8);
    head.writeUInt32LE(json.length, 12);
    head.write("JSON", 16);
    writeFileSync(file, Buffer.concat([head, Buffer.from(json)]));
    const shown = run(ANIMS, "clips", file);
    assert.equal(shown.status, 0, shown.stderr);
    assert.match(shown.stdout, /Idle {2}2\.00 s/);
  });
});

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const RESOURCES = { "free-sounds": "sounds.py", "free-3d-assets": "assets.py", "free-animations": "anims.py" };
const files = (name) => ["SKILL.md", "agents/openai.yaml", "scripts/ledger.py", `scripts/${RESOURCES[name]}`];
const cli = (...args) => execFileSync(process.execPath, [join(ROOT, "dist/cli.js"), ...args], { encoding: "utf8" });

test("the skills are listed, pass lint and install complete, working copies for both providers", () => {
  inFolder((dir) => {
    const listing = cli("list");
    cli("sync", ...Object.keys(RESOURCES), "--provider", "claude,codex", "--dest", dir);
    for (const [name, script] of Object.entries(RESOURCES)) {
      assert.match(listing, new RegExp(`\\b${name}\\b`));
      assert.match(cli("lint", name), /No breaking provider-specific tokens found/);
      for (const base of [".claude/skills", ".agents/skills"]) {
        for (const file of files(name)) assert.ok(existsSync(join(dir, base, name, file)), `${base}/${name}/${file}`);
        assert.equal(run(join(dir, base, name, "scripts", script), "--help").status, 0);
      }
      for (const file of files(name)) assert.doesNotMatch(readFileSync(join(SKILLS, name, file), "utf8"), /\/Users\/|IdeaProjects/, `${name}/${file}`);
    }
  });
});

test("the npm payload includes the skills, not bytecode", () => {
  inFolder((dir) => {
    const manifest = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
    delete manifest.scripts;
    writeFileSync(join(dir, "package.json"), JSON.stringify(manifest));
    mkdirSync(join(dir, "collection"));
    cpSync(join(ROOT, "collection/.npmignore"), join(dir, "collection/.npmignore"));
    for (const name of Object.keys(RESOURCES)) cpSync(join(SKILLS, name), join(dir, "collection/skills", name), { recursive: true });
    const cache = join(dir, "collection/skills/free-sounds/scripts/__pycache__");
    mkdirSync(cache, { recursive: true });
    writeFileSync(join(cache, "ledger.cpython-312.pyc"), "fixture");
    const [pack] = JSON.parse(execFileSync("npm", ["pack", "--dry-run", "--ignore-scripts", "--json"], { cwd: dir, encoding: "utf8" }));
    const paths = pack.files.map(({ path }) => path);
    for (const name of Object.keys(RESOURCES)) for (const file of files(name)) assert.ok(paths.includes(`collection/skills/${name}/${file}`), `${name}/${file}`);
    assert.ok(!paths.some((path) => path.includes("__pycache__")));
  });
});
