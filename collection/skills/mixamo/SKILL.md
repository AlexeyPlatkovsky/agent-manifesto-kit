---
name: mixamo
description: Rig a humanoid 3D model and download animations from Mixamo through its web API with the user's token - upload a character, auto-rig it with markers, search the animation library, download FBX clips. Use when a humanoid model needs a skeleton or animations from Mixamo, or the user mentions Mixamo.
---

# Mixamo

## Scope

A humanoid model needs a skeleton, skin weights or animations from Mixamo. Only humanoids: Mixamo's auto-rigger
knows no other body. Not for non-humanoid rigs, hand animation or retargeting between skeletons.

## Prerequisites

- Python 3.9 or later; the script uses only the standard library. Verify with `python3 --version`.
- A Mixamo account (Adobe ID) of the user's own, signed in at [mixamo.com](https://www.mixamo.com/) in their browser.
- The user's Mixamo bearer token, supplied by the user. The agent never signs in, never types credentials and
  never extracts the token from a browser itself. The user copies it from their own signed-in session (the
  `Authorization: Bearer ...` header of a mixamo.com API request in the browser's developer tools) and stores it
  in one of these places; the script uses the first that is set:
  1. `--token-file PATH` on any command;
  2. the `MIXAMO_TOKEN` environment variable, set by the user in their own shell (the token itself);
  3. the `MIXAMO_TOKEN_FILE` environment variable (a path);
  4. `~/.config/mixamo/token`.

  A token file holds the raw token or a line `token=...`; keep it outside every repository and readable only by
  the user (`chmod 600`).
- Verify with `python3 .claude/skills/mixamo/scripts/mixamo.py token` (a local check, no network).
- The skill's resources, installed with it under `.claude/skills/mixamo/` (other tools use their own skills
  directory): `scripts/mixamo.py` and its network-free tests `scripts/test_mixamo.py`.

## Token rules

- The token expires after about a day. The script refuses a token file older than 23 hours (`TOKEN_STALE`), reports
  a missing one as `TOKEN_MISSING` and a 401 as `TOKEN_REJECTED`; a `MIXAMO_TOKEN` value has no known age, so only a
  401 shows it expired. In every one of these cases ask the user to replace the token and stop.
- Never print, `cat`, `grep` or `awk` the token file; never put the token in a command line (do not set
  `MIXAMO_TOKEN=...` yourself), a log, a commit or a reply. The script never prints it, redacts it from response
  text and sends it only to `https://*.mixamo.com`.

## Stop conditions

- No token configured, `TOKEN_STALE`, `TOKEN_REJECTED`: ask the user for a fresh token, stop.
- The model is not humanoid, or the user did not ask for this model to be uploaded: stop and say why.
- A command fails in a way that suggests the unofficial API changed: inspect it with `raw` (below), report what
  changed, and do not guess request bodies against the user's account.

## Mechanism

`scripts/mixamo.py` makes the calls the mixamo.com page makes. The API is unofficial and may change;
`mixamo.py raw <METHOD> <path> [json]` is for looking at an endpoint when a command breaks, and the page's own
script (`https://www.mixamo.com/`, the `js/mixamo.min.*.js` it loads) shows what the page sends.

```text
mixamo.py token                                  is a token configured and fresh
mixamo.py upload <model.fbx>                     -> character id and its bounds
mixamo.py rig <character-id> <markers.json>      auto-rig; fails unless the character ends "ready"
mixamo.py status <character-id>
mixamo.py search <words> [--limit N]             id | name | description
mixamo.py download <character-id> <product-id|name> <out.fbx> [--skin] [--in-place] [--fps 30]
```

### Model for upload

- One mesh, no armature, FBX. A-pose or T-pose, arms away from the body, legs apart, facing the viewer.
- Take off what must not bend with the body (weapon, shield, cloak) and attach it to a bone after rigging.
- Exported from Blender with the default axes the character stands Y up and faces +Z on Mixamo.

### Markers

`markers.json` holds eight points, each `[x, y]`: `chin`, `larm` and `rarm` (wrists), `lelbow`, `relbow`, `lknee`,
`rknee`, `groin`. They are in the uploaded model's own space as `upload` prints its bounds: Y up, X to the
character's left, the units of the file. Measure them on the mesh (in Blender: x is X, y is Z), do not guess from
a picture. Skeleton detail is `--lod`: `""` (default), `ThumbIndexRing`, `ThumbIndex`, `NoFingers`.

### Animations

`download --skin` returns the mesh, skeleton, weights and the clip in one FBX: take one clip this way, the rest
without skin and apply their actions to the same armature. `--in-place` removes travel where the animation offers
it (walks, runs); the script prints whether it applied. Bones are named `mixamorig:<Name>`.

## Outcomes

- Look at the result before relying on it: import into Blender, render frames of every clip, check the mesh
  bends where the joints are and nothing tears.
- Record beside the downloaded files which Mixamo animation each one is (name and product id).

## Invariants

- Uploading sends the user's model to Adobe. Do it only for models the user asked to rig.
- Mixamo's licence allows using characters and animations in a game, royalty free, but not redistributing the
  raw animation files as a library. Check the project's own rules on third-party assets before committing them.
- This is one user's account: no bulk scraping of the library, download what the task needs.
- Follow the project's Git rules; commit downloaded files only when the user asks. Never push.

## Known gaps

- With `--lod ""` a stylised, large-headed character came back with 41 bones (thumb and one finger chain), not the
  65 of the standard skeleton. Whether the page sends something else for the full skeleton is not verified.
- Downloading the bare rigged character without an animation is not implemented; use `download --skin`.

## Output Contract

Emit `Skill: mixamo - output below`, then state:

- character id, rig status and skeleton LOD (bone count if checked);
- every downloaded file with its Mixamo animation name, product id, skin and in-place flags;
- what was checked visually and what was not;
- any token or API problem, with the status code (`TOKEN_MISSING`, `TOKEN_STALE`, `TOKEN_REJECTED`, HTTP code).
