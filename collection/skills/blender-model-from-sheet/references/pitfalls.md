# Known pitfalls

- A flat plate placed on a lofted, curved surface gets swallowed by the bulge. Make pockets,
  flaps and patches follow the surface.
- Colours sampled from the reference are display (sRGB) values, and Blender's Base Color is
  linear: convert before use. Lighting then shifts the rendered value either way, so treat the
  first material colours as a starting point. Judge `colors.py` ratios against the task's
  colour tolerances within the reserved stage. Preserve agreed colour management; Standard
  can help untonemapped comparisons, while Filmic/AgX changes the displayed colour response.
- AI-generated turnaround sheets often disagree slightly between views (head height, prop side).
  Match the priority the user set, and report the conflict instead of averaging silently.
- A rigged model renders in its animated pose unless the armature is set to rest.
  `render_views.py` does this by default.
