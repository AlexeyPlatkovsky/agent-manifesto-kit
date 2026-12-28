---
name: kimodo-motion
description: "Generate humanoid animation clips locally with NVIDIA Kimodo (kimodo.cpp) from a text prompt, optionally starting and ending in given poses, check them by numbers and frame sheets, and optionally bake them onto a Mixamo-named Blender rig. Use when no library has the clip: a draw, a gesture, a transition between two poses. Not for ready-made clips (free-animations, mixamo), moving existing clips onto a rig (blender-mocap-retarget) or finger animation."
---

# Kimodo Motion

Takes on Kimodo's SOMA30 skeleton, several seeds per prompt, with optional start and end key poses from a rig's own
clips, so that a take joins its neighbours without a cut. Out of scope: fingers and props (Kimodo has neither), keys in
the middle of a clip (the patch reads them, `generate` sets only the ends), root paths, loops, engine integration.

## Prerequisites

- [kimodo.cpp](https://github.com/localai-org/kimodo.cpp) at `ed8a931` with this skill's patch, about 9.3 GB of models,
  and `KIMODO_ROOT` set to the checkout. Read [references/setup.md](references/setup.md) before the first generation on
  a machine: build, download, licences, variables.
- [Python 3.10+](https://www.python.org/downloads/), standard library; `sheet` needs Pillow.
- Blender 4.x or 5.x (`BLENDER` = its executable) for steps 2 and 6 only. Without it take the prompt alone, judge by the
  sheets and `stats` (step 4 measures key poses, so it falls away), and deliver the motion folder, with a skeleton GLB
  when `KIMODO_EXPORT_GLB` is set; an engine can retarget that. Say that key poses and the bake were left out.

## Inputs

Prompt, length `F` in frames (30 fps, at most 300), seeds (3-4), output folder. For key poses: the rig `.blend` (one
armature, Mixamo names with prefix `mixamorig:` unless `--prefix` says otherwise, facing -Y) and the clips whose poses
start and end the take (action-only `.blend` files, with a frame).

## Procedure

`K=<this skill>/scripts/kimodo_motion.py`; commands run from the consumer project.

1. Spec before generating: the prompt (one short sentence of what the body does; wording about the end state made
   takes start in it), `F`, seeds, start and end poses, acceptance (the gates below, the content a reviewer must see).
2. Key poses: `python3 $K keypose --rig RIG.blend start=IDLE.blend end=HOLD.blend --out POSES.json [--prefix P]`. It
   inverts the bake's bone map and fails above 3 deg on any mapped bone's direction. It moves the root so that the lower
   toe stands at Kimodo's toe height (`--toe-y`, 0.015 m). Regenerate the poses whenever a source clip is re-baked.
3. Generate: `python3 $K generate --prompt "..." --frames F --seeds 1,2,3,4 --start POSES.json:start --end
   POSES.json:end --out DIR --name k1`. Defaults:
   - each key is held 3 frames (`--hold`): a single key let the take leave a still pose at full speed;
   - hands and feet keep their turn (`--no-effectors` turns it off): positions alone left the hands 24-39 deg off;
   - the model's residual on its keys (about 19 mm mean, up to about 5 cm at finger ends) is eased out over 0.3 s
     (`--post`) as an offset, not a blend toward the static key (that moved joints 14-20 cm mid-motion). The
     model's own take stays in `raw/`.
4. Numeric gates, per keyed take, in `keypose_error.json`:
   - the model's own take: mean joint error at most 30 mm on every key frame (`check DIR/k1_s1 --model` re-runs it);
   - after post: at most 5 mm on any joint (`check DIR/k1_s1` re-runs it);
   - known-bad: the same prompt and `F` without `--start/--end` (`--name k1n --seeds 1`) must FAIL
     `check DIR/k1n_s1 --model --constraints DIR/k1_s1/constraints.json` (measured: 79-289 mm). If it passes, the
     gate is broken: stop.
5. Sheets for a fresh-context reviewer or the user, not for the agent that generated the takes:
   - phases: `sheet DIR/k1_s* DIR/k1_s1/raw DIR/k1n_s1 --keys DIR/k1_s1/constraints.json --out phases.png`;
   - every frame of both junctions: `--span 0:10` and `--span F-11:F-1` (75 frames: `64:74`).
   Ask for: start and end on the grey keys, pops where a hold releases, and whether the motion reads as the prompt.
   Drop takes that do something else (a seed that does the end action first keeps doing it). Take at most two
   rounds of new seeds or prompts; after that, ask the user. Mark the chosen take in `provenance.json` (`used_as`).
6. Bake the chosen take onto a Mixamo-named rig: `"$BLENDER" -b RIG.blend --factory-startup --python-exit-code 1 --python
   <this skill>/scripts/kimodo_retarget.py -- retarget --clip NAME=DIR/k1_s3 --out CLIPS.glb --report report.json
   [--prefix P]`. Every mapped bone's world turn is copied and only the hips move. Above 3 deg on any bone's
   direction it writes the report and no GLB. `stats` gives the right hand's closest approach to the hip, for draw or
   reach clips. A rig with other names or proportions, foot contacts and the check of the finished character are work
   for the skill `blender-mocap-retarget`; if it is not installed, report them as open.

## Boundaries

- `generate` refuses existing folders. Keep `provenance.json` (seed, command, keys) for AI-content disclosure. Models,
  licences and machine paths stay outside the skill.
- Where a hold releases, the residual offset can add a one-frame step of about 2 cm. Measure the largest per-frame
  joint step in the junction strips against `raw/` and report it.
- `keypose` or the bake fails its direction gate or reports missing bones: the rig's names, prefix or rest differ from
  the map. Do not loosen the 3 deg tolerance.
- The known-bad passes, every take fails the model gate, or all takes are rejected after two rounds: stop and show the
  user the numbers and sheets.

## Output

Per take: model error mean and max (mm), error after post, how far post moved joints, hold-release step against `raw/`
(mm per frame), verdict on the content, use. Then the poses file, the take folders, the known-bad result, the sheets,
who reviewed them, the bake report (worst direction per clip), and which steps were left out and why.
