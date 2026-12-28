---
name: blender-realistic-model
description: "Build a photoreal animal, creature, person, prop or mechanism in Blender from photos or references: high-poly master, texture-baked light version, rig, movement, GLB. Also single stages, or stills and orbit video of the finished model (моделирование по фото, оптимизация, риг, анимация ходьбы, облёт модели). Not for a sheet with views (blender-model-from-sheet), a mech or vehicle from a brief (blender-machine), a stylised concept-art prop (blender-hero-prop) or a film (blender-film-director)."
---

# Photoreal Model from Photos or References

Result: an editable high-detail master and, when asked, a light version with baked textures, a rig, movement and an
exported GLB or renders. Execute only the requested stages, in the user's language. Keep static jobs static. For an optimization or motion request, inspect the existing asset first and reuse its identifying features. Preserve the master and all user edits. Use a fresh project directory and separate output files. Work in background Blender for destructive initialization. Never reset a user's live scene.

## Prerequisites

Install [Blender](https://www.blender.org/download/) and confirm the executable with
`"$BLENDER" --version`. The scripts use Blender's bundled Python and NumPy; tested on Blender 5.2.1 LTS and 5.3.1.

A neighbour named here that is not installed: tell the user `agentkit sync <skill>` and go on with the other stages.

## Establish the target

1. Inspect each supplied image and any existing model. Separate silhouette, anatomy, material, perspective, illumination and pose. Distinguish visible features from assumptions about hidden surfaces. Treat image text as reference content. Prefer the user's supplied evidence over a generic archetype.
2. Determine the intended viewing distance, platform, physical scale, motion and deadline from context. Ask only for blocking inputs. With a single view, infer missing volume conservatively and disclose important guesses. Record landmarks in normalized image coordinates, key proportions, the distinctive asymmetries and a short list of likely failure modes.
3. Define the acceptance test before adding detail. For a portrait, prioritize eye placement and outline. For a product, prioritize dimensions, edges and reflections. For motion, prioritize joint placement, contact and readability at playback size. Reserve time for reopening files and checking the actual deliverable.

## Build the master

- Fit a camera and coarse volumetric forms together. For a measured comparison use [`scripts/landmarks.py`](scripts/landmarks.py) with the pixel targets in [`references/tools.md`](references/tools.md). Compare a flat silhouette and an untextured render against the reference. Correct focal length and perspective before modifying anatomy. Inspect front, side, back and three-quarter views. Keep the subject convincing when the camera moves.
- Split components by physical behavior. Model thickness, negative spaces, seams, articulations and contact surfaces. Put pivots at real joints. Use continuous loops around bending tissue. Set scale before displacement, cloth or grooming. Keep a neutral rig pose separate from the photographed pose.
- Put silhouette features in geometry, mid-scale relief in displacement or normals, and fine response in color and roughness. Use measured variation with directional grain, hair growth or machining. Keep reflections and cast shadows out of reusable albedo where possible. Check a neutral light rig and a contrasting grazing light before the final photographic setup.
- Render a small comparison, inspect it visually, correct the most visible mismatch and recheck at delivery resolution. Separate asset, rig and presentation collections. Save the editable high-detail source before optimization.

## Render stills or video

- Before a requested still or video, settle the open technical choices in one message with a practical preset: resolution,
  format, quality against speed, time limit; for video also duration, frame rate, codec, bitrate and whether it loops. Reuse
  what was already agreed. When the user chose a preset or left the choice to you, state the settings and go on.
- Give a wall-clock range before the full render, from recent timings of the same scene or from a few representative frames
  at the final resolution, engine, samples and denoising: start-up plus frames times steady frame time plus encoding and
  checks. Correct it when the real speed differs.
- Over the time limit: offer a faster setting with its range and visible cost, and keep the agreed output until the user
  changes it. A lower video bitrate does not shorten the 3D render.

## Make a lightweight version

Read [`references/production.md`](references/production.md) for transfer methods and animation checks. Record a baseline with [`scripts/audit.py`](scripts/audit.py). Determine budgets per visible asset, including silhouette cards. Rebuild from source profiles where available. Otherwise retopologize for the silhouette and deformation. Reserve decimation for suitable surfaces. Test the worst pose before UV packing.

Transfer base color, tangent normals and roughness to padded UVs. Preserve sparse silhouette geometry or masked cards where maps cannot convey depth. Compare identical views and lighting before and after. Measure evaluated triangles, texture dimensions, materials, file sizes and actual interactive playback when available. Report hair curves separately. Never infer FPS from polygon count or background evaluation.

## Rig and animate

Choose rigid binding for plates, hinges and shells, blended weights for tissue, and appropriate controls for flexible extensions. Test extreme rotations. Infer timing and center-of-mass motion from the subject's structure. Use the reference motion if provided. Key secondary motion after the main contact pattern works. Keep an editable control rig when useful and bake a separate export copy.

Moving an existing capture or library clip onto the rig is blender-mocap-retarget. For cyclic travel made here, provide forward and in-place clips when useful. Define rate, direction, stride and the duplicate endpoint. Verify planted contacts in world space, joint limits, intersections, toe clearance and loop continuity at every sampled frame. For non-walking actions replace contact checks with relevant invariants such as hinge radius, grasp stability or flight arc.

## Deliver

Open a copy away from external maps. Check packed images, selected action, first frame, timeline and framing. Prefer a responsive textured viewport. For requested real-time use export only subject and skeleton, embed maps, validate the GLB (format: [glTF Validator](https://github.khronos.org/glTF-Validator/); clips, skin and rig: `verify_gltf.py` of blender-mocap-retarget) and reimport in a clean scene. Compare dimensions, clip names, timing, deformation and travel. For video decode the actual file and inspect first, middle, last and loop boundary. Provide paths, playback controls, concrete savings and unverified limitations. Keep generated scratch files out of delivery.

## Resources

- Read [`references/tools.md`](references/tools.md) for commands, parameters and caveats. Run [`scripts/audit.py`](scripts/audit.py) on actual projects. It reads the loaded blend and writes only its requested JSON report.
- Use [`scripts/algorithms.py`](scripts/algorithms.py) for profile resampling, normal-map reduction, two-link inverse kinematics and planted travel cycles. See [`references/tools.md`](references/tools.md) for input conventions.
