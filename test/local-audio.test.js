import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SKILLS = fileURLToPath(new URL("../collection/skills/", import.meta.url));
const GENERATE = join(SKILLS, "local-music-gen/scripts/generate.py");
const REVIEW = join(SKILLS, "local-audio-review/scripts");
const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1" };
for (const key of Object.keys(env)) if (/^(ACESTEP_|AUDIOBOX_)/.test(key)) delete env[key];
const python = (args, extra = {}) => spawnSync("python3", args, { encoding: "utf8", env: { ...env, ...extra } });
const hasFfmpeg = ["ffmpeg", "ffprobe"].every((tool) => spawnSync(tool, ["-version"]).status === 0);

function inFolder(body) {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "akt-audio-")));
  const put = (name, text) => { mkdirSync(dirname(join(dir, name)), { recursive: true }); writeFileSync(join(dir, name), text); return join(dir, name); };
  try { body(dir, put); } finally { rmSync(dir, { recursive: true, force: true }); }
}

/** A checkout of ACE-Step whose model writes text files named by a hash, as the real one does with audio. */
function fakeAceStep(put, { weights = true } = {}) {
  put("ace/acestep/__init__.py", "");
  put("ace/acestep/handler.py", `class AceStepHandler:
    def initialize_service(self, project_root, config_path, device): return "loaded", True
`);
  put("ace/acestep/llm_inference.py", `class LLMHandler:
    def initialize(self, checkpoint_dir, lm_model_path, backend, device): return "loaded", True
`);
  put("ace/acestep/inference.py", `import json, os
from types import SimpleNamespace as Bag
GenerationParams = GenerationConfig = lambda **values: Bag(**values)
def generate_music(dit, llm, params, config, save_dir):
    if params.caption == "fail": return Bag(success=False, error="no luck", audios=[])
    audios = []
    for seed in config.seeds:
        path = os.path.join(save_dir, f"hash-{seed}.wav")
        with open(path, "w") as file: json.dump({**vars(params), "seed": seed}, file)
        audios.append({"path": path})
    return Bag(success=True, error=None, audios=audios)
`);
  chmodSync(put("ace/.venv/bin/python", '#!/bin/sh\nexec python3 "$@"\n'), 0o755);
  if (weights) for (const name of ["vae", "Qwen3-Embedding-0.6B", "acestep-v15-turbo", "acestep-5Hz-lm-1.7B"]) put(`ace/checkpoints/${name}/model.safetensors`, "");
}

test("generate.py names the tracks by job and seed, passes the job on and overwrites nothing", { skip: process.platform === "win32" }, () => {
  inFolder((dir, put) => {
    fakeAceStep(put);
    const jobs = put("jobs.json", JSON.stringify({ jobs: [
      { name: "bed", caption: "drone", duration: 60, bpm: 70, seed: 11, negative: "drums", cot_caption: false },
      { name: "fix", task: "repaint", source: "track.wav", start: 5, end: 9, caption: "piano", variants: 1 },
      { name: "strings", task: "cover", source: "track.wav", strength: 0.2, caption: "quartet", variants: 1 },
    ] }));
    put("track.wav", "x");
    const run = () => python([GENERATE, jobs, "--out", join(dir, "out")], { ACESTEP_HOME: join(dir, "ace") });
    const first = run();
    assert.equal(first.status, 0, first.stderr);
    assert.deepEqual(readdirSync(join(dir, "out/bed")).sort(), ["bed_v1_seed11.wav", "bed_v2_seed12.wav", "job.json"]);
    const track = (path) => JSON.parse(readFileSync(join(dir, "out", path), "utf8"));
    const bed = track("bed/bed_v2_seed12.wav");
    assert.deepEqual([bed.seed, bed.bpm, bed.lm_negative_prompt, bed.use_cot_caption, bed.inference_steps, bed.shift, bed.lyrics],
      [12, 70, "drums", false, 8, 3, "[Instrumental]"]);
    const fix = track("fix/fix_v1_seed1.wav");
    assert.deepEqual([fix.src_audio, fix.repainting_start, fix.repainting_end, fix.chunk_mask_mode], [join(dir, "track.wav"), 5, 9, "explicit"]);
    assert.equal(track("strings/strings_v1_seed1.wav").audio_cover_strength, 0.2);
    const again = run();
    assert.notEqual(again.status, 0);
    assert.match(again.stderr, /exists; change name or seed/);
  });
});

test("generate.py reports a failed job and still makes the others", { skip: process.platform === "win32" }, () => {
  inFolder((dir, put) => {
    fakeAceStep(put);
    const jobs = put("jobs.json", JSON.stringify({ jobs: [{ name: "a", caption: "fail" }, { name: "b", caption: "ok", variants: 1 }] }));
    const result = python([GENERATE, jobs, "--out", join(dir, "out"), "--home", join(dir, "ace")]);
    assert.equal(result.status, 1);
    assert.match(result.stdout, /FAILED a: no luck/);
    assert.ok(existsSync(join(dir, "out/b/b_v1_seed1.wav")));
  });
});

test("generate.py finds mistakes in a job before a model is loaded", () => {
  inFolder((dir, put) => {
    const good = { name: "x", caption: "drone" };
    const cases = [
      [{ ...good, bpm: 20 }, /bpm: a whole number from 30 to 300/], [{ ...good, duration: 700 }, /duration/],
      [{ ...good, caption: "a".repeat(513) }, /caption/], [{ ...good, timesignature: "5" }, /timesignature/],
      [{ ...good, name: "../up" }, /name/], [{ ...good, tempo: 90 }, /unknown field tempo/],
      [{ ...good, lyrics: "la" }, /"instrumental": false/], [{ ...good, start: 2 }, /start belongs to repaint/],
      [{ ...good, task: "cover", source: "none.wav" }, /not found: none\.wav/],
      [{ ...good, variants: true }, /variants/],
      // null is not "left out": it used to pass and to stop the run after the models were loaded
      ...["bpm", "duration", "variants", "seed"].map((key) => [{ ...good, [key]: null }, new RegExp(`${key}: a (whole )?number from`)]),
      [{ ...good, task: "repaint", source: "jobs.json", start: null, end: 5 }, /start: a number from/],
    ];
    for (const [job, message] of cases) {
      const result = python([GENERATE, put("jobs.json", JSON.stringify({ jobs: [job] })), "--check"]);
      assert.equal(result.status, 1, JSON.stringify(job));
      assert.match(result.stderr, message);
    }
    const twice = python([GENERATE, put("jobs.json", JSON.stringify({ jobs: [good, good] })), "--check"]);
    assert.match(twice.stderr, /two jobs are named x/);
  });
});

test("generate.py names what is missing instead of starting a download", () => {
  inFolder((dir, put) => {
    const check = (...args) => { const result = python([GENERATE, "--check", ...args]); return [result.status, JSON.parse(result.stdout)]; };
    assert.match(check()[1].problems[0], /ACESTEP_HOME is not set/);
    fakeAceStep(put, { weights: false });
    const [status, report] = check("--home", join(dir, "ace"));
    assert.equal(status, 1);
    assert.match(report.problems.join(), /no weights for vae, .*acestep-download/);
    const jobs = put("jobs.json", JSON.stringify({ jobs: [{ name: "x", caption: "drone" }] }));
    const run = python([GENERATE, jobs, "--out", join(dir, "out"), "--home", join(dir, "ace")]);
    assert.notEqual(run.status, 0);
    assert.ok(!existsSync(join(dir, "out")));
  });
});

test("measure.py reads ffmpeg's reports and sets its flags", () => {
  const code = `
import json, sys
sys.path.insert(0, sys.argv[1])
import measure as m
text = "[ebur128] I: -70.0 LUFS\\nSummary:\\n  Integrated loudness:\\n    I:         -17.3 LUFS\\n    Threshold: -27.9 LUFS\\n  Loudness range:\\n    LRA:         6.2 LU\\n  True peak:\\n    Peak:        0.4 dBFS\\n"
row = {"seconds": 15.0, **m.parse_loudness(text), "silences": m.parse_silences("silence_start: 5\\nsilence_end: 6.5 |\\nsilence_start: 13.4", 15.0)}
print(json.dumps([row, m.flags(row), m.parse_loudness("Summary: I: -inf LUFS LRA: 0.0 LU Peak: -inf dBFS")]))`;
  const result = python(["-c", code, REVIEW]);
  assert.equal(result.status, 0, result.stderr);
  const [row, flags, silent] = JSON.parse(result.stdout);
  assert.deepEqual(row, { seconds: 15, lufs: -17.3, lra: 6.2, true_peak_db: 0.4, silences: [[5, 6.5], [13.4, 15]] });
  assert.deepEqual(flags, ["PEAK_ABOVE_0_DBTP", "SILENCE_INSIDE"]);
  assert.deepEqual(silent, { lufs: null, lra: 0, true_peak_db: null });
});

test("measure.py measures a real file", { skip: !hasFfmpeg && "ffmpeg is not installed" }, () => {
  inFolder((dir) => {
    const file = join(dir, "tone.wav");
    const graph = "sine=440:d=1,volume=-12dB[a];anullsrc=r=44100:cl=mono,atrim=0:1[b];sine=440:d=1,volume=-12dB[c];[a][b][c]concat=n=3:v=0:a=1";
    assert.equal(spawnSync("ffmpeg", ["-v", "error", "-filter_complex", graph, file]).status, 0);
    const result = python([join(REVIEW, "measure.py"), file, join(dir, "none.wav"), "--window", "1", "--pictures", join(dir, "pics")]);
    assert.equal(result.status, 1, "a missing file is reported by the exit code");
    assert.match(result.stderr, /none\.wav/);
    const row = JSON.parse(result.stdout);
    assert.equal(row.seconds, 3);
    assert.equal(row.levels_db.length, 3);
    assert.ok(row.levels_db[0] > -40 && (row.levels_db[1] === null || row.levels_db[1] < -80), JSON.stringify(row.levels_db));
    assert.deepEqual(row.flags, ["SILENCE_INSIDE"]);
    assert.ok(existsSync(join(dir, "pics/01_tone_spectrum.png")));
  });
});

test("score.py scores readable files, reports the others and says how to get its packages", () => {
  inFolder((dir, put) => {
    put("stub/soundfile.py", `class Data:
    T = property(lambda self: self)
    def copy(self): return self
def read(path, dtype, always_2d):
    if path.endswith("bad.wav"): raise RuntimeError("not audio")
    return Data(), 48000
`);
    put("stub/torch.py", "def from_numpy(data): return data\n");
    put("stub/audiobox_aesthetics/__init__.py", "");
    put("stub/audiobox_aesthetics/infer.py", `class Predictor:
    def forward(self, batch): return [{"CE": 7.456, "CU": 1, "PC": 2, "PQ": 8.1}]
def initialize_predictor(path): return Predictor()
`);
    const model = put("checkpoint.pt", "");
    const script = join(REVIEW, "score.py");
    const result = python([script, "a.wav", "bad.wav"], { PYTHONPATH: join(dir, "stub"), AUDIOBOX_CHECKPOINT: model });
    assert.equal(result.status, 1);
    assert.deepEqual(JSON.parse(result.stdout), { file: "a.wav", CE: 7.46, CU: 1, PC: 2, PQ: 8.1 });
    assert.match(result.stderr, /bad\.wav: not audio/);
    const missing = python([script, "a.wav"], { PYTHONPATH: join(dir, "stub"), AUDIOBOX_CHECKPOINT: join(dir, "none.pt") });
    assert.match(missing.stderr, /AUDIOBOX_CHECKPOINT: no such file/);
    const bare = python(["-S", script, "a.wav"], { PYTHONPATH: "" });
    assert.notEqual(bare.status, 0);
    assert.match(bare.stderr, /uv run --script/);
  });
});

test("the two skills name no machine paths", () => {
  for (const name of ["local-music-gen", "local-audio-review"]) {
    const files = readdirSync(join(SKILLS, name), { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile());
    assert.ok(files.some((entry) => entry.name === "openai.yaml"), name);
    for (const entry of files) {
      const text = readFileSync(join(entry.parentPath ?? entry.path, entry.name), "utf8");
      assert.doesNotMatch(text, /\/Users\/|~\/Documents|IdeaProjects|local-ai\//, `${name}/${entry.name}`);
    }
  }
});
