# Models, clips and other files in a film

What to order from a model skill, how to load it, and how to move it. Every file goes to `assets/`, its author and licence into a
`CREDITS.md` there on the same day; free-3d-assets, free-animations and free-sounds write that list themselves with
`--out FILM/assets/<folder>`. If the licence isn't clear, don't use the file.

## The order

| Say | Because |
|---|---|
| true height in metres, Z up, facing −Y, feet at Z 0, origin between the feet | the checks compare with doors, cars and gravity |
| one object per moving part, named by role (`forearm.L`), origin on the joint | a part turns around its origin; a wrong pivot looks like a dislocated arm |
| limbs hang straight down in the rest pose (a skinned body: A- or T-pose), transforms applied | a scale that isn't 1 gives wrong ink widths |
| overlap at the joints, enough for the poses on the list | gaps show as soon as a limb bends |
| the poses with one line each: "winds up: right fist behind the head" | what isn't on the list will not work on the day |
| flat colours, one material per colour area | `recolor` finds them by name; a photo texture breaks the drawn look |
| under about 60 000 faces | above that the lines get noisy and a frame slow |
| the comparison with the sheet: 95 % or more in every view | below that it is another character; ask for the numbers and the overlay picture |

Check on arrival, before any movement: `load` it, `poses` for the whole list, one `still` beside a person or a door.

## Loading
```python
import bpy, math
hero = load("assets/robot.glb", height=18, turn=math.pi, recolor={"body": mat("red", "#b8352c")}, char="hero")   # glb gltf fbx obj blend
```
- Returns the root: feet at 0, 0, 0, scaled to `height`. Without `height` the size of the file stays. Move the root, not the parts.
- The root stands in the middle of the bounding box. A long tail or barrel shifts it; turn such a model around a joint instead.
- In `cel` and `clay` every material without an image turns into a flat tone of the look; in `soft`, and with an image, the material of the file stays. Such a material has no haze and no impact frame: replace it with `recolor` where that shows.

## Moving separate parts
Two legs and two arms: hang the parts on a `Biped` whose lengths are read from the origins of the model, as shares of its height.
```python
H = 4.; b = Biped("hero", H, hips=2.0/H, thigh=.98/H, shin=.84/H, ankle=.18/H, hip_w=.25/H, waist=.4/H, chest=.8/H, neck=.12/H,
                  shoulder_w=.62/H, upper_arm=.7/H, forearm=.62/H)
for joint in ("pelvis", "chest", "head", "upper_arm.L", ...):                         # .L and .R of upper_arm forearm hand thigh shin foot
    part = bpy.data.objects[joint]; part.parent = None; part.matrix_basis = R(math.pi, "Z"); b.attach(joint, part)   # from facing -Y to +Y
```
Anything else (turret, door, wheel): set `rotation_euler` of the part in `pose(t)`; its origin is the joint.

## Clips on a skeleton
```python
walk = Clip(hero, "walk", speed=.6 / giant(18))                     # a motion clip as a function of time
pts = walk.pose(t, "hero"); hero.location = (0, 1.8 * t, 0)          # the film moves the root, the clip moves the limbs
```
- The clip must already fit this skeleton; if not, blender-mocap-retarget comes first.
- Root speed = length of one step / its time. For feet that must not slide at all use `Walk`.
- A human clip on a giant is only a sketch: slow it down, add your own wind-up and settling.
- `check` measures planted feet only for figures that report `"_feet"`: a `Biped`, or your own points (kit.md).

## An environment
From concept-scene-builder order only the parts, each as a GLB from Blender, and the layout JSON. Load the parts in `build()`, and keep
the film's own `sun`, `sky` and haze: they carry the look. Its terrain, roads, water and grass are Godot or Three.js code that Blender
cannot load: build them in `world.py`. Mark doors, cars and lamp posts with `ref(obj, "door")`, so the size check knows them.
