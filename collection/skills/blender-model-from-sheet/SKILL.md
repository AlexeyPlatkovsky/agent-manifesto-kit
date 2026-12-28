---
name: blender-model-from-sheet
description: "Build or revise a 3D object, character or creature in Blender from a sheet with views (turnaround, front/side/back): traced first, accepted by measured outline overlap, parts and pivots ready to animate. Not for: photoreal subjects from photos (blender-realistic-model), one hero prop from concept art (blender-hero-prop), mechs and vehicles (blender-machine), voxel style (blender-voxel-character), moving clips onto a rig (blender-mocap-retarget)."
---

# Model from Sheet

Result: an editable `.blend`, the script that builds it, and numbers that prove it matches the sheet. The sheet is
authoritative except for deviations the user asked for.

## Acceptance Rule

**Every view of a clean orthographic sheet reaches at least 95 % outline overlap (IoU), measured by `compare.py`, never
judged by eye.** A creature once approved by eye measured 79 %. Exit code 0 at the default limit is the pass; exit
code and number per view go into the report.

- `measure_ref.py --check` tells before modelling whether the sheet is clean: front against mirrored back and left
  against right give the highest overlap that any model can reach; it also lists loose pieces and heights that disagree.
- Not clean (perspective, views that disagree, an outline that does not close, too few pixels): correct crop, centre,
  mask or camera names first. What remains goes into that view as
  `"sheet_limit": {"iou": 0.91, "reason": "arms drawn in another pose"}`. `compare.py` then exits 3, "limited": report
  the reached number and the reason. It is not a pass, and the limit is never lowered silently.
- `--min-iou 0.85` is a working limit during blockout; `accepted` in `compare.json` stays false below 0.95.
- The outline says nothing about what lies inside it, and a wrong hand hardly moves the number. Faces, hands and inner
  lines need magnified side-by-side checks (`zoom.py --trace`).

## Prerequisites

- [Blender](https://www.blender.org/download/), checked with 5.2.1 LTS and 5.3.1. Keep its path in the project's instructions.
- System Python 3 with `python3 -m pip install Pillow numpy`. Blender's own Python has no Pillow: run image
  scripts outside it (Pillow 10.1 or later).

## Geometry Style

Default: low-poly. Every triangle earns its place on the silhouette or a visible plane: flat shading, 6-8 sided cylinders,
curves of 4-8 segments where the silhouette needs them, no subdivision, dense bevels or noise standing in for form.

The task can change it, and films, hero models and close-ups do: denser loops or subdivision, smooth shading with marked
sharp edges, bevels that catch light. Record the choice at the top of the spec, for example
`"geometry": {"style": "smooth", "triangles": 150000, "why": "film close-ups"}`, and name it in the report. A limit in
the order wins: blender-film-director asks for under 60 000 faces. The outline rule is the same for every style.

## Tools

In `scripts/`. Every script explains its options in its header.

| Script | Purpose |
| --- | --- |
| `measure_ref.py` | Draft `ref_spec.json` from a sheet or one image per view; `--check` the sheet; `--profile` a view in metres |
| `trace.py` | Landmarks, joints and inner lines to pictures and 3D positions in `trace.json`; palette |
| `render_views.py` | Blender: spec views at sheet scale; `--style clay\|wire`, `--only`, `--angles`, `--import model.glb` |
| `compare.py` | The gate: IoU per view, worst height band, a shifted centre line, overlay sheet, `--previous` |
| `edges.py` | Row by row, how many mm each edge and inner gap is off |
| `zoom.py` | Magnified sheet and render side by side; `--trace` draws the recorded lines on both |
| `colors.py` | Colour ratios between sheet and render |
| `mesh_report.py` | Blender: mesh health; `--crossings` of parts; `--origins` against joints; `--baseline` protects approved parts; `--import` |
| `diff_renders.py`, `contact_sheet.py` | Two render folders pixel by pixel; tile frames |

`refspec.py` documents the spec; `crossing.py` is the maths of `--crossings`.

```sh
blender -b --factory-startup model.blend --python-exit-code 1 --python <skill>/scripts/render_views.py -- ref_spec.json out --scale 2
python3 <skill>/scripts/compare.py ref_spec.json out
```

## Procedure

1. **Spec.** Fix height, priority view, geometry style, deviations, delivery and the parts that will be animated. Draft the
   spec, correct view names and centres against the sheet, run `--check`. Look at every image at full size.
2. **Trace before modelling.** Read [references/tracing.md](references/tracing.md). Record joints, landmarks and the inner
   lines that carry identity in every view; `trace.py` must exit 0, and its pictures must sit on the drawing.
3. **Whole-figure blockout.** All parts as simple volumes at the traced joints, right in width, depth, lean and contact.
   Render clay, run `compare.py`, correct the worst band first with `edges.py`. No detail before the figure is right as a
   whole: a good part on a wrong figure is lost work.
4. **Parts one by one.** Read [references/parts-and-surface.md](references/parts-and-surface.md). Build one good member of a pair, solve
   its own symmetry in its local space, then mirror it across the body; keep intended asymmetry. For heads, bodies and other soft
   forms read [references/organic-forms.md](references/organic-forms.md), for joints, hands, feet and necks
   [references/body-and-deformation.md](references/body-and-deformation.md), for heads and hair
   [references/head-and-hair.md](references/head-and-hair.md).
5. **Protect what is approved.** Save `mesh_report.py --json approved.json`; after each later change run
   `--baseline approved.json --protect Head,Hair`.
6. **Assemble.** `mesh_report.py --crossings` must exit 0; intended joints go into `--allow`. Repeat `compare.py --previous`:
   a better part can worsen the outline.
7. **Inside the outline.** `zoom.py --trace` for face, hands, feet and each traced line; `--angles` for three-quarter and top views;
   a close-up of every junction between parts.
8. **Surface**, then all gates again on the final file. Read [references/pitfalls.md](references/pitfalls.md) before materials and
   whenever a check surprises you.
9. **Hand over.** Read [references/handoff.md](references/handoff.md): metres, facing -Y, ground at Z 0, named parts, pivots at the traced
   joints, list of poses, outline per view. Render and report an export itself with `--import`.

## Working Rules

- Build with a saved Python script (`blender -b --python build.py -- --set NAME=VALUE`), no unrecorded manual edits. A
  `.blend` the user edited by hand is authoritative: build into a new file and reconcile.
- Anything that moves or can be removed is its own object, named for its role, with its origin at the joint.
- Keep the project's units, axes and origins when it has them.
- When the `blender-asset` skill is installed next to this one, `../blender-asset/workflows/asset.yml` sets effort, review and
  the number of repairs. Without it: a small fix gets one round of repair after the first complete build, normal work two, strict
  fidelity three, and strict work also a reviewer who sees only sheet, renders and criteria. Then report what is left.
  Corrections measured with `compare.py` and `edges.py` are not repair rounds: go on until the gate passes, and stop when two in
  a row gain nothing.
- A missing sheet, or views in conflict without a priority, block only the affected part. Say what is missing and go on.

## Output

Paths of `.blend`, build script, spec and exports; IoU per view with exit code, limits and reasons; crossings, origins and
protected parts; crops of face, hands and inner lines; geometry style and triangles; deviations; checks not run, marked
`not_tested`. When a workflow waits for this result, start with `Skill: blender-model-from-sheet - output below`.
