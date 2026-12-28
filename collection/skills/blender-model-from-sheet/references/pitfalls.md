# Known pitfalls

- A flat plate placed on a lofted, curved surface gets swallowed by the bulge. Make pockets,
  flaps and patches follow the surface.
- Colours sampled from the reference are display (sRGB) values, and Blender's Base Color is
  linear: convert before use. Lighting then shifts the rendered value either way, so treat the
  first material colours as a starting point. Judge `colors.py` ratios against the task's
  colour tolerances. Preserve agreed colour management; Standard helps comparisons with the
  sheet (`render_views.py` uses it), while AgX and Filmic change the displayed colours.
- AI-generated turnaround sheets often disagree slightly between views (head height, prop side).
  Match the priority the user set, and report the conflict instead of averaging silently.
- The drafted front view is the widest one. For a quadruped or a vehicle that is the side: correct
  the camera names first. `--check` shows a wrong name as a very low overlap of opposite views.
- A rigged model renders in its animated pose unless the armature is set to rest.
  `render_views.py` does this by default.
- A floor, backdrop or helper object in the `.blend` counts as model. `compare.py` reports a render
  that is cut off at the crop; leave such objects out with `--hide`.
- `mesh_report.py` counts the viewport level of a Subdivision modifier (1 by default), the render uses
  the render level (2 by default). Set both to the same value.
- Blender 5 separates image and video output: `file_format = "PNG"` raises an error in a file saved
  with video output until `image_settings.media_type = "IMAGE"` is set.
- `Mesh.use_auto_smooth` no longer exists. Use `mesh.shade_smooth()` with `mesh.set_sharp_from_angle(angle=...)`,
  or the "Smooth by Angle" modifier (`bpy.ops.object.shade_auto_smooth`).
- `World.use_nodes` and `Material.use_nodes` are deprecated in Blender 5 and leave in 6.0; both are always on.
- Start background runs with `--factory-startup`: add-ons and start-up files of the user change results.
