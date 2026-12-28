# Known pitfalls

- Blender 5.x stores animation in layered actions. F-curves live under
  `action.layers[].strips[].channelbags[].fcurves`; `action.fcurves` no longer lists them.
- Mixamo FBX armatures import with object scale 0.01, and a walk's feet can sit above the rest
  pose (about 1.4 cm in Mixamo's Walking). Subtract that offset before scaling, or feet float.
- Exported clip time counts from scene frame 0, so an action that starts at frame 1 arrives
  offset by one frame. Put each action on its own NLA track, named after the clip, with the
  strip at frame 0, and export in `NLA_TRACKS` mode. Confirm the first key is at time 0 with
  `verify_gltf.py` or `godot_verify.py`. In the sessions this came from, `ACTIVE_ACTIONS` named
  the clip "Animation" and `ACTIONS` also exported stray source actions.
- For a loop whose last frame repeats the first plus one stride, set the scene range to exclude
  the repeated frame, so playback does not stutter.
- Overlap tests between adjacent regions of one mesh report shared edges. Pair regions that
  should never touch.
- Before narrowing a failing check (fewer regions, excluded pairs), render the flagged frame
  and name the cause: real body contact (legs brushing) justifies the exclusion, shared edges
  are re-paired as above, anything else is a defect. A metric that flags every frame is fixed,
  or dropped with the coordinator's approval and recorded `not_tested`; never kept and ignored.
- Clips are rest-relative: a rig whose bone rolls differ from the source rig bends limbs the
  wrong way. Keep the character's joint positions but copy the source rig's rolls, or retarget
  the roll difference explicitly.
- One long triangle spanning two bones (jaw to neck) shears when they rotate apart, and a layer
  on it dips under the skin. Add a ring at the transition; weight tweaks alone do not clear it.
- Extreme poses press body parts together: an aiming upper arm opens a garment's armhole onto
  the torso, and no weight, offset or binding keeps it closed. Line the covered skin with a thin
  closed sheet of the garment's cloth, skinned with the skin's own weights, and judge it by
  visible skin pixels (rays into the posed scene) in the worst clips, not by triangle crossings.
  A ring or liner is added geometry: rest-pose renders must stay within the appearance tolerance.
- Stylised proportions limit what clips can do. Measure reach (shoulder joint to palm against the
  distance to each grip point) before promising a two-handed hold from a source clip; short arms
  cannot reach a shouldered aim. If reach falls short, report the hold as blocked with the
  measured gap and options (grip point, prop scale, clip edit); never stretch the character.
  Check a held prop in the static pose too, not only in motion.
