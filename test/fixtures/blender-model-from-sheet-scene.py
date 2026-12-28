"""The box creature of blender-model-from-sheet-images.py as Blender files: ... --python FILE -- OUTDIR"""
import math
import os
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
skin = bpy.data.materials.new("Skin")


def box(name, low, high, origin):
    corners = [[low[i] if not c >> i & 1 else high[i] for i in range(3)] for c in range(8)]
    data = bpy.data.meshes.new(name)
    data.from_pydata([[c[i] - origin[i] for i in range(3)] for c in corners], [],
                     [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    data.materials.append(skin)
    ob = bpy.data.objects.new(name, data)
    ob.location = origin
    scene.collection.objects.link(ob)
    return ob


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, name))


box("Body", (-.3, -.2, .6), (.3, .2, 1.4), (0, 0, .6))
head = box("Head", (-.16, -.28, 1.4), (.16, .12, 1.8), (0, 0, 1.4))
for side, sign in (("L", 1), ("R", -1)):
    box(f"Leg.{side}", (min(.04 * sign, .24 * sign), -.12, 0), (max(.04 * sign, .24 * sign), .12, .6), (.14 * sign, 0, .6))
    arm = box(f"Arm.{side}", (min(.3 * sign, .8 * sign), -.08, 1.1), (max(.3 * sign, .8 * sign), .08, 1.26), (.3 * sign, 0, 1.18))
if hasattr(scene.render.image_settings, "media_type"):
    scene.render.image_settings.media_type = "VIDEO"  # a file last used for a film
save("model.blend")
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "model.glb"), export_format="GLB")

# The left arm slides into the body, a pearl disappears in the head, and the head is turned and remodelled.
bpy.data.objects["Arm.L"].location = (.2, .01, 1.18)
box("Pearl", (-.02, -.02, 1.55), (.02, .02, 1.6), (0, 0, 1.55))
save("crossing.blend")
head.rotation_euler.z = math.radians(5)
head.data.vertices[0].co.x -= .01
save("changed.blend")
bpy.data.objects.remove(head)
save("no-head.blend")

# A tooth rooted in its jaw: two shells of one object that pass through each other.
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
jaw, tooth = box("Jaw", (0, 0, 0), (1, 1, .2), (0, 0, 0)), box("Tooth", (.4, .4, .1), (.5, .5, .5), (0, 0, 0))
with bpy.context.temp_override(active_object=jaw, selected_editable_objects=[jaw, tooth]):
    bpy.ops.object.join()
save("own.blend")
