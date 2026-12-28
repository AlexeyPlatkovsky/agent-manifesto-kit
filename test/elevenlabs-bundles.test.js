import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { sync } from "../dist/commands/sync.js";
import { scanBundles } from "../dist/catalog.js";

const groups = {
  core: ["shared", "models", "usage", "voices"],
  voiceover: ["text-to-speech", "forced-alignment", "pronunciation-dictionaries", "text-to-dialogue"],
  audio: ["text-to-sound-effects", "music", "audio-isolation"],
  transcription: ["speech-to-text"],
  dubbing: ["dubbing", "speech-to-speech"],
};
const names = Object.keys(groups).map(n => "elevenlabs-" + n);
test("only the curated ElevenLabs commands and the project voiceover workflow ship", () => {
  const bundles = scanBundles().filter(b => b.name.startsWith("elevenlabs-"));
  assert.deepEqual(bundles.map(b => b.name).sort(), [...names].sort());
  for (const bundle of bundles) {
    const skills = groups[bundle.name.slice(11)].map(n => "elevenlabs-" + n);
    if (bundle.name === "elevenlabs-voiceover") skills.push("video-voiceover");
    if (bundle.name !== "elevenlabs-core") skills.push("elevenlabs-shared");
    assert.deepEqual(bundle.items.map(s => s.name).sort(), skills.sort());
    assert.ok(bundle.description);
    for (const skill of bundle.items) {
      const doc = readFileSync(skill.sourcePath, "utf8");
      assert.doesNotMatch(doc, /--intent|feedback (?:missing-capability|docs)|--xi-api-key|--debug|generate-skills|xi-\.\.\./);
      assert.match(doc, /--schema/);
      if (skill.name === "video-voiceover") continue;
      assert.match(doc, /--dry-run/);
      assert.match(doc, /approval/i);
    }
  }
});
test("voiceover with core installs only seven CLI resources, shared instructions and one workflow for both providers", t => {
  const projectRoot = mkdtempSync(join(tmpdir(), "kit-voice-"));
  t.after(() => rmSync(projectRoot, { recursive: true, force: true }));
  assert.equal(sync({ projectRoot, names: ["elevenlabs-core", "elevenlabs-voiceover"] }), 0);
  for (const provider of [".claude", ".agents"]) {
    const root = join(projectRoot, provider, "skills");
    assert.equal(readdirSync(root).length, 9);
    const tts = readFileSync(join(root, "elevenlabs-text-to-speech/SKILL.md"), "utf8");
    assert.match(tts, /convert_with_timestamps/);
    assert.doesNotMatch(tts, /convert-with-timestamps/);
    assert.match(readFileSync(join(root, "video-voiceover/SKILL.md"), "utf8"), /audio_base64/);
    assert.ok(readFileSync(join(root, "video-voiceover/scripts/takes.mjs"), "utf8").length);
  }
});
