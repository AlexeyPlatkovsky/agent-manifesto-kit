# Validation, export and contract

## validate.py

Run headless from the project root: `blender -b assets/units/<id>/<id>.blend --python-exit-code 1 --python .claude/skills/machine-builder/scripts/validate.py -- --spec assets/units/<id>/spec.yaml --out assets/units/<id>/validation.json` (or copy it to `tools/blender/units/validate.py`). It exits 1 when any check fails and on any error (bad spec, unknown bone, missing armature); it deletes the old report first and then always writes one, with `"passed": false` on errors.

Pose values are `[x, y, z]` rotations in degrees, or `{rot: [x, y, z], loc: [x, y, z]}` for translations such as suspension travel. A sweep may carry a base `pose` applied before the swept bone (a turret sweep at full depression). `ground_check_poses` limits the support check to the named poses.

Mark ground-contact parts with the custom property `contact = True`; optional part properties are `density` (default 1.0) and `max_islands` (default 1).

Checks: per test pose and sweep step, collisions between parts not on the same or directly connected bones (except `allowed_contacts`), the centre of mass over the support polygon of the contact parts by `min_support_margin_m`, and no non-contact part below the contacts, when the ground check applies; statically, triangles against `budgets.tris_lod0`, extra islands per part, missing `socket_<hardpoint>` objects and meshes not parented to bones.

## Export

- GLB per LOD (or one GLB with LOD nodes, following the engine's convention): metres, Y-up, applied transforms, armature included, parts as separate meshes parented to bones, `export_apply=True`.
- Naming: bones `<region>[_L|_R]`; parts `<location>__<part>[_L|_R]`; sockets `socket_<hardpoint>`; effects `fx_<kind>_<id>`; cameras `cam_<view>`.
- Engine check: import the GLB in the project's engine, place it in a test scene next to an environment scale reference, capture hangar and gameplay views.

## contract.json

`assets/units/<id>/contract.json`, generated from the spec and the final file:
- bones: name, parent, rest transform, ROM per axis, joint type;
- parts: name, bone, location tag, function, contact flag, approximate mass;
- sockets: hardpoints (type, size), fx sockets, cameras;
- dimensions, mass, centre of mass at rest, ground contacts;
- LOD files and triangle counts; paint schemes; the UV channels that carry edge-highlight data, when baked.

Animation tooling reads bones, ROM and contacts. Damage tooling reads location tags, parts and fx sockets. Keep the contract stable: rename only with a migration note.

Update `docs/art/units.md` (status, thumbnail, files).
