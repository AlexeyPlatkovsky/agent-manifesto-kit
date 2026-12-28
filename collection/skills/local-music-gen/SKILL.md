---
name: local-music-gen
description: "Generate music on an Apple-silicon Mac with ACE-Step 1.5: instrumental scores, beds under narration, songs with lyrics, any genre, with exact length, BPM, key and time signature, plus repaint and cover of an existing track. Use when a film, video, game or explainer needs music. Not for sound effects (sfx-creator), finding recorded sounds (free-sounds), speech (video-voiceover) or checking a finished track (local-audio-review)."
---

# Local Music Generation (ACE-Step 1.5)

Prepare candidates, rule out failures by measurement, and let the user pick by ear. You cannot listen, so never say that
a track sounds good.

## Prerequisites

- A Mac with Apple silicon, macOS 14 or newer, 24 GB of memory or more (peak 15 GB measured), 12 GB of free disk.
- A checkout of [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5) with its weights, named by `ACESTEP_HOME`.
- `ffmpeg` for the checks.

`S=<this skill>/scripts/generate.py`, then `python3 $S --check`: `"ok": true` means ready; otherwise `problems` names what
is missing and the command for it. Read [references/setup.md](references/setup.md) when the check fails, before the first
installation, on a Mac with less memory, on Windows or Linux, or for a question about licences. Installing means a
download of about 10 GB: ask the user first. If `ACESTEP_HOME` is not set, ask where the checkout is, do not search the disk.

## Run

```bash
python3 $S jobs.json --check --out music      # job file and installation, loads nothing
python3 $S jobs.json --out music              # writes music/<name>/<name>_v1_seed11.wav ... and job.json
```

One model load serves every job in the file, so put all jobs of a round into one:

```json
{"jobs": [{
  "name": "rock-anthem",
  "caption": "energetic instrumental rock, driving live drums, distorted electric guitars, catchy lead riff, punchy bass, intro, build, chorus and outro",
  "duration": 120, "bpm": 140, "keyscale": "E minor", "timesignature": "4", "variants": 2, "seed": 11
}]}
```

- `caption` (at most 512 characters) is the prompt: genre, instruments, mood, energy, production, structure words.
- `duration` 10-600 s, `bpm` 30-300, `keyscale` like "D major" or "F# minor", `timesignature` "2", "3", "4" or "6".
  A field left out is chosen by the planner, the language model that prepares the track.
- `variants` 1-8 (default 2) use the seeds `seed`, `seed + 1` and so on. Two or three are cheap.
- `negative`: what to keep out. `"cot_caption": false` stops the planner from rewriting the caption.
- Songs: `"instrumental": false`, `lyrics` with the tags `[Verse]`, `[Chorus]`, `[Bridge]` (at most 4096 characters), and
  `language` such as "en".
- Repaint: `"task": "repaint"`, `source`, `start`, `end` in seconds, and a caption for the new part. The rest of the track
  stays the same apart from a small change of level.
- Cover: `"task": "cover"`, `source`, `strength` 0-1: 1.0 keeps the structure, about 0.2 only borrows the style.
  Use only a source the user may adapt.
- Steps, shift and guidance are fixed for the turbo model. Extend, lego, extract and complete need the base model and
  are not covered by the script.

Measured on an M5 Pro with 48 GB: loading 19-27 s; two tracks of 120 s in 70-120 s, two of 235 s in 155-215 s, three of
100 s in 110-140 s. Run anything longer than a short clip in the background.

For a film take BPM and duration from its cue list, so that downbeats can land on cuts.

## Prompt lessons (measured)

- "No drums" in the caption is ignored. For a quiet bed use `negative` ("drums, percussion, beat, groove, build-up, loud
  climax") with `"cot_caption": false`, and describe what is there: "minimal ambient drone, sustained pads, constant quiet
  dynamics from start to end".
- "Documentary", "cinematic" and "epic" pull in a build with drums in the middle of the track.
- The last 5-10 s fade out, and a clip of 15 s was silent for its last 1.5-4 s. Ask for 10 s more than needed and trim.
- Tracks come out at about -14 to -18 LUFS with a true peak near -1 dB. Under a voice-over put the bed near -26 LUFS.

## Check every candidate

Use `local-audio-review`: its `measure.py` and `score.py` cover everything below. Without that skill, tell the user
`agentkit sync local-audio-review` (CLI of the npm package `agent-manifesto-kit`), report onset strength and scores as not
checked, and measure the rest:

```bash
ffmpeg -nostats -i x.wav -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):"
ffmpeg -v error -y -i x.wav -lavfi "showspectrumpic=s=1200x300:legend=0:scale=log" x.png
```

- Look at the spectrogram. A calm bed stays sparse; regular full-height stripes are drums or a pulse; a sudden wide block
  is a loud section.
- A calm bed has a flat level curve (every 15 s) and a mean onset strength near 0.5; pulsing tracks were at 1.4 and more.
- A measured tempo of half or double the requested BPM is normal.
- Then rank the rest, and give the user the best 2-4 files with what each check showed.

## Boundaries

- The code and the weights are MIT, and the model card allows commercial use of the music. The authors ask you to check
  that a track is original, to say that AI was used, and to get permission before adapting protected material. Do not put
  the name of a living artist or a protected song into a caption for a product; describe the style instead.
- Keep finished tracks with the project that uses them, and large audio out of Git unless the project tracks it. Trial
  runs are deleted when the user is done with them.

## Output

The files with seed, length, BPM and key; what was dropped and why; what each check showed for the shortlist; that nobody
has listened yet; the job file, so that a track can be made again.
