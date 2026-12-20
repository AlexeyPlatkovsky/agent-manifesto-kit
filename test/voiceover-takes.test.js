import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const SKILL = fileURLToPath(new URL("../collection/bundles/elevenlabs-voiceover/skills/video-voiceover", import.meta.url));
const TAKES = join(SKILL, "scripts/takes.mjs");
const MP3 = Buffer.from("ID3 fake audio one");
const TEXT = "Hi you";
const KEY = "sk_" + "0123456789abcdef".repeat(2);

const alignment = (text = TEXT) => ({
  characters: [...text],
  character_start_times_seconds: [...text].map((_, i) => i / 10),
  character_end_times_seconds: [...text].map((_, i) => (i + 1) / 10),
});
const response = (extra = {}) => ({
  audio_base64: MP3.toString("base64"), alignment: alignment(), normalized_alignment: null, ...extra,
});
const script = (extra = {}) => ({
  approved: true, project: "Demo", episode: "ep-01", revision: "r1", voice_id: "voiceExample01", language: "en",
  model_id: "model_a", output_format: "mp3_44100_128",
  phrases: [{ id: "s01-p01", scene: "scene-01", text: TEXT }, { id: "s01-p02", scene: "scene-01", text: "Bye" }], ...extra,
});

function setup(t) {
  const dir = mkdtempSync(join(tmpdir(), "kit-takes-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const at = (name) => join(dir, name);
  const save = (name, value) => writeFileSync(at(name), typeof value === "string" ? value : JSON.stringify(value));
  const run = (...args) => spawnSync(process.execPath, [TAKES, ...args], { encoding: "utf8" });
  const ok = (result) => { assert.equal(result.status, 0, result.stderr); return JSON.parse(result.stdout); };
  const plan = () => run("plan", "--script", at("script.json"), "--takes", at("takes"));
  const unpack = (over = {}) => {
    const args = { script: at("script.json"), phrase: "s01-p01", "input-hash": hash, response: at("response.json"), out: at("takes"), ...over };
    return run("unpack", ...Object.entries(args).flatMap(([k, v]) => [`--${k}`, v]));
  };
  const rejected = (result, pattern) => {
    assert.equal(result.status, 1, result.stdout);
    assert.equal(result.stdout, "");
    assert.match(result.stderr, /^error: [^\n]*\n$/);
    assert.match(result.stderr, pattern);
  };
  mkdirSync(at("takes"));
  save("script.json", script());
  save("response.json", response());
  const hash = ok(plan()).phrases[0].input_hash;
  return { dir, at, save, run, ok, plan, unpack, rejected, hash };
}

test("plan counts characters and estimates only from a supplied rate", (t) => {
  const { at, save, ok, plan } = setup(t);
  const bare = plan();
  assert.doesNotMatch(bare.stdout, /estimated_|currency/);
  const first = ok(bare);
  assert.deepEqual(first.phrases.map((p) => [p.phrase_id, p.characters, p.status, p.stale]),
    [["s01-p01", 6, "new", false], ["s01-p02", 3, "new", false]]);
  assert.deepEqual(first.to_generate, { phrases: 2, characters: 9 });
  save("script.json", script({ rate: { cost_per_1000_characters: 100, currency: "USD" } }));
  assert.deepEqual(ok(plan()).to_generate, { phrases: 2, characters: 9, estimated_cost: 0.9, currency: "USD" });
  save("script.json", script({ rate: { characters_per_second: 3 } }));
  assert.deepEqual(ok(plan()).to_generate, { phrases: 2, characters: 9, estimated_seconds: 3 });
  assert.deepEqual(readdirSync(at("takes")), []);
});

test("a take budget counts repeats, including another pass on a current phrase", t => {
  const { at, run, save, unpack, ok, rejected } = setup(t);
  ok(unpack());
  save("script.json", script({ rate: { cost_per_1000_characters: 100, currency: "USD" } }));
  const count = map => run("plan", "--script", at("script.json"), "--takes", at("takes"), "--counts", JSON.stringify(map));
  const plan = ok(count({ "s01-p01": 2, "s01-p02": 3 }));
  assert.deepEqual(plan.to_generate, { phrases: 2, takes: 5, characters: 21, estimated_cost: 2.1, currency: "USD" });
  assert.deepEqual(plan.phrases.map(p => p.requested_takes), [2, 3]);
  assert.equal(ok(count({ "s01-p01": 1 })).to_generate.characters, 6);
  for (const map of [[], { ghost: 1 }, { "s01-p01": -1 }, { "s01-p02": 0.25 }]) rejected(count(map), /counts/);
});

test("input hash covers everything that changes the audio and nothing else", (t) => {
  const { save, ok, plan, hash } = setup(t);
  const hashOf = (extra) => { save("script.json", script(extra)); return ok(plan()).phrases[0].input_hash; };
  const phrase = (extra) => [{ id: "s01-p01", scene: "scene-01", text: TEXT, ...extra }];
  for (const same of [{ revision: "r2" }, { project: "Other" }, { phrases: phrase({ scene: "scene-09" }) }, { rate: { characters_per_second: 9 } }]) {
    assert.equal(hashOf(same), hash);
  }
  const changed = [{ voice_id: "otherVoice" }, { language: "de" }, { model_id: "model_b" }, { output_format: "wav_44100" },
    { settings: { speed: 1.1 } }, { dictionaries: [{ id: "dict", version_id: "v1" }] }, { dictionaries: [{ id: "dict", version_id: "v2" }] },
    { phrases: phrase({ text: "Hi all" }) }, { phrases: phrase({ voice_id: "guestVoice" }) }].map(hashOf);
  assert.equal(new Set([hash, ...changed]).size, changed.length + 1);
  assert.equal(hashOf({ settings: { speed: 1, style: 0 } }), hashOf({ settings: { style: 0, speed: 1 } }));
});

test("unpack stores audio, timing and linked metadata, and drops other response fields", (t) => {
  const { at, save, ok, unpack, hash } = setup(t);
  save("response.json", response({ request_id: "LEAK", alignment: { ...alignment(), note: "LEAK" } }));
  const result = unpack();
  const out = ok(result);
  const dir = at("takes/s01-p01--take-001");
  assert.deepEqual(readdirSync(dir).sort(), ["alignment.json", "audio.mp3", "take.json"]);
  assert.deepEqual(readFileSync(join(dir, "audio.mp3")), MP3);
  assert.deepEqual(JSON.parse(readFileSync(join(dir, "alignment.json"))), { alignment: alignment(), normalized_alignment: null });
  const meta = JSON.parse(readFileSync(join(dir, "take.json")));
  const { folder, ...printed } = out;
  assert.deepEqual(printed, meta);
  assert.match(folder, /s01-p01--take-001$/);
  const expected = { project: "Demo", episode: "ep-01", scene: "scene-01", phrase_id: "s01-p01", script_revision: "r1",
    input_hash: hash, voice_id: "voiceExample01", model_id: "model_a", language: "en", take: 1, speech_end_seconds: 0.6 };
  for (const [key, value] of Object.entries(expected)) assert.equal(meta[key], value, key);
  assert.equal(meta.alignment.text_matches_script, true);
  for (const file of readdirSync(dir)) assert.doesNotMatch(readFileSync(join(dir, file), "utf8"), /LEAK/);
  assert.doesNotMatch(result.stdout, /LEAK/);
});

test("takes are numbered, never overwritten, and become stale when the text changes", (t) => {
  const { at, save, ok, plan, unpack, rejected } = setup(t);
  ok(unpack());
  const firstTake = readFileSync(at("takes/s01-p01--take-001/take.json"), "utf8");
  rejected(unpack(), /already unpacked as s01-p01--take-001/);
  save("response.json", response({ audio_base64: Buffer.from("ID3 second").toString("base64") }));
  assert.equal(ok(unpack()).take, 2);
  assert.equal(readFileSync(at("takes/s01-p01--take-001/take.json"), "utf8"), firstTake);
  const current = ok(plan());
  assert.equal(current.phrases[0].status, "current");
  assert.deepEqual(current.phrases[0].matching_takes, ["s01-p01--take-001", "s01-p01--take-002"]);
  assert.deepEqual(current.to_generate, { phrases: 1, characters: 3 });

  save("script.json", script({ revision: "r2", phrases: [{ id: "s01-p01", scene: "scene-01", text: "Hi all" }] }));
  const stale = ok(plan()).phrases[0];
  assert.deepEqual([stale.status, stale.stale, stale.matching_takes, stale.outdated_takes.length], ["stale", true, [], 2]);
  rejected(unpack(), /--input-hash differs/);

  save("script.json", script({ phrases: [{ id: "other", scene: "scene-01", text: "Hi" }] }));
  assert.equal(ok(plan()).takes_not_in_script.length, 2);
});

test("changed, incomplete and symlinked takes are reported, not trusted, and their numbers are not reused", (t) => {
  const { at, ok, plan, unpack } = setup(t);
  ok(unpack());
  rmSync(at("takes/s01-p01--take-001/audio.mp3"));
  writeFileSync(at("takes/s01-p01--take-001/audio.mp3"), "ID3 edited");
  mkdirSync(at("takes/s01-p01--take-002"));
  mkdirSync(at("elsewhere"));
  symlinkSync(at("elsewhere"), at("takes/s01-p01--take-003"));
  const result = ok(plan());
  assert.equal(result.phrases[0].status, "new");
  assert.deepEqual(result.unreadable_takes, ["s01-p01--take-001", "s01-p01--take-002", "s01-p01--take-003"]);
  assert.equal(ok(unpack()).take, 4);
  assert.deepEqual(readdirSync(at("elsewhere")), []);
});

test("null timing is kept as null and a text mismatch is flagged", (t) => {
  const { save, ok, unpack } = setup(t);
  save("response.json", response({ alignment: null }));
  const none = ok(unpack());
  assert.deepEqual([none.speech_end_seconds, none.alignment.has_alignment, none.alignment.text_matches_script], [null, false, null]);
  save("response.json", response({ audio_base64: Buffer.from("ID3 b").toString("base64"), alignment: alignment("Wrong") }));
  assert.equal(ok(unpack()).alignment.text_matches_script, false);
});

test("a mismatched transcript stays available for review and cannot satisfy a phrase", t => {
  const { save, ok, plan, unpack } = setup(t);
  save("response.json", response({ alignment: alignment("Wrong text") }));
  ok(unpack());
  const bad = ok(plan());
  assert.deepEqual(bad.phrases[0].matching_takes, []);
  assert.equal(bad.phrases[0].status, "stale");
  assert.deepEqual(bad.phrases[0].mismatched_takes, ["s01-p01--take-001"]);
  assert.equal(bad.to_generate.phrases, 2);
  save("response.json", response({ audio_base64: Buffer.from("ID3 correct").toString("base64") }));
  ok(unpack());
  assert.deepEqual(ok(plan()).phrases[0].matching_takes, ["s01-p01--take-002"]);
});

test("invalid responses fail with one line, without quoting the response or leaving files", (t) => {
  const { at, save, unpack, rejected } = setup(t);
  const timing = (extra) => response({ alignment: { ...alignment(), ...extra } });
  const cases = [
    [`{"audio_base64": ${KEY}`, /not a JSON object/],
    ["[]", /not a JSON object/],
    [{ detail: KEY }, /audio_base64 is missing/],
    [response({ audio_base64: "" }), /audio_base64 is missing/],
    [response({ audio_base64: 5 }), /audio_base64 is missing/],
    [response({ audio_base64: "SUQz*" + KEY }), /not valid base64/],
    [response({ audio_base64: MP3.toString("base64") + "\n" }), /not valid base64/],
    [response({ audio_base64: Buffer.from("<html>").toString("base64") }), /not mp3/],
    [response({ alignment: [] }), /alignment must be an object/],
    [timing({ characters: undefined }), /equal length/],
    [timing({ characters: ["H"] }), /equal length/],
    [timing({ characters: [1, 2, 3, 4, 5, 6] }), /invalid character/],
    [timing({ character_start_times_seconds: [0, 0.1, "0.2", 0.3, 0.4, 0.5] }), /invalid times/],
    [timing({ character_start_times_seconds: [0, 0.1, 0.05, 0.3, 0.4, 0.5] }), /invalid times/],
    [timing({ character_start_times_seconds: [-1, 0.1, 0.2, 0.3, 0.4, 0.5] }), /invalid times/],
    [timing({ character_end_times_seconds: [0.1, 0.2, 0.1, 0.4, 0.5, 0.6] }), /invalid times/],
    [response({ normalized_alignment: { characters: [] } }), /normalized_alignment needs/],
  ];
  for (const [value, pattern] of cases) {
    save("response.json", value);
    const result = unpack();
    rejected(result, pattern);
    assert.ok(!result.stderr.includes(KEY));
  }
  assert.deepEqual(readdirSync(at("takes")), []);
});

test("invalid scripts are rejected", (t) => {
  const { save, plan, rejected } = setup(t);
  const phrase = (extra) => ({ phrases: [{ id: "a", scene: "s", text: "Hi", ...extra }] });
  const cases = [
    [{ approved: false }, /approved must be true/],
    [{ project: "../x" }, /project is invalid/],
    [{ project: KEY }, /API key/],
    [{ seed: 1 }, /unknown field/],
    [{ settings: { pitch: 1 } }, /unknown field/],
    [{ settings: { speed: "1" } }, /speed is invalid/],
    [{ dictionaries: [{ id: "d" }] }, /version_id is missing/],
    [{ output_format: "flac_44100" }, /output_format/],
    [{ rate: { cost_per_1000_characters: 1 } }, /go together/],
    [{ rate: { characters_per_second: 0 } }, /positive/],
    [{ phrases: [] }, /non-empty/],
    [{ phrases: [...phrase().phrases, ...phrase().phrases] }, /used twice/],
    [phrase({ text: " Hi" }), /outer whitespace/],
    [phrase({ text: "Hi\u001b[0m" }), /control characters/],
    ...["../a", "a/b", "A", "a--take-001", ".", ""].map((id) => [phrase({ id }), /id must be/]),
  ];
  for (const [extra, pattern] of cases) {
    save("script.json", script(extra));
    const result = plan();
    rejected(result, pattern);
    assert.ok(!result.stderr.includes(KEY));
  }
});

test("paths outside the contract are refused", (t) => {
  const { dir, at, run, unpack, rejected } = setup(t);
  symlinkSync(at("takes"), at("takes-link"));
  symlinkSync(at("response.json"), at("response-link.json"));
  const before = readdirSync(dir).sort();
  rejected(unpack({ out: at("takes-link") }), /out is not an existing directory/);
  rejected(unpack({ out: at("takes-link") + "/" }), /out is not an existing directory/);
  rejected(unpack({ out: at("missing") }), /out is not an existing directory/);
  rejected(unpack({ response: at("response-link.json") }), /response is not a regular file/);
  rejected(unpack({ phrase: "../escape" }), /--phrase is not in the script/);
  rejected(unpack({ "input-hash": "0".repeat(64) }), /--input-hash differs/);
  for (const args of [[], ["generate"], ["plan"], ["plan", "--script", "x", "--takes", "y", "--extra", KEY]]) {
    const result = run(...args);
    assert.equal(result.status, 2);
    assert.match(result.stderr, /^usage:/);
    assert.ok(!result.stderr.includes(KEY));
  }
  assert.deepEqual(readdirSync(dir).sort(), before);
  assert.deepEqual(readdirSync(at("takes")), []);
});

test("the example and the script commands in SKILL.md work as written", (t) => {
  const { dir, at, save } = setup(t);
  const doc = readFileSync(join(SKILL, "SKILL.md"), "utf8");
  const example = JSON.parse(/```json\n([\s\S]*?)```/.exec(doc)[1]);
  const commands = doc.match(/^ *node "\$SKILL_DIR(?:.*\\\n)*.*$/gm);
  assert.equal(commands.length, 2);
  for (const folder of ["voiceover", "voiceover/takes", "voiceover/responses"]) mkdirSync(at(folder));
  save("voiceover/script.json", example);
  save("voiceover/responses/s01-p01.r1.json", response({ alignment: alignment(example.phrases[0].text) }));
  const sh = (command, env) => {
    const result = spawnSync("sh", ["-c", command], { cwd: dir, encoding: "utf8", env: { ...process.env, SKILL_DIR: SKILL, ...env } });
    assert.equal(result.status, 0, result.stderr);
    return JSON.parse(result.stdout);
  };
  const planned = sh(commands[0]);
  assert.equal(planned.phrases[0].status, "new");
  assert.equal(sh(commands[1], { INPUT_HASH: planned.phrases[0].input_hash }).alignment.text_matches_script, true);
  assert.ok(existsSync(at("voiceover/takes/s01-p01--take-001/audio.mp3")));
});

test("the script has no way to reach the network, other programs or credentials", () => {
  const source = readFileSync(TAKES, "utf8");
  const imports = [...source.matchAll(/from "([^"]+)"/g)].map((m) => m[1]).sort();
  assert.deepEqual(imports, ["node:crypto", "node:fs", "node:path", "node:util"]);
  assert.doesNotMatch(source, /\bfetch\(|\bimport\(|\brequire\(|process\.env|WebSocket/);
});
