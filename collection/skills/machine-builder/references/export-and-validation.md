# Validation, export and contract

Unwrap, LODs, collision bodies, joining parts and the engine check are in [game-mesh.md](game-mesh.md).

## validate.py

Run headless from the project root: `blender -b assets/units/<id>/<id>.blend --python-exit-code 1 --python .claude/skills/machine-builder/scripts/validate.py -- --spec assets/units/<id>/spec.yaml --out assets/units/<id>/validation.json` (or copy it to `tools/blender/units/validate.py`). It exits 1 when any check fails and on any error (bad spec, unknown bone, missing armature); it deletes the old report first and then always writes one, with `"passed": false` on errors.

Pose values are `[x, y, z]` rotations in degrees, or `{rot: [x, y, z], loc: [x, y, z]}` for translations such as suspension travel. A sweep may carry a base `pose` applied before the swept bone (a turret sweep at full depression). `ground_check_poses` limits the support check to the named poses.

`clips: {walk: {step: 2}}` checks the frames of an action stored in the file: every `step` frames and the last one (default 2; `action` when its name differs). Poses between the test poses are where a thigh meets a cannon, so check the trial gait and later the real clips.

Without PyYAML in Blender's Python pass a `.json` copy: `python -c "import json,sys,yaml; json.dump(yaml.safe_load(open(sys.argv[1], encoding='utf-8')), open(sys.argv[2], 'w'))" spec.yaml spec.json`.

Mark ground-contact parts with the custom property `contact = True`; optional part properties are `density` (default 1.0) and `max_islands` (default 1).

Checks: per test pose, sweep step and clip frame, collisions between parts not on the same or directly connected bones (except `allowed_contacts`), and joint collisions: parts on directly connected bones that touch now and not at rest, such as a hatch pressed into the hull. Pairs that already touch at rest cannot be judged that way; the report lists them as `joint_contacts_at_rest`, so look at those joints at both ends of travel, in a section or a close-up. A posed bone that the rig holds back (limit, IK, driver) is a failure: widen the limit, or for an IK leg pose its IK target bone (`foot_ctrl_L: {loc: [0, 0, 0.4]}`), so that the support check still runs (look that the foot reached the target: only the posed bone is measured); clips check collisions only. In test poses and sweeps also the centre of mass over the support polygon of the contact parts by `min_support_margin_m`, and no non-contact part below the contacts, when the ground check applies; statically, triangles against `budgets.tris_lod0`, extra islands per part, missing `socket_<hardpoint>` objects, meshes not parented to bones and parts in hidden collections. Round parts turning in a bore without clearance report a contact as their facets pass each other: give them clearance or list the pair. A pair in `allowed_contacts` is skipped in every pose, so list only what is meant to touch (on kept mesh pieces the rule in `generated-mesh.md` applies).

`validate.py` runs on the separate, closed source parts: before faces are deleted and parts joined for the game, because mass comes from the volume of the parts. Collision bodies and further LODs stay out of that file: it counts every mesh in it as a part.

## Export

- GLB per LOD (or one GLB with LOD nodes, following the engine's convention): metres, Y-up, applied transforms, armature included, parts as separate meshes parented to bones or joined as in `game-mesh.md`, `export_apply=True`.
- Naming: bones `<region>[_L|_R]`; parts `<location>__<part>[_L|_R]`; sockets `socket_<hardpoint>`; effects `fx_<kind>_<id>`; cameras `cam_<view>`.
- Engine check: import the GLB in the project's engine, place it in a test scene next to an environment scale reference, capture hangar and gameplay views, and compare bone positions by number (`game-mesh.md`).

## contract.json

`assets/units/<id>/contract.json`, generated from the spec and the final file:
- bones: name, parent, rest transform, ROM per axis, joint type;
- parts: name, bone, location tag, function, contact flag, approximate mass;
- sockets: hardpoints (type, size), fx sockets, cameras;
- dimensions, mass, centre of mass at rest, ground contacts;
- LOD files, how they were made and triangle counts; parts separate or joined; collision bodies; paint schemes; the UV channels that carry edge-highlight data, when baked.

Animation tooling reads bones, ROM and contacts. Damage tooling reads location tags, parts and fx sockets. Keep the contract stable: rename only with a migration note.

Update `docs/art/units.md` (status, thumbnail, files).
