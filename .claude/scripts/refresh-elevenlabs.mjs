// Maintainer tool. Only reviewed command names cross the generator boundary.
import { createHash, randomUUID } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";
import { lstatSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const resource = (methods, description, use) => ({ methods: methods.split(" ").filter(Boolean), description, use });
export const groups = {
  core: {
    shared: resource("", "Check ElevenLabs CLI authentication, input and output conventions before using a speech or audio resource.",
      "Use a trusted working directory. The CLI can load a local .env automatically. Prefer an existing keyring login or a secret supplied by the user's environment. Do not put keys in command arguments, transcripts, project files or reports. Choose --format json for structured results. Use --output only for binary operations identified by their schema. Do not forward diagnostic headers or raw request dumps."),
    voices: resource("search get", "Find an existing authorized ElevenLabs voice and confirm its ID before narration.",
      "Resolve a display name to one voice_id, then verify the ID against the approved channel or brief. Report ambiguity. Search results do not grant permission to use a voice. This selection excludes voice cloning, sharing and editing."),
    models: resource("list", "Check which ElevenLabs models support the requested language and audio operation.",
      "Match the requested operation, language, features and length to the available model IDs. Record the chosen ID explicitly for repeatable takes. Flag unavailable requirements before changing models."),
    usage: resource("get", "Read ElevenLabs character usage for a specified reporting window.",
      "Inspect the schema for start_unix and end_unix units. Record the exact window, time zone, filters and total. Account-level usage may include parallel jobs. Attribute a charge to a take only with matching evidence."),
  },
  voiceover: {
    "text-to-speech": resource("convert convert_with_timestamps", "Render one approved passage with an authorized ElevenLabs voice. Use for one clip. For a series of versioned takes choose a phrase tracking workflow.",
      "Set voice_id, text and model_id explicitly. For timed delivery use convert_with_timestamps. Decode audio_base64 separately and keep the original and normalized alignment distinct. Null alignment means timing is unavailable. Keep each take under a new ID."),
    "forced-alignment": resource("create", "Align a permitted existing recording to its verified transcript with ElevenLabs. For audio without text, transcribe it first.",
      "Use the file and matching text from the same take. Check time order, the first and last phrase, and drift against the recording. Preserve the source transcript and flag uncertain segments instead of inventing timestamps."),
    "pronunciation-dictionaries": resource("list get download", "Resolve an existing ElevenLabs pronunciation dictionary and version for a narration.",
      "Select a dictionary by ID, check the intended language and model support, then pin its version. Flag affected names and terms when the version changes. Leave the shared dictionary unchanged."),
    "text-to-dialogue": resource("convert convert_with_timestamps", "Produce an approved multi-speaker dialogue with ElevenLabs.",
      "Build ordered inputs from speaker IDs and exact lines. Check consent for every voice. Preserve turn order and take IDs, and verify speaker boundaries against the returned timing. Flag missing timing."),
  },
  audio: {
    "text-to-sound-effects": resource("convert", "Create an ElevenLabs sound effect for a cue of known duration.",
      "Agree on the cue, duration, prompt and loop requirement. Verify the model limits, then listen at the cut and both sides of a loop. Keep an unmixed version."),
    music: resource("compose compose_detailed", "Prepare an ElevenLabs music cue from a cleared brief or composition plan.",
      "Specify duration, sections and the speech intervals to leave clear. Confirm permitted use for the release. Check the actual length and transitions in the mix. Keep the music separate from narration."),
    "audio-isolation": resource("convert", "Isolate speech in a permitted source recording with ElevenLabs.",
      "Identify the clip range and confirm upload rights. Keep the source. Compare the isolated track with the same range for missing consonants, artifacts and changes in duration."),
  },
  transcription: {
    "speech-to-text": resource("convert", "Transcribe an authorized recording with ElevenLabs, preserving timestamps and speaker information when available. Use alignment instead when the correct text is known.",
      "Identify the source and permission to send it. Set the model and language if known. Choose timestamp granularity and speaker separation from the schema. Preserve the raw transcript locally and mark uncertain words in a separate revision."),
  },
  dubbing: {
    dubbing: resource("create get list", "Submit or check an approved ElevenLabs dubbing job for one target language.",
      "Check rights to dub the source and use the voices. Specify source and target language. Record the dubbing_id immediately. Poll the existing job with get. Obtain the rendered media from the approved job in the dashboard. Check duration, speaker identity and translations before approval."),
    "speech-to-speech": resource("convert", "Convert an approved performance into an authorized target voice with ElevenLabs.",
      "Confirm permission for both source recording and target voice. Bind audio and voice_id to their revisions. Compare pacing and intelligibility against the source before replacing any editorial selection."),
  },
};

function read(root, relative) {
  let file = root;
  for (const part of relative.split("/")) {
    file = join(file, part);
    const info = lstatSync(file, { throwIfNoEntry: false });
    if (!info) return null;
    if (info.isSymbolicLink()) throw new Error("Refusing link in " + relative);
    if (part === "SKILL.md" && (!info.isFile() || info.size > 65536)) throw new Error("Invalid file " + relative);
  }
  return readFileSync(file, "utf8");
}

const reads = new Set(["voices", "usage", "models", "pronunciation-dictionaries"]);
function execution(name) {
  if (reads.has(name)) return "Run without `--dry-run` to read the requested data. Read-only operations here need no spending approval.";
  const mixed = name === "dubbing" ? "Use `get` or `list` for read-only status without a separate spending approval. Only `create` starts a job. " : "";
  const shared = name === "shared" ? "For a requested read, run without `--dry-run`. " : "";
  return mixed + shared + "For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.";
}

function render(name, spec, raw, version, skipped) {
  const full = "elevenlabs-" + name;
  const src = read(raw, full + "/SKILL.md")?.replaceAll("\r\n", "\n");
  if (!src || !src.split("\n---\n")[0].split("\n").some(s => s === 'name: "' + full + '"' || s === "name: " + full)) {
    throw new Error("Missing or renamed generated skill " + full);
  }
  const top = (src.split("## API Resources\n")[1] || "").split(/^#/m)[0];
  const methods = new Set(Array.from(top.matchAll(/^\s*- `([a-z_]+)`/gm), m => m[1]));
  for (const op of methods) if (!spec.methods.includes(op)) skipped.push(name + " " + op);
  const examples = spec.methods.map(method => {
    if (!methods.has(method)) throw new Error("Review changed CLI operation " + name + " " + method);
    return "elevenlabs " + name + " " + method + " --schema";
  });
  if (!examples.length) examples.push("elevenlabs --schema", "elevenlabs <resource> <method> --schema");
  const shared = name === "shared" ? "Use `elevenlabs auth login` in a trusted terminal if the user wants to sign in." :
    "For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.";
  return [
    "---", "name: " + full, "description: " + JSON.stringify(spec.description), "---", "",
    "# ElevenLabs " + name.replaceAll("-", " "), "",
    "## Prerequisites", "",
    "If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against " + version + ".", "",
    shared, "", "## Procedure", "",
    "Inspect the installed schema for required inputs and response type.", "", "```sh", ...examples, "```", "",
    spec.use, "",
    "Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.", "",
    "## Boundaries", "",
    execution(name), "",
    "## Output", "",
    "Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.", "",
  ].join("\n");
}

export function planRefresh({ root, raw, version }) {
  if (!/^\d+\.\d+\.\d+$/.test(version)) throw new Error("Expected a released CLI version");
  const changes = [], skipped = [];
  for (const [bundle, entries] of Object.entries(groups)) {
    for (const [name, spec] of Object.entries(entries)) {
      const file = "collection/bundles/elevenlabs-" + bundle + "/skills/elevenlabs-" + name + "/SKILL.md";
      const after = render(name, spec, raw, version, skipped);
      const before = read(root, file);
      const prior = /(?:Commands|Command names) checked against (\d+\.\d+\.\d+)/.exec(before)?.[1];
      if (prior && prior.localeCompare(version, "en", { numeric: true }) > 0) {
        throw new Error("Refusing CLI downgrade from " + prior + " to " + version);
      }
      if (before !== after) changes.push({ file, before, after });
    }
  }
  return { root, changes, skipped, id: createHash("sha256").update(JSON.stringify(changes)).digest("hex") };
}

export function applyRefresh(plan, id) {
  if (id !== plan.id) throw new Error("Preview the current changes before applying");
  for (const change of plan.changes) {
    if (read(plan.root, change.file) !== change.before) throw new Error("File changed: " + change.file);
  }
  for (const { file, after } of plan.changes) {
    const target = join(plan.root, file);
    const temporary = target + "." + randomUUID();
    mkdirSync(dirname(target), { recursive: true });
    try {
      writeFileSync(temporary, after, { flag: "wx" });
      renameSync(temporary, target);
    } finally {
      rmSync(temporary, { force: true });
    }
  }
}

function main(args) {
  if (args.length && (args.length !== 2 || args[0] !== "--apply")) throw new Error("Use --apply <preview-id> or no arguments");
  const root = fileURLToPath(new URL("../../", import.meta.url));
  const cwd = mkdtempSync(join(tmpdir(), "kit-eleven-"));
  try {
    const raw = join(cwd, "generated");
    const env = { HOME: cwd, USERPROFILE: cwd, PATH: process.env.PATH, CI: "true", NO_COLOR: "1" };
    const run = (...argv) => execFileSync("elevenlabs", argv, { cwd, env, encoding: "utf8", timeout: 30000 });
    const version = run("--version").trim().replace(/^elevenlabs /, "");
    run("generate-skills", "--output-dir", raw);
    const plan = planRefresh({ root, raw, version });
    console.log("Checked command names against installed CLI " + version + ". Schemas and the latest release are not compared.");
    console.log("Excluded top-level operations: " + (plan.skipped.join(", ") || "none"));
    const custom = read(root, "collection/bundles/elevenlabs-voiceover/skills/video-voiceover/SKILL.md");
    if (!custom?.includes("checked with v" + version + ".")) console.warn("Check video-voiceover examples against this CLI separately.");
    if (args.length) {
      applyRefresh(plan, args[1]);
      console.log("Updated " + plan.changes.length + " skills.");
      return;
    }
    for (const { file, before, after } of plan.changes) {
      writeFileSync(join(cwd, "before"), before ?? "");
      writeFileSync(join(cwd, "after"), after);
      console.log(file);
      const diff = spawnSync("git", ["diff", "--no-index", "--no-ext-diff", "--no-textconv", "--", "before", "after"],
        { cwd, env, encoding: "utf8" });
      if (diff.status !== 1) throw new Error("Cannot display changes for " + file);
      process.stdout.write(diff.stdout);
    }
    console.log(plan.changes.length ? "Review the diff, then run with --apply " + plan.id : "No changes to curated skills.");
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main(process.argv.slice(2));
