---
name: mixamo
description: "Rig a humanoid 3D model and download animations from Mixamo through its web API with the user's own token: upload, auto-rig with markers, search, FBX clips. Use when a humanoid needs a skeleton or Mixamo clips, or the user mentions Mixamo. Not for comparing free clip sources (free-animations), generating motion from text (kimodo-motion), moving clips onto an existing rig (blender-mocap-retarget) or building the model (blender-asset)."
---

# Mixamo

A skeleton with skin weights for a humanoid model, and FBX clips from Mixamo's library. Mixamo's auto-rigger knows
no other body than a humanoid one.

## Prerequisites

- Python 3.9 or later, standard library only. `M=<this skill>/scripts/mixamo.py`; its network-free tests are
  `scripts/test_mixamo.py`.
- Blender is not required. Any program that exports FBX prepares the model, and clips go into an engine directly.
- A Mixamo account (Adobe ID) of the user's own. The agent never signs in and never takes the token out of a browser:
  the user copies it from their signed-in session (the `Authorization: Bearer ...` header of a mixamo.com API request
  in the browser's developer tools) into one of these places; the script uses the first that is set:
  1. `--token-file PATH` on any command;
  2. the `MIXAMO_TOKEN` environment variable, set by the user in their own shell (the token itself);
  3. the `MIXAMO_TOKEN_FILE` environment variable (a path);
  4. `~/.config/mixamo/token`.

  A token file holds the raw token or a line `token=...`; it stays outside every repository, `chmod 600`.

## Token rules

- It lives about a day. `token` checks it locally (a file older than 23 hours is `TOKEN_STALE`), `check` asks Mixamo.
- On `TOKEN_MISSING`, `TOKEN_STALE` or `TOKEN_REJECTED` tell the user which file or variable to renew and stop the
  Mixamo calls; go on with work that does not need them. `NETWORK_ERROR`, HTTP 403 and 429 say nothing about the token.
- Never print, `cat` or `grep` the token file, and never put the token in a command line, a log, a commit or a chat.
  The script sends it only to `https://*.mixamo.com`, not to redirect targets, and hides it and the query of signed
  download links in its output.

## Commands

```text
python3 $M token | check                          local check | one request to Mixamo
python3 $M upload MODEL.fbx                       -> character id and its bounds
python3 $M rig CHARACTER MARKERS.json [--lod L]   auto-rig; fails unless the character ends "ready"
python3 $M status CHARACTER
python3 $M search WORDS [--limit N] [--character] id | name | description
python3 $M download CHARACTER PRODUCT OUT.fbx [--skin] [--in-place] [--fps 30]
```

The API is unofficial: these are the calls that the mixamo.com page makes. When a command breaks, look at the endpoint
with `raw METHOD PATH [json]` and at the page's own script (`js/mixamo.min.*.js`), report what changed, and do not try
guessed request bodies on the user's account.

### Model and markers

- Upload one mesh without armature, FBX, in A-pose or T-pose, arms away from the body, legs apart, facing the viewer.
  Take off what must not bend with the body (weapon, shield, cloak) and attach it to a bone after rigging.
- `MARKERS.json` holds eight points `[x, y]`: `chin`, `larm` and `rarm` (wrists), `lelbow`, `relbow`, `lknee`, `rknee`,
  `groin`, in the space of the bounds that `upload` prints: Y up, X to the character's left, the units of the file.
  Measure them on the mesh, not on a picture. A Blender export with default axes stands Y up and faces +Z there
  (Blender's x is X, its z is Y).
- `--lod`: `""` 65 joints (default), `ThumbIndexRing` 49, `ThumbIndex` 41, `NoFingers` 25. Count the bones you get: one
  large-headed character came back with 41 although `""` was sent.

### Clips

- Look first in the clip folder that the project or the user already has: `grep -rl "<product id>" DIR --include="*.json"`.
  The same motion with another `in_place`, `fps` or `skin` is a different clip.
- Search in English, with synonyms. Different motions share a name, so take the id; `download` refuses a name that is
  not exact or not unique.
- Export one clip after the other: a character has one job queue. After a failure look at `status` before repeating.
- A new character: one clip with `--skin` (mesh, skeleton, weights), the rest without. There is no command for the
  rigged character without a clip.
- A character that already has its own skeleton: download without skin for a stock donor (`search --character "X Bot"`
  gives its id), then move the clips with the skill `blender-mocap-retarget`. Without that skill or without Blender use
  the engine's humanoid retargeting (Unity Humanoid, Unreal IK Retargeter, Godot humanoid bone map) and say so.
- `--in-place` removes travel where the animation offers it; the output says whether it applied.
- Bones are named `mixamorig:<Name>`. The script writes `OUT.fbx.json` with name, product id, settings and sha256.

## Checks

Play every clip on the character, in Blender or in the engine: joints bend where they should, nothing tears, feet and
hands hold, the loop closes. With neither at hand deliver the files and report the motion as not looked at.

## Boundaries

- `upload` sends the model to Adobe: only models that the user asked to rig.
- [Adobe's terms](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html): characters and animations are free in
  personal and commercial products, games included. The raw files are not to be passed on, not even for free (asset
  packs, templates, public repositories), and not to be used for training models
  ([community FAQ](https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400)).
- It is one user's account: download what the task needs, not the library.

## Output

Character id, rig status, LOD and bone count; every file with animation name, product id, skin and in-place; what was
looked at in motion and what was not; the code of any token or API problem.
