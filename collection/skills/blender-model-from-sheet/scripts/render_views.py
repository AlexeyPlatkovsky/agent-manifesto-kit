"""Render each spec view orthographically at the reference's pixel scale (transparent background).

  blender -b --factory-startup model.blend --python-exit-code 1 --python render_views.py -- ref_spec.json OUTDIR
          [--scale 2] [--style color|clay|wire] [--hide A,B] [--only A,B] [--angles 35x15,145x15] [--pose]
  blender -b --factory-startup --python-exit-code 1 --python render_views.py -- ref_spec.json OUTDIR --import model.glb

Adds a temporary camera, lights and world; never saves the .blend. The model faces -Y with its left
side on +X, so front = camera on -Y, right = camera on -X, left = +X, back = +Y.
Armatures render in their rest pose unless --pose is given, so a rigged model is compared in the
pose the reference shows. Output: OUTDIR/<view>.png, sized crop * scale.

--style clay replaces all materials with one grey, wire adds the visible triangulation: they show form
and density that colour hides. --only renders the named objects alone, to solve one part.
--angles adds orthographic views at AZIMUTHxELEVATION degrees, framed on the model: 0 is the front,
90 the model's left side, elevation looks down. Output: OUTDIR/angle_<AZIMUTHxELEVATION>.png.
--import renders an exported .glb/.gltf, so the delivered file itself is compared with the sheet.
--engine CYCLES works on machines without a GPU.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("spec")
p.add_argument("outdir")
p.add_argument("--scale", type=float, default=1.0)
p.add_argument("--style", choices=("color", "clay", "wire"), default="color")
p.add_argument("--hide", default="", help="comma-separated object names to exclude from renders")
p.add_argument("--only", default="", help="comma-separated object names to render alone")
p.add_argument("--angles", default="", help="extra views, for example 35x15,145x15,0x90")
p.add_argument("--pose", action="store_true", help="keep armatures in their current animated pose")
p.add_argument("--import", dest="glb", help="render an exported .glb/.gltf instead of the open file")
p.add_argument("--engine", help="render engine; default is EEVEE")
args = p.parse_args(argv)
angles = []
for value in filter(None, args.angles.split(",")):
    try:
        azimuth, elevation = (float(n) for n in value.split("x"))
    except ValueError:
        p.error(f"--angles needs AZIMUTHxELEVATION: {value}")
    angles.append((value, azimuth, elevation))

with open(args.spec) as f:
    spec = json.load(f)
os.makedirs(args.outdir, exist_ok=True)
if args.glb:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args.glb))
    helpers = bpy.data.collections.get("glTF_not_exported")  # bone shapes that the importer adds
    for ob in list(helpers.objects) if helpers else []:
        bpy.data.objects.remove(ob, do_unlink=True)

# camera: (rotation, horizontal world axis, sign of image-right along that axis, side of the camera)
CAMERAS = {
    "front": ((90, 0, 0), "x", 1, -1),
    "back": ((90, 0, 180), "x", -1, 1),
    "right": ((90, 0, -90), "y", -1, -1),
    "left": ((90, 0, 90), "y", 1, 1),
}

scene = bpy.context.scene
render = scene.render
engines = {i.identifier for i in render.bl_rna.properties["engine"].enum_items}
render.engine = args.engine or next(
    e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH") if e in engines)
if render.engine == "CYCLES":
    scene.cycles.samples = 16
render.film_transparent = True
if hasattr(render.image_settings, "media_type"):  # Blender 5: PNG is refused while the file is set to video
    render.image_settings.media_type = "IMAGE"
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGBA"
render.use_compositing = render.use_sequencer = render.use_border = False
render.pixel_aspect_x = render.pixel_aspect_y = 1
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure, scene.view_settings.gamma = 0, 1
render.resolution_percentage = 100


def objects(names, option):
    found = [(n, bpy.data.objects.get(n)) for n in filter(None, names.split(","))]
    for name, ob in found:
        if ob is None:
            raise SystemExit(f"{option}: no object named {name}")
    return [ob for _, ob in found]


for ob in objects(args.hide, "--hide"):
    ob.hide_render = True
if args.only:
    wanted = set(objects(args.only, "--only"))
    for ob in scene.objects:
        if ob.type not in ("ARMATURE", "EMPTY"):
            ob.hide_render = ob not in wanted

if not args.pose:
    for arm in bpy.data.armatures:
        arm.pose_position = "REST"

world = bpy.data.worlds.new("RefViewsWorld")
scene.world = world
if bpy.app.version < (5, 0, 0):  # later versions always use nodes
    world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.16, 0.16, 0.16, 1)


def review_material(wire):
    mat = bpy.data.materials.new("RefReview")
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0.42, 0.43, 0.46, 1)
    shader.inputs["Roughness"].default_value = 0.8
    if wire:
        lines, ink, mix = (tree.nodes.new(f"ShaderNode{n}") for n in ("Wireframe", "Emission", "MixShader"))
        lines.use_pixel_size = True
        lines.inputs["Size"].default_value = 1.5 * args.scale
        ink.inputs["Color"].default_value = (0.01, 0.02, 0.05, 1)
        out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
        tree.links.new(lines.outputs[0], mix.inputs[0])
        tree.links.new(shader.outputs[0], mix.inputs[1])
        tree.links.new(ink.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


if args.style != "color":
    bpy.context.view_layer.material_override = review_material(args.style == "wire")


def sun(name, energy):
    data = bpy.data.lights.new(name, "SUN")
    data.energy = energy
    data.angle = math.radians(8)
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    return ob


key, fill = sun("RefKey", 3.2), sun("RefFill", 0.8)
cam_data = bpy.data.cameras.new("RefCam")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("RefCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

bpy.context.view_layer.update()
corners = [ob.matrix_world @ Vector(c) for ob in scene.objects
           if ob.type in ("MESH", "CURVE", "SURFACE", "FONT", "META") and not ob.hide_render for c in ob.bound_box]
if not corners:
    raise SystemExit("nothing to render: no visible geometry")
reach = max(20.0, 2 * max(c.length for c in corners))  # keeps the camera outside large models
cam_data.clip_start, cam_data.clip_end = reach / 1000, reach * 3


def shoot(name, location, rotation, width_m, size):
    cam.location, cam.rotation_euler = location, rotation
    cam_data.ortho_scale = width_m
    render.resolution_x, render.resolution_y = (round(n * args.scale) for n in size)
    # keep the key light at the camera's upper left for every view
    key.rotation_euler = (math.radians(50), 0, rotation[2] - math.radians(30))
    fill.rotation_euler = (math.radians(70), 0, rotation[2] + math.radians(150))
    render.filepath = os.path.join(os.path.abspath(args.outdir), f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {name} {render.resolution_x}x{render.resolution_y}")


for name, view in spec["views"].items():
    view = {**{k: spec.get(k) for k in ("meters_per_px", "ground_px")}, **view}
    rot, axis, sign, side = CAMERAS[view["camera"]]
    mpp = view["meters_per_px"]
    x0, y0, x1, y1 = view["crop"]
    w, h = x1 - x0, y1 - y0
    lateral = sign * ((x0 + x1) / 2 - view["center_px"]) * mpp
    z = (view["ground_px"] - (y0 + y1) / 2) * mpp
    place = (lateral, side * reach, z) if axis == "x" else (side * reach, lateral, z)
    shoot(name, place, tuple(math.radians(a) for a in rot), max(w, h) * mpp, (w, h))

low = Vector(map(min, zip(*corners)))
high = Vector(map(max, zip(*corners)))
for name, azimuth, elevation in angles:
    rotation = Euler((math.radians(90 - elevation), 0, math.radians(azimuth)))
    direction = rotation.to_matrix() @ Vector((0, 0, 1))
    longest = max((high - low).length, 1e-3) * 1.05
    shoot(f"angle_{name}", (low + high) / 2 + direction * reach, rotation, longest, (800, 800))
