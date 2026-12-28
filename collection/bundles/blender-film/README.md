# Blender Film

Film a 3D story in Blender: story, storyboard, camera, animatic, editing and rhythm in `blender-film-director`, and the
skills it hands the other work to: models, motion, sound, music and comparison pages.

```bash
agentkit sync blender-film --provider claude,codex
```

Then ask: "Use blender-film-director to make a one-minute film about ...".

## Contents

| Step | Skill |
| --- | --- |
| Story, storyboard, camera, animatic, edit, final render and mix | `blender-film-director` |
| Choosing how to build a model | `blender-asset` |
| Characters, creatures and objects from a sheet with views | `blender-model-from-sheet` |
| Photoreal subjects from photos | `blender-realistic-model` |
| One prop to the highest fidelity | `blender-hero-prop` |
| Mechs, vehicles, aircraft | `blender-machine` |
| Voxel-styled characters | `blender-voxel-character` |
| Whole environments | `concept-scene-builder` |
| Moving clips onto a rig, with checks | `blender-mocap-retarget` |
| Clips: free, from Mixamo, generated | `free-animations`, `mixamo`, `kimodo-motion` |
| Free textures, skies, models, people | `free-3d-assets` |
| Sounds: recorded, made | `free-sounds`, `sfx-creator` |
| Music, and checks without listening | `local-music-gen`, `local-audio-review` |
| Versions side by side | `compare-page` |
| Independent look at renders | `visual-reviewer` agent |

The director states what it expects from a model (metres, facing, ground, separate parts with joints, poses, measured
outline match) and stops with the install command when a skill it needs is missing.

Voice-over is not included, because it costs money: see `RECOMMENDS.md`.

## Requirements

[Blender](https://www.blender.org/download/), [Python 3](https://www.python.org/downloads/) and
[FFmpeg](https://ffmpeg.org/download.html). Music generation needs an Apple-silicon Mac. Each skill lists its own needs.
