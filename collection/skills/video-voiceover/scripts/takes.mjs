#!/usr/bin/env node
// Offline bookkeeping for voiceover takes. Reads local files only: no network, no child processes, no environment.
// plan   prints JSON and writes nothing.
// unpack writes one new folder, <out>/<phrase-id>--take-NNN, and never changes an existing one.
import { createHash } from "node:crypto";
import { lstatSync, mkdirSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";

const USAGE = `usage:
  takes.mjs plan --script FILE --takes DIR [--counts JSON]
  takes.mjs unpack --script FILE --phrase ID --input-hash HASH --response FILE --out DIR`;
const COMMANDS = { plan: ["script", "takes"], unpack: ["script", "phrase", "input-hash", "response", "out"] };
const MAX_FILE_BYTES = 200 * 1024 * 1024;
const PHRASE_ID = /^(?=.{1,64}$)[a-z0-9]+(?:[-_][a-z0-9]+)*$/; // no "--", so take folder names are unambiguous
const TAKE_DIR = /^([a-z0-9]+(?:[-_][a-z0-9]+)*)--take-(\d{3,9})$/;
const LABEL = /^[\p{L}\p{N}][\p{L}\p{N} ._-]{0,99}$/u;
const TOKEN = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const VOICE = /^[A-Za-z0-9]{1,64}$/;
const HASH = /^[0-9a-f]{64}$/;
const EXTENSIONS = { mp3: "mp3", wav: "wav", opus: "opus", pcm: "pcm", ulaw: "ulaw", alaw: "alaw" };
const NUMBER_SETTINGS = ["stability", "similarity_boost", "style", "speed"];

class Fail extends Error {}
// Messages name fields, never values: a response or a mistyped script may hold something private.
const need = (ok, message) => { if (!ok) throw new Fail(message); };
const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const matches = (re, v) => typeof v === "string" && re.test(v);
const sha256 = (data) => createHash("sha256").update(data).digest("hex");
const round = (n) => Math.round(n * 1e4) / 1e4;

function readRegular(path, what) {
  const stat = lstatSync(path, { throwIfNoEntry: false });
  need(stat?.isFile(), `${what} is not a regular file (symlinks are refused)`);
  need(stat.size <= MAX_FILE_BYTES, `${what} is larger than ${MAX_FILE_BYTES} bytes`);
  return readFileSync(path);
}

function parseJson(data, what) {
  let value;
  try { value = JSON.parse(data.toString("utf8")); } catch { /* the native message quotes the input */ }
  need(isObject(value), `${what} is not a JSON object`);
  return value;
}

function realDirectory(given, what) {
  const path = resolve(given); // drops a trailing slash, which would make lstat follow a symlink
  need(lstatSync(path, { throwIfNoEntry: false })?.isDirectory(), `${what} is not an existing directory (symlinks are refused)`);
  return realpathSync(path);
}

function checkKeys(value, what, required, optional = []) {
  need(isObject(value), `${what} must be an object`);
  for (const key of required) need(Object.hasOwn(value, key), `${what}: ${key} is missing`);
  const known = [...required, ...optional];
  // An ignored field could change the audio without changing the input hash.
  need(Object.keys(value).every((k) => known.includes(k)), `${what}: unknown field; allowed: ${known.join(", ")}`);
}

function loadScript(path) {
  const raw = readRegular(path, "script").toString("utf8");
  need(!/\bsk_[A-Za-z0-9]{16,}/.test(raw), "script seems to contain an API key; remove it");
  const s = parseJson(raw, "script");
  checkKeys(s, "script",
    ["approved", "project", "episode", "revision", "voice_id", "language", "model_id", "output_format", "phrases"],
    ["settings", "dictionaries", "rate"]);
  need(s.approved === true, "script: approved must be true; the user approves the text first");
  for (const key of ["project", "episode", "revision"]) need(matches(LABEL, s[key]), `script: ${key} is invalid`);
  need(matches(VOICE, s.voice_id), "script: voice_id is invalid");
  need(matches(/^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$/, s.language), "script: language is invalid");
  need(matches(TOKEN, s.model_id), "script: model_id is invalid");
  need(matches(/^[a-z0-9]+(_[0-9]+)+$/, s.output_format) && Object.hasOwn(EXTENSIONS, s.output_format.split("_")[0]),
    "script: output_format is invalid or unsupported");

  const settings = s.settings ?? {};
  checkKeys(settings, "settings", [], [...NUMBER_SETTINGS, "use_speaker_boost"]);
  for (const [key, v] of Object.entries(settings)) {
    need(NUMBER_SETTINGS.includes(key) ? Number.isFinite(v) && v >= 0 : typeof v === "boolean", `settings: ${key} is invalid`);
  }
  const dictionaries = s.dictionaries ?? [];
  need(Array.isArray(dictionaries), "script: dictionaries must be an array");
  for (const d of dictionaries) {
    checkKeys(d, "dictionary", ["id", "version_id"]);
    need(matches(TOKEN, d.id) && matches(TOKEN, d.version_id), "dictionary: id or version_id is invalid");
  }
  const rate = s.rate ?? {};
  checkKeys(rate, "rate", [], ["cost_per_1000_characters", "currency", "characters_per_second"]);
  for (const key of ["cost_per_1000_characters", "characters_per_second"]) {
    need(rate[key] === undefined || (Number.isFinite(rate[key]) && rate[key] > 0), `rate: ${key} must be a positive number`);
  }
  need(rate.cost_per_1000_characters === undefined ? rate.currency === undefined : matches(/^[A-Za-z]{3,10}$/, rate.currency),
    "rate: cost_per_1000_characters and currency go together");

  need(Array.isArray(s.phrases) && s.phrases.length > 0, "script: phrases must be a non-empty array");
  const seen = new Set();
  const sortedSettings = Object.entries(settings).sort(([a], [b]) => (a < b ? -1 : 1));
  const phrases = s.phrases.map((p, i) => {
    const where = `phrase ${i + 1}`;
    checkKeys(p, where, ["id", "scene", "text"], ["voice_id"]);
    need(matches(PHRASE_ID, p.id), `${where}: id must be lowercase letters and digits joined by single - or _`);
    need(!seen.has(p.id), `${where}: id is used twice`);
    seen.add(p.id);
    need(matches(LABEL, p.scene), `${where}: scene is invalid`);
    need(typeof p.text === "string" && p.text !== "" && p.text === p.text.trim() && !/[^\P{Cc}\n]/u.test(p.text),
      `${where}: text is empty, has outer whitespace or control characters`);
    const voice_id = p.voice_id ?? s.voice_id;
    need(matches(VOICE, voice_id), `${where}: voice_id is invalid`);
    const input_hash = sha256(JSON.stringify([1, p.text, voice_id, s.language, s.model_id, s.output_format,
      sortedSettings, dictionaries.map((d) => [d.id, d.version_id])]));
    return { phrase_id: p.id, scene: p.scene, text: p.text, voice_id, input_hash, characters: [...p.text].length };
  });
  const common = { project: s.project, episode: s.episode, script_revision: s.revision, language: s.language,
    model_id: s.model_id, output_format: s.output_format, settings, dictionaries };
  return { common, phrases, rate };
}

/** Takes whose files still match their recorded checksums, plus the names of those that do not. */
function readTakes(root) {
  const takes = [], unreadable = [];
  for (const entry of readdirSync(root, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
    const name = TAKE_DIR.exec(entry.name);
    if (!name) continue;
    try {
      need(entry.isDirectory(), "not a directory");
      const dir = join(root, entry.name);
      const meta = parseJson(readRegular(join(dir, "take.json"), "take.json"), "take.json");
      need(meta.phrase_id === name[1] && matches(HASH, meta.input_hash), "bad metadata");
      need(matches(/^audio\.[a-z0-9]+$/, meta.audio?.file) && meta.alignment?.file === "alignment.json", "bad file name");
      for (const f of [meta.audio, meta.alignment]) need(sha256(readRegular(join(dir, f.file), "file")) === f.sha256, "changed");
      takes.push({ name: entry.name, phrase_id: name[1], input_hash: meta.input_hash,
        mismatch: meta.alignment.text_matches_script === false, audio_sha256: meta.audio.sha256 });
    } catch { unreadable.push(entry.name); }
  }
  return { takes, unreadable };
}

function estimate(characters, rate) {
  const out = {};
  if (rate.cost_per_1000_characters) {
    out.estimated_cost = round((characters / 1000) * rate.cost_per_1000_characters);
    out.currency = rate.currency;
  }
  if (rate.characters_per_second) out.estimated_seconds = round(characters / rate.characters_per_second);
  return out;
}

function plan(args) {
  const { common, phrases, rate } = loadScript(args.script);
  const { takes, unreadable } = readTakes(realDirectory(args.takes, "takes"));
  const counts = args.counts === undefined ? null : parseJson(args.counts, "counts");
  if (counts) {
    const ids = new Set(phrases.map(p => p.phrase_id));
    for (const [id, count] of Object.entries(counts)) {
      need(ids.has(id) && Number.isSafeInteger(count) && count >= 0, "counts must map known phrase IDs to nonnegative integers");
    }
  }
  const rows = phrases.map((p) => {
    const own = takes.filter((t) => t.phrase_id === p.phrase_id);
    const mismatched_takes = own.filter((t) => t.mismatch).map((t) => t.name);
    const matching_takes = own.filter((t) => !t.mismatch && t.input_hash === p.input_hash).map((t) => t.name);
    const outdated_takes = own.filter((t) => t.input_hash !== p.input_hash).map((t) => t.name);
    const status = matching_takes.length ? "current" : own.length ? "stale" : "new";
    const requested_takes = counts ? (Object.hasOwn(counts, p.phrase_id) ? counts[p.phrase_id] : 0) : Number(status !== "current");
    return { ...p, status, requested_takes, stale: status === "stale", matching_takes, mismatched_takes, outdated_takes, ...estimate(p.characters, rate) };
  });
  const total = (list) => {
    const characters = list.reduce((n, p) => n + p.characters, 0);
    return { phrases: list.length, characters, ...estimate(characters, rate) };
  };
  const selected = rows.filter(p => p.requested_takes > 0);
  const to_generate = total(selected.map(p => ({ characters: p.characters * p.requested_takes })));
  if (counts) to_generate.takes = selected.reduce((n, p) => n + p.requested_takes, 0);
  need(Object.values(to_generate).every(n => typeof n !== "number" || (Number.isFinite(n) && n <= Number.MAX_SAFE_INTEGER)),
    "counts exceed a safe total");
  return { ...common, phrases: rows, script_total: total(rows), to_generate,
    unreadable_takes: unreadable,
    takes_not_in_script: takes.filter((t) => !phrases.some((p) => p.phrase_id === t.phrase_id)).map((t) => t.name) };
}

function decodeAudio(value, format) {
  need(typeof value === "string" && value !== "", "response: audio_base64 is missing or empty");
  const audio = Buffer.from(value, "base64");
  need(audio.length > 0 && audio.toString("base64") === value, "response: audio_base64 is not valid base64");
  // Headerless formats (pcm, ulaw, alaw) cannot be recognised; only mp3 and wav are checked.
  if (format === "mp3") {
    need(audio.subarray(0, 3).toString("latin1") === "ID3" || (audio[0] === 0xff && (audio[1] & 0xe0) === 0xe0),
      "response: audio is not mp3 as output_format says");
  }
  if (format === "wav") need(audio.subarray(0, 4).toString("latin1") === "RIFF", "response: audio is not wav as output_format says");
  return audio;
}

/** Copies only the three known arrays, so no other response field reaches the disk. */
function checkAlignment(value, what) {
  if (value === null || value === undefined) return null;
  need(isObject(value), `response: ${what} must be an object or null`);
  const { characters, character_start_times_seconds: starts, character_end_times_seconds: ends } = value;
  need([characters, starts, ends].every(Array.isArray) && characters.length > 0
    && characters.length === starts.length && characters.length === ends.length,
    `response: ${what} needs three non-empty arrays of equal length`);
  characters.forEach((c, i) => {
    need(typeof c === "string" && c.length > 0 && c.length <= 16, `response: ${what} has an invalid character`);
    need(Number.isFinite(starts[i]) && Number.isFinite(ends[i]) && starts[i] >= 0 && ends[i] >= starts[i]
      && (i === 0 || starts[i] >= starts[i - 1]), `response: ${what} has invalid times`);
  });
  return { characters, character_start_times_seconds: starts, character_end_times_seconds: ends };
}

function unpack(args) {
  const { common, phrases } = loadScript(args.script);
  const phrase = phrases.find((p) => p.phrase_id === args.phrase);
  need(phrase, "--phrase is not in the script");
  need(phrase.input_hash === args["input-hash"], "--input-hash differs from the script: it changed after the plan was approved");
  const response = parseJson(readRegular(args.response, "response"), "response");
  const format = common.output_format.split("_")[0];
  const audio = decodeAudio(response.audio_base64, format);
  const alignment = checkAlignment(response.alignment, "alignment");
  const normalized_alignment = checkAlignment(response.normalized_alignment, "normalized_alignment");
  const timing = alignment ?? normalized_alignment;
  const alignmentJson = JSON.stringify({ alignment, normalized_alignment }, null, 1) + "\n";

  const root = realDirectory(args.out, "out");
  const audioHash = sha256(audio);
  const duplicate = readTakes(root).takes.find((t) => t.phrase_id === phrase.phrase_id && t.audio_sha256 === audioHash);
  need(!duplicate, `this audio is already unpacked as ${duplicate?.name}`);
  const numbers = readdirSync(root).map((n) => TAKE_DIR.exec(n)).filter((m) => m?.[1] === phrase.phrase_id).map((m) => Number(m[2]));
  const take = numbers.reduce((a, b) => Math.max(a, b), 0) + 1;
  const name = `${phrase.phrase_id}--take-${String(take).padStart(3, "0")}`;
  const { text, ...identity } = phrase;
  const meta = { ...common, ...identity, take,
    audio: { file: `audio.${EXTENSIONS[format]}`, bytes: audio.length, sha256: audioHash },
    alignment: { file: "alignment.json", sha256: sha256(alignmentJson), has_alignment: alignment !== null,
      has_normalized_alignment: normalized_alignment !== null,
      text_matches_script: alignment && alignment.characters.join("") === text },
    speech_end_seconds: timing && timing.character_end_times_seconds.reduce((a, b) => Math.max(a, b), 0),
    unpacked_at: new Date().toISOString() };

  const dir = join(root, name);
  mkdirSync(dir); // not recursive: fails if anything, including a symlink, has this name
  try {
    const write = (file, data) => writeFileSync(join(dir, file), data, { flag: "wx", mode: 0o444 });
    write(meta.audio.file, audio);
    write("alignment.json", alignmentJson);
    write("take.json", JSON.stringify(meta, null, 2) + "\n"); // last: a folder without it is incomplete
  } catch (error) {
    rmSync(dir, { recursive: true, force: true });
    throw error;
  }
  return { folder: dir, ...meta };
}

function parseCommand([command, ...rest]) {
  if (!Object.hasOwn(COMMANDS, command ?? "")) return null;
  const names = COMMANDS[command];
  try {
    const { values } = parseArgs({ args: rest, options: Object.fromEntries((command === "plan" ? [...names, "counts"] : names).map((n) => [n, { type: "string" }])) });
    return names.every((n) => values[n]) ? { command, values } : null;
  } catch { return null; }
}

const parsed = parseCommand(process.argv.slice(2));
if (!parsed) {
  console.error(USAGE);
  process.exitCode = 2;
} else {
  try {
    console.log(JSON.stringify((parsed.command === "plan" ? plan : unpack)(parsed.values), null, 2));
  } catch (error) {
    console.error(`error: ${error instanceof Fail ? error.message : `file operation failed (${error.code ?? "unexpected"})`}`);
    process.exitCode = 1;
  }
}
