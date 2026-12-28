"""Small generated voxel figure: real GLB exports for the scripts of blender-voxel-character.

  blender -b --factory-startup --python-exit-code 1 --python <this file> -- <out_dir>

hero.glb       rest pose, 1.80 m, 2.5 cm lattice, one palette material, skinned rigid parts
hero_anim.glb  the same figure with clips Walk, walk and Slash/Up; a separate Lantern node moves in Walk
offgrid.glb    hero with one part moved 1 cm off the lattice
sword.glb      no rig, no texture, vertex colours, origin in the grip
empty.glb      no meshes
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

CELL = 0.025
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]
P = "mixamorig:"
# name, bone, palette column, low and high corner in cells
BOXES = [
    ("Body", P + "Hips", 3, (-8, -5, 28), (8, 5, 56)),
    ("Helm", P + "Head", 9, (-6, -6, 58), (6, 6, 72)),
    ("Boot_L", P + "LeftUpLeg", 1, (2, -6, 0), (8, 4, 28)),
    ("Boot_R", P + "RightUpLeg", 1, (-8, -6, 0), (-2, 4, 28)),
]
BONES = [  # name, parent, head and tail height, x
    (P + "Hips", None, 28, 40, 0),
    (P + "Head", P + "Hips", 58, 72, 0),
    (P + "LeftUpLeg", P + "Hips", 28, 0, 5),
    (P + "RightUpLeg", P + "Hips", 28, 0, -5),
]


def palette_material():
    image = bpy.data.images.new("palette", 32, 1)
    image.pixels = [c for i in range(32) for c in (i / 31, 1 - i / 31, 0.4, 1)]
    image.pack()
    mat = bpy.data.materials.new("Palette")
    if mat.node_tree is None:  # Blender before 5.0
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 1
    tex = nodes.new("ShaderNodeTexImage")
    tex.image, tex.interpolation = image, "Closest"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def box(name, low, high):
    (x0, y0, z0), (x1, y1, z1) = [[v * CELL for v in p] for p in (low, high)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                      (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [], FACES)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def rig():
    data = bpy.data.armatures.new("Rig")
    obj = bpy.data.objects.new("Rig", data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent, z0, z1, x in BONES:
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = (x * CELL, 0, z0 * CELL), (x * CELL, 0, z1 * CELL)
        bone.parent = data.edit_bones.get(parent) if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def hero():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    mat, arm = palette_material(), rig()
    for name, bone, column, low, high in BOXES:
        obj = box(name, low, high)
        obj.data.materials.append(mat)
        uv = obj.data.uv_layers.new(name="UVMap")
        for loop in uv.data:
            loop.uv = ((column + 0.5) / 32, 0.5)
        obj.vertex_groups.new(name=bone).add(range(8), 1.0, "REPLACE")
        obj.parent = arm
        obj.modifiers.new("Rig", "ARMATURE").object = arm
    return arm


def export(name, **options):
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name), export_format="GLB", **options)


def clip(name, moves):
    """moves: object, owner of the property, property, {frame: value}. One NLA track named after the clip per object."""
    for obj, target, path, keys in moves:
        obj.animation_data_create()
        obj.animation_data.action = bpy.data.actions.new(name + "_" + obj.name)
        for frame, value in keys.items():
            setattr(target, path, value)
            target.keyframe_insert(path, frame=frame)
        track = obj.animation_data.nla_tracks.new()
        track.name = name
        action = obj.animation_data.action
        slot = obj.animation_data.action_slot
        obj.animation_data.action = None
        strip = track.strips.new(name, 0, action)
        strip.action_slot = slot
        setattr(target, path, keys[0])


hero()
export("hero.glb", export_animations=False)
bpy.data.objects["Boot_L"].data.transform(Matrix.Translation((0.01, 0, 0)))
export("offgrid.glb", export_animations=False)

arm = hero()
# No UV map on purpose: the exporter then writes a second copy of the shared material.
lantern = box("Lantern", (12, 0, 40), (14, 2, 44))
lantern.data.materials.append(bpy.data.materials["Palette"])
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
leg, hips, head = (arm.pose.bones[P + n] for n in ("LeftUpLeg", "Hips", "Head"))
clip("Walk", [(arm, leg, "rotation_euler", {0: (0, 0, 0), 10: (math.radians(60), 0, 0), 20: (0, 0, 0)}),
              (lantern, lantern, "location", {0: (0, 0, 0), 20: (0, 0, 1)})])
clip("walk", [(arm, head, "rotation_euler", {0: (0, 0, 0), 15: (0, math.radians(90), 0)})])
clip("Slash/Up", [(arm, hips, "location", {0: (0, 0, 0), 12: (0, 0.5, 0)})])
export("hero_anim.glb", export_animation_mode="NLA_TRACKS", export_force_sampling=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
blade = box("Sword", (-1, -1, -6), (1, 1, 30))
colour = blade.data.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
for item in colour.data:
    item.color = (0.8, 0.1, 0.1, 1)
blade.data.materials.append(bpy.data.materials.new("Steel"))
export("sword.glb", export_animations=False, export_vertex_color="ACTIVE")

bpy.ops.wm.read_factory_settings(use_empty=True)
export("empty.glb", export_animations=False)
print("FIXTURE_OK")
