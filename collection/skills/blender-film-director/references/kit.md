# The film kit: `from filmkit import *`

Metres, seconds, radians. Z is up. A figure faces +Y, +X is its right side. Source: `scripts/blender/filmkit/`, short and commented. Change a tool in the film, not in the skill, unless it is a real error.

## Contents
[Time](#time) · [Bodies](#bodies) · [Shapes](#shapes) · [Look](#look) · [Effects](#effects) · [Shots](#shots) · [Checks](#checks) · [Traps](#traps)

## Time
| Tool | Does |
|---|---|
| `ease(t, a, b)` | 0 → 1, soft at both ends |
| `rush(t, a, b, power)` | 0 → 1, slow start, full speed at the end: falls, blows |
| `mix(t, [(time, value), ...])` | goes from value to value, rests on each. Numbers or points |
| `path(rows)(t)` | one smooth curve through all rows, doesn't rest |
| `late(move, delay, soft)` | the same movement later and softer |
| `swing(move, speed, brake, seconds)` | follows with its own weight, goes too far, comes back. Make it once in `start()` |
| `strike(t, start, hit, rest)` | a blow: 0, slowly to -.35, quickly to 1, back to 0 |
| `giant(h)`, `G` | slowing of a big body, gravity |
| `rnd(...)`, `noise(x, seed)` | always the same "random" value |
| `word(words, "name", otherwise)` | second of a spoken word |

## Bodies
```python
b = Biped("hero", 18, arm=1.2, width=1.3, head=…)      # extra sizes: see SIZES in rig.py, as share of the height
b.attach("forearm.L", box("armour", (1, 1, 2.6), red, center=(0, 0, -1.3)))   # modelled in the space of the joint, limbs hang along -Z
stand, steps = stride(18, (0, 0), heading, 5, begin=1.)  # or write steps by hand: ("L", lift, land, (x, y), turn)
w = Walk(18, stand, steps)                               # w.feet(t), w.pelvis(t), w.turned(t), w.swayed(t), w.landings()
pts = b.pose(w.pelvis(t), w.feet(t), turn=w.turned(t), lean=.05, twist=.2, bow=.1, head=(yaw, nod, tilt), hands=(left, right))
```
`b.hinge("jaw", "head", at, axis="X")` adds a joint for a jaw, a lid, a wing: set `b.turns["jaw"]` before `pose()`. `Foot(p, turn, roll, down, tilt)`: tilt lays a foot on its side for figures that lie or hang.
Joints: `pelvis chest head`, and with `.L` `.R`: `upper_arm forearm hand thigh shin foot`. A hand is `None` or `(point in chest space, point in the scene or None, weight 0..1)`. The hips go down by themselves so that legs never stretch.
Bodies of stones and boxes are stand-ins and simple figures; detailed ones come from a model skill (handover.md). `Skin` for animals and other soft bodies: rigid parts show seams at every bend. Pose the body calmly, arms away from it, then `skin = Skin("beast", b, tail)`, `skin.melt("hide", rough overlapping parts, material, voxel=.3, bumps=function)` makes one mesh of them, `skin.add(obj, at=point)` lets a horn or a plate ride on it. Call `skin.pose()` after the body. 50 000 points cost a hundredth of a second per pose. Hard things (teeth, eyes, claws) stay on `attach`.

The skin mixes turns, not points, so a bent limb keeps its thickness, and a point only listens to the nearest bone and to joints up to two steps away. Two things still need your help: a blade, thumb or spur that stands far off its bone gets a bone of its own (`skin.bone("forearm.R", root, tip)`, before `melt`), or it sticks to the next limb; and `wrists=` in `pose()` says where the fingers point. `folds=1.6` in `melt` writes the hollows between muscles into the attribute "fold", so the material can draw them as lines. To raise fins or scales, keep the array `skin.sets[-1][1]` of that object and add an offset to it before `skin.pose()`.

`Chain("tail", [2, 1.8, 1.5]).pose(t, root, direction, delay, floor=0)`: `root(t)` is the start, `direction(t, i)` where link i points.
`pose(t)` returns `gather(points of all figures, {"door": V((0, 3, 1))})`. Cameras and checks can only use points that are in there. Figures for `Biped` bring their feet and balance with them.
Other bodies (four legs, wings, wheels, tentacles): use `bend()` for each leg, `aim()` for each part, `Foot`-like locked points, and add `"_feet": {"hero.1": (down, point)}` so that the checks see them.

## Shapes
`box boxes tube ball loft rock slab` for parts (`slab` = a plate cut from a drawing: armour, fins, signs), `put(name, bmesh, *mats)` for your own mesh. `house person car lamp_post` have true sizes and are marked with `ref()`, so the size check knows them; mark your own (`ref(obj, "door")`). `load()` and `Clip` for files: handover.md. `show(obj, on)` switches things; do it in `pose(t)` for both cases, never only once.

## Look
`mat(name, "#rrggbb", shade=, light=, glow=, rough=, metal=, bounce=, over=[(mask, colour, shade)])`, masks: `cells` (scales, cracks), `blots` (dirt, camouflage), `bands` (warning stripes), `named("attribute")` (a belly, the tip of a plate), `ink(obj, width=, crease=)` (the shape functions do it already; `line=False` turns it off), `sun(direction it comes from)`, `lamp(name, at, colour, reach, bulb)`, `sky(...)`. Keys of a look: look.md. In `world.py` you may read `LOOK["base"]`.

## Effects
`Dust(name, mat, [(second, place, reach, size, life)], n)`, `Pieces(name, mat, bodies, ground, hide)` with bodies from `burst()` (thrown) or `collapse()` (a block that breaks from its foot; hide the house and show the pieces at the same second). Make them in `start()`, call `.pose(t)` in `pose(t)`. A few hundred pieces are fine. `Dust(..., fine=5)` for smoke close to the lens: four times the faces of the usual 4.
Things that belong to the camera (rain, drops on the lens): give the object that `build()` returns a function `after_camera(t, camera, frame)`. It runs after every `pose(t)` that is drawn, once the camera is in place: `t` is the same second, `camera` the Blender object. With motion blur that is several times per frame, so place things from `t` and never count the calls. `check` and `poses` skip it; set `obj["fx"] = 1`, or `check` may find the thing in the way, and `obj.visible_shadow = False`, or rain throws shadows on the street.
For real physics (a chain, piles that lean on each other) bake Blender's rigid bodies to keyframes in `build()`: 3 000 boxes over 120 frames took half a minute on an M5 Pro.

## Shots
`Film(looks, look, fps, size, on, line, blur)` and `Shot(name, seconds, cam, kind, story, speed, stop, ones, on, flash, rays, shake, hand, keys, subject, cross, fstop, note)`. Everything is explained in the text of the class in `shots.py`. `story=None` goes on where the last shot ended. `cam` is `rail([...])` or your own `function(u, P)` that returns `Cam(pos, look, lens, roll)`; `P("hero.head")` is a point at this moment.

## Checks
| Name | FAIL or WARN when |
|---|---|
| camera | turns or jerks more than its kind allows, or stands inside something |
| subject | hidden or outside the picture for more than a third of the shot |
| size | a hero over 5 m and nothing of known size in the picture |
| depth | nothing near, or nothing far |
| line | the two sides swap places at a cut |
| feet | a planted foot slides, or goes into the ground (`GROUND` in story.py: a height, or a function of x, y for hills, stairs and water) |
| reach, jump, balance, weight | limb too short, a point jumps, weight outside the feet, steps too quick for the height |
| contact | the blow stops in the air, goes too deep, or touches before its beat |

Only figures in `HEIGHTS` are measured. Details: `FILM/out/motion.json`.

## Traps
Tested with Blender 5.2.1 and 5.3.1 (check, board, animatic). Most tutorials on the web are older.
- Inputs of a Geometry Nodes modifier moved in 5.3: use `set_input(mod, "Name", value)` from look.py.
- The compositor of a scene is `scene.compositing_node_group`. Only `assemble` uses it (compositing.md); grain, halation, vignette and speed lines are added afterwards in `director.py`, so they cost no new render.
- Don't use `bpy.ops` in `pose(t)`; set `matrix_world`, `location`, `rotation_euler`. No keyframes are needed.
- Objects with a scale that isn't 1 get wrong line widths. Build shapes in their real size.
- Fine stripes in a shadow on a flat wall: the mesh is shaded smooth. Use flat shading for machine parts (`loft` does it from `power=3.5` up).
- Two faces in the same plane flicker. Keep 2 cm between them, more when the camera is far away.
- A hero-size mesh under 60 000 faces keeps a frame below one second.
- `$D open FILM --at 3.2` saves a .blend for the user to walk around in. Changes made there don't come back into the code.
- A crash message `Blender stopped:` shows the Python error of the film files; the last line is the cause.
- Speed for planning: the starter film (250 frames, 1920x1080, two workers, M5 Pro) took 1.5 minutes, 0.36 s per frame. Always time your own scene.
