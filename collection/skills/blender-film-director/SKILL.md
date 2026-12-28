---
name: blender-film-director
description: Direct a 3D animated film or scene in headless Blender by code - story, storyboard, cameras, animatic, cutting, rhythm, final render and sound mix, with number checks for feet, camera, contact and size. Use for a short film, trailer, fight or cartoon, a storyboard ("раскадровка") or animatic, or when a scene looks weightless, small or badly filmed. Not for a single model (blender-asset), a game scene (concept-scene-builder), voice-over alone (video-voiceover), AI video or 2D motion graphics.
---

# Blender Film Director

You direct, animate and film; Blender draws what the code says. The user is the producer and decides at the stops.

- **Look at your own pictures before calling anything ready.** Name the three weakest things and fix those first.
- **Cheap version first.** A wrong camera costs seconds in the grey animatic and an evening in the final: story before
  models, storyboard before movement, timing before detail.
- Everything stays on this computer. A cloud service only when the user asks for it by name.

## Prerequisites

[Blender](https://www.blender.org/download/) 5.0 or newer (checked with 5.2.1 and 5.3.1; `BLENDER=/path` picks one),
[ffmpeg](https://ffmpeg.org/download.html) and [uv](https://docs.astral.sh/uv/), or Python 3.10+ with `pip install pillow numpy`.
`$D` below stands for `uv run <this skill>/scripts/director.py`; `$D doctor` says what is missing, `$D --help` lists every command.

| Command | Result in `FILM/out/` |
| --- | --- |
| `$D new NAME` | folder `film-NAME` with the starter film |
| `$D still FILM --at 3.2,hit,03:0.5` | pictures at a film second, a beat, or shot:second |
| `$D looks FILM --at 3.2` | one moment in every look |
| `$D poses FILM --who hero` | all poses of a character, and once more as black shapes |
| `$D light FILM --name lamp --at 3.2` | the picture with this light on and off |
| `$D board FILM` / `$D animatic FILM` | storyboard page / the whole film in quick grey with sound |
| `$D check FILM` | feet, camera, contact, size, line in numbers; exit code 1 on a FAIL |
| `$D strip FILM --shot 04 --every 1` | the frames of one shot side by side |
| `$D render FILM [--final] [--shots 02,04]`, then `$D cut FILM [--final]` | draft in half size or the final; the video with sound |
| `$D render FILM --shots 04 --layers line,lamp`, `$D assemble FILM --shots 04` | haze, lines, lamps, edge light, glow, trails changed without a new render |
| `$D study CLIP` | cuts and rhythm of a reference video |

## The film folder

`story.md` beats and decisions · `world.py` how things look, `build()` · `story.py` what moves when, `start(w)` → `pose(t)` ·
`shots.py` looks and cameras · `sound.json` sounds on beats · `assets/` files from outside, sounds in `assets/sfx` and `assets/music`.

Keep them apart: a camera change must not move an arm. `pose(t)` depends only on the second, without randomness or memory of
the frame before, so any frame can be drawn alone and a stopped render goes on.

Read [references/kit.md](references/kit.md) before writing film code: every tool, and traps of current Blender versions. The
starter film teaches the method; do not hand it back as the user's film.

## What other skills make

| Need | Skill |
| --- | --- |
| Models | blender-asset; blender-model-from-sheet (character, creature, object with a sheet); blender-realistic-model; blender-hero-prop; blender-machine; blender-voxel-character |
| A place from a concept image: GLB parts and layout | concept-scene-builder; ground, roads and water you build in `world.py`. Without an image: kit shapes, blender-asset, free-3d-assets |
| Free models, textures, skies | free-3d-assets |
| Clips and motion | free-animations, mixamo, kimodo-motion; blender-mocap-retarget puts them on a rig |
| Sounds, music | free-sounds, sfx-creator; local-music-gen |
| Listening checks, comparing versions | local-audio-review; compare-page |
| Voice-over, optional | video-voiceover (ElevenLabs, costs money: only on the user's word) |

**A skill is missing:** say which one and what it would add, give the command `agentkit sync blender-film` (the whole set) or
`agentkit sync <skill>` (`agentkit` is the CLI of the npm package `agent-manifesto-kit`), and let the user decide. Do not quietly
build a worse version yourself. Until then go on with simple shapes of the kit, named as stand-ins in `story.md` and in the report.

## Hand-over of a model

Send this list with the order; check it on arrival. Read [references/handover.md](references/handover.md) before ordering or loading one.

- Metres, true height, Z up, feet on the ground at Z 0, origin between the feet.
- Facing −Y, Blender's front view. Figures of this kit face **+Y** with their right side at +X, so load with `turn=math.pi`.
- Separate parts, each origin on the real joint, limbs straight; a soft body comes with an armature instead.
- The list of poses the story needs. Each is reached without gaps and without parts passing through each other.
- Under about 60 000 faces, flat colours with one material per colour area.
- With a clean sheet: outline match of at least 95 % in every view, measured by blender-model-from-sheet.

## The steps

Name the step you are in. **Stop** means: show the page or video, say what you find weak, ask one question, wait. If the user
said to go on without asking, choose, note it in `story.md` and continue. For one fault in an existing scene go straight to its step.

1. **Story · stop.** Read [references/story.md](references/story.md). Settle length, shape, who, where, what changes between first and
   last picture; ask only what you cannot choose, in one message. A reference clip: [references/reference-video.md](references/reference-video.md). Write the beats: movement, cameras and sound hang on their names.
2. **Look · stop.** Read [references/look.md](references/look.md). Block one key moment with simple shapes, true sizes and the real
   light, define 2 or 3 different looks, run `looks`. The user picks from pictures.
3. **Characters and place.** Order them by the list above. `poses`: each reads in one second, also as a black shape. `light`: if
   only the lamp itself changes, the figure will look like a sticker.
4. **Storyboard · stop.** Read [references/camera.md](references/camera.md). Real cameras, still figures, `keys` and a `note` per shot,
   then `board`. If two neighbours look alike, the action does not exist for the viewer.
5. **Animatic · stop.** Rough movement of the whole film with first sounds, then `check` and `animatic`. Rhythm is decided here:
   cut what is boring, give each blow a wind-up and a rest.
6. **Movement.** Read [references/motion.md](references/motion.md) for weight, heavy figures and blows. Shot by shot: feet, hips, chest,
   head, hands, then what hangs. After each shot `check`, then `strip` around the hit. Fix every FAIL; fix a WARN or explain it in `story.md`.
7. **Light, effects, sound.** Effects follow the movement by a few frames and never hide the moment that matters. Place the sounds
   (references/story.md), then `board` again: does the eye go to the right place?
8. **Draft, then final · stop.** `render`, `cut`, show the draft. After the OK time three final frames, say how long the film takes,
   then `render --final`, `cut --final`. If `cut` names shots from older code, draw them again. For a shot whose haze,
   lines or lamps are still open, and for slow motion: [references/compositing.md](references/compositing.md).

## When the user says

- "small, like a toy": camera height, something of known size, speed, `fstop` (camera.md).
- "no weight", "like jelly": wind-up, slow start, settling after contact, equal easing everywhere (motion.md).
- "cheap 3D": shadow colour, line width, poses on twos, fewer details (look.md).
- "I don't understand the fight": screen direction, one idea per shot, contact in the middle (camera.md).

## Output

The video, its length, the result of `check`, stand-ins still in the film, credit lines from every `CREDITS.md` under `assets/`,
and what was not checked. You cannot hear: ask the user to listen, also after local-audio-review.
