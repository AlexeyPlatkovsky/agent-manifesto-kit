---
name: video-voiceover
description: "Produce a video voiceover phrase by phrase with the ElevenLabs CLI. Costs money: every take spends the user's credits. Plans an approved script, estimates the cost, finds stale phrases, and stores each paid response as an immutable take with character timing. For narration that will be revised or synced to scenes. Not for a one-off speech clip, dubbing or transcription. Free recorded sounds: free-sounds. Local music: local-music-gen. Listening checks: local-audio-review."
---

# Video Voiceover

Turn an approved script into numbered takes that can be traced to a project, episode, scene, phrase and script
revision. The bundled script works offline on local files; the user's own ElevenLabs CLI makes the paid requests.

## Prerequisites

- Node.js 20 or newer: <https://nodejs.org>.
- ElevenLabs CLI, installed and signed in by the user: <https://github.com/elevenlabs/cli>. The commands below were
  checked with v1.20.0. Check with `elevenlabs --version`. If it is missing or signed out, give the user the link and
  continue with the plan. The CLI can load a local `.env`. Use a trusted working directory. Keep API keys out of the chat, the script file and command arguments.
- `$SKILL_DIR` below is the folder of this `SKILL.md`.

## Script File

Keep it in the project, for example `voiceover/script.json`:

```json
{
  "approved": true,
  "project": "Product Tour",
  "episode": "ep-01",
  "revision": "r3",
  "voice_id": "VOICEID",
  "language": "en",
  "model_id": "eleven_flash_v2_5",
  "output_format": "mp3_44100_128",
  "settings": { "stability": 0.5, "similarity_boost": 0.75 },
  "phrases": [
    { "id": "s01-p01", "scene": "scene-01", "text": "Welcome to the tour." },
    { "id": "s01-p02", "scene": "scene-01", "text": "It takes two minutes." }
  ]
}
```

- `approved` records that the user approved this text. Set it only after they did; change `revision` with the text.
- Phrase IDs are stable: lowercase letters and digits joined by single `-` or `_`. Keep the ID when the text changes.
- Optional: `voice_id` in a phrase (another speaker); `dictionaries`, a list of `{ "id", "version_id" }`; the settings
  `style`, `speed` and `use_speaker_boost`.
- Optional `rate`: `cost_per_1000_characters` with `currency`, and `characters_per_second`. Take the price from the
  user's plan or <https://elevenlabs.io/pricing/api>, and the pace from an existing take. Without a rate the plan gives
  only character counts; report cost or duration as unknown.
- Unknown fields are rejected, because the input hash would not cover them.

## Procedure

1. **Plan.** Prepare the directories once. The plan itself prints JSON without changing files.

   ```sh
   mkdir -p voiceover/takes voiceover/responses
   node "$SKILL_DIR/scripts/takes.mjs" plan --script voiceover/script.json --takes voiceover/takes
   ```

   Each phrase gets an `input_hash` over text, voice, language, model, output format, settings and dictionary
   versions. `status` is `new` (no take), `stale` (takes exist but none matches the inputs without a known text mismatch) or `current` (a usable take matches).
   `to_generate` totals the new and stale phrases. Look at `unreadable_takes` before generating: those folders are
   incomplete or changed, and may hold audio that was already paid for.

2. **Check locally.** Read the schema for the parameter names of language, output format, voice
   settings and dictionaries, then preview with the same values as in the script file:

   ```sh
   elevenlabs text-to-speech convert_with_timestamps --schema
   elevenlabs text-to-speech convert_with_timestamps --voice-id VOICEID --text 'Welcome to the tour.' \
     --model-id eleven_flash_v2_5 --language-code en --output-format mp3_44100_128 \
     --voice-settings '{"stability":0.5,"similarity_boost":0.75}' --dry-run --format json
   ```

   For `eleven_multilingual_v2` omit `--language-code`. It does not support language enforcement.
   Pass the text as one quoted argument (`'` inside single quotes is `'\''`). Add no audio-changing option that the
   script file does not record: the take would claim inputs it was not made from.

3. **Get approval to spend.** Show the phrases, characters, voice, model, number of takes per phrase, and the cost
   estimate or "unknown". Estimates are not a quote: billing depends on the plan and model. Confirm that the user may
   use the voice for this video; a cloned voice needs the speaker's consent. Approval covers the listed input hashes
   and number of takes. More takes or changed inputs need a new approval.

   The default plan counts one take per new or stale phrase. For repeats or a subset rerun the plan
   with `--counts '{"s01-p01":2,"s01-p02":1}'`. Specify every requested phrase, including current ones.
   Others count as zero. Use this plan's `to_generate` totals for approval. Before requesting a new take
   check for a paid response waiting to be unpacked.

4. **Generate one phrase at a time.** Run the approved request without `--dry-run`, with every parameter from step 2.
   Use a new response file for each request; `set -C` stops the shell before the paid call if the file exists:

   ```sh
   ( set -C; elevenlabs text-to-speech convert_with_timestamps --voice-id VOICEID --text 'Welcome to the tour.' \
     --model-id eleven_flash_v2_5 --language-code en --output-format mp3_44100_128 \
     --voice-settings '{"stability":0.5,"similarity_boost":0.75}' --format json > voiceover/responses/s01-p01.r1.json )
   ```

   After a timeout, interruption or unclear error, the request may still have been charged. Check the response file,
   then the account's generation history or usage, before asking to retry.

5. **Unpack.** Keep the JSON response containing `audio_base64` and timing. Use the `input_hash` from the approved plan.

   ```sh
   node "$SKILL_DIR/scripts/takes.mjs" unpack --script voiceover/script.json --phrase s01-p01 \
     --input-hash "$INPUT_HASH" --response voiceover/responses/s01-p01.r1.json --out voiceover/takes
   ```

   For the example, this creates `voiceover/takes/s01-p01--take-001/` with `audio.mp3`, `alignment.json` and `take.json`. The next
   take gets the next number; existing folders are not touched. If it fails, keep the response and fix the cause: the
   audio is paid for, so do not generate again to get around a local error.

6. **Review.** Let the user listen and choose. Record the chosen folder in the project's edit list, not in the take.
   `current` means only that the inputs match, not that the take was chosen.

## Reading a Take

- Times in `alignment.json` are seconds from the start of that phrase's audio; add the phrase's position on the video
  timeline. `alignment` follows the sent text, `normalized_alignment` the text as spoken (numbers, abbreviations).
- Either can be `null`. If both are, `speech_end_seconds` is `null` too, and captions need a separate alignment step.
- `text_matches_script: false` means the timed characters differ from the script. Compare them before using the take:
  the wrong text may have been sent. These takes appear in `mismatched_takes` and cannot make a phrase current.
- `speech_end_seconds` is the end of the last character. The audio file can be longer; measure it for exact cuts.

## Script Contract

- Exit code 0: JSON on stdout. 1: one `error:` line on stderr and no new folder. 2: wrong arguments, usage on stderr.
- The `--takes` and `--out` folders must exist. Symlinks are refused for them and for input files.
- `unpack` rejects a changed script, an unknown phrase, invalid base64, audio that is not the declared mp3 or wav,
  broken timing arrays, and audio already unpacked for that phrase.
- Only the audio and the timing arrays are copied from the response. Other response fields are dropped.

## Output

Report the takes created with their folders, phrases still new or stale, characters sent, estimated cost or "unknown"
(actual cost only if read from the account), missing timing, and any request whose outcome is unclear.
