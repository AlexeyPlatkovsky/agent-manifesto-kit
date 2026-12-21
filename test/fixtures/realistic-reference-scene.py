"""Scene for the realistic-reference-blender audit and landmark tests: a camera, markers and a walking rig."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

out = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.frame_start, scene.frame_end = 1, 11


def add(name, data=None, location=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    ob.location = location
    scene.collection.objects.link(ob)
    return ob


# The camera sits at z=10 and looks down -Z, so smaller z is farther in front of it.
camera = bpy.data.cameras.new("Reference")
camera.clip_start, camera.clip_end = .1, 100
scene.camera = add("Reference", camera, (0, 0, 10))
add("front", location=(0, 0, 0))
add("behind", location=(0, 0, 20))
add("too far", location=(0, 0, -500))
add("off frame", location=(100, 0, 0))

mesh = bpy.data.meshes.new("Tri")
mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
asset = bpy.data.collections.new("Asset")
scene.collection.children.link(asset)
asset.objects.link(bpy.data.objects.new("Tri", mesh))

rig = add("Rig", bpy.data.armatures.new("Rig"))
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, head, tail in (("root", (0, 0, 0), (0, 0, 1)), ("foot", (0, 0, 0), (0, 1, 0))):
    bone = rig.data.edit_bones.new(name)
    bone.head, bone.tail = head, tail
bpy.ops.object.mode_set(mode="OBJECT")
# The root travels 2 units in X over 10 frames; the foot (not parented) stays planted until frame 5, then catches up.
for bone, keys in (("root", {1: 0, 11: 2}), ("foot", {1: 0, 5: 0, 11: 2})):
    pose = rig.pose.bones[bone]
    for frame, x in keys.items():
        # Convert a world X offset into the bone's local axes.
        pose.location = pose.bone.matrix_local.to_3x3().inverted() @ Vector((x, 0, 0))
        pose.keyframe_insert("location", frame=frame)
scene.frame_set(3)
bpy.ops.wm.save_as_mainfile(filepath=str(out))
