"""Shared by the Blender scripts of this skill: reading a GLB, importing it, bounds and a neutral render set-up.

read_glb() and parse() work in plain Python; everything else needs Blender.
"""
import json
import math
from pathlib import Path
import struct
import sys
import tempfile

IMPORT_FPS = 30  # library clips are usually 30 fps; keys land on whole frames only if this is set before the import


def fail(message):
    sys.exit("ERROR: " + message)


def parse(parser):
    """Arguments after "--"; Blender keeps the ones before it."""
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def read_glb(path):
    """The JSON chunk of a GLB 2 file, and the bytes after it."""
    path = Path(path)
    if not path.is_file():
        fail(f"no such file: {path}")
    data = path.read_bytes()
    if data[:4] != b"glTF":
        fail(f"{path.name} is not a GLB file (export glTF Binary, not glTF Separate)")
    if len(data) < 20 or struct.unpack("<II", data[4:12]) != (2, len(data)):
        fail(f"{path.name} is not a complete GLB 2 file")
    length, tag = struct.unpack("<I4s", data[12:20])
    if tag != b"JSON" or 20 + length > len(data):
        fail(f"{path.name} has no JSON chunk")
    return json.loads(data[20:20 + length]), data[20 + length:]


def import_glb(path, clips=True):
    """Import into an empty scene: (objects, meshes). clips=False leaves the animation out, so that every node
    keeps its default pose; otherwise the importer shows the first clip."""
    import bpy
    asset, rest = read_glb(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = IMPORT_FPS, 1.0
    if clips or not asset.get("animations"):
        bpy.ops.import_scene.gltf(filepath=str(Path(path).resolve()))
    else:
        outside = [x["uri"] for key in ("buffers", "images") for x in asset.get(key, [])
                   if not x.get("uri", "data:").startswith("data:")]
        if outside:
            fail(f"{Path(path).name} needs external files ({', '.join(outside)}); export one self-contained GLB")
        del asset["animations"]
        text = json.dumps(asset).encode()
        text += b" " * (-len(text) % 4)
        with tempfile.TemporaryDirectory() as folder:
            still = Path(folder) / Path(path).name
            still.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest))
                              + struct.pack("<I4s", len(text), b"JSON") + text + rest)
            bpy.ops.import_scene.gltf(filepath=str(still))
    objects = list(scene.objects)
    # The glTF importer adds a mesh as the display shape of bones: leave it out of bounds, statistics and renders.
    shapes = {pb.custom_shape for o in objects if o.type == "ARMATURE" for pb in o.pose.bones}
    for shape in shapes - {None}:
        shape.hide_render = True
    meshes = [o for o in objects if o.type == "MESH" and o not in shapes and len(o.data.vertices)]
    if not meshes:
        fail(f"{Path(path).name} has no character or equipment meshes")
    bpy.context.view_layer.update()
    return objects, meshes


def world_points(obj, deps):
    """World positions of the evaluated vertices, N x 3."""
    import numpy as np
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", points)
    ev.to_mesh_clear()
    matrix = np.array(ev.matrix_world)
    return points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def world_bounds(meshes):
    import bpy
    from mathutils import Vector
    deps = bpy.context.evaluated_depsgraph_get()
    points = [world_points(o, deps) for o in meshes]
    return Vector(min(p[:, i].min() for p in points) for i in range(3)), \
        Vector(max(p[:, i].max() for p in points) for i in range(3))


def view_direction(azimuth, elevation):
    """Unit vector from the model to the camera. Azimuth 0 looks at the front (-Y), 90 at the model's left (+X)."""
    from mathutils import Vector
    a, e = math.radians(azimuth), math.radians(elevation)
    return Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))


def frame_size(low, high, target, direction):
    """Side of the square orthographic frame round `target` that holds the whole box."""
    from mathutils import Vector
    view = direction.to_track_quat("Z", "Y").to_matrix().transposed()
    corners = [view @ (Vector((x, y, z)) - target) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
    return 2 * max(max(abs(c.x), abs(c.y)) for c in corners)


def aim(camera, target, direction, size):
    camera.location = target + direction * 50
    camera.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    camera.data.ortho_scale = size


def neutral_studio(meshes):
    """Workbench on white with an orthographic camera. Returns the camera and what the colour comes from."""
    import bpy
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.show_cavity = shading.show_shadows = False
    shading.background_type, shading.background_color = "VIEWPORT", (1, 1, 1)
    textures = [n for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    for node in textures:
        if max(node.image.size) <= 256:  # a palette or one texel per cube must not be blurred
            node.interpolation = "Closest"
    # Vertex-coloured models have no texture: show their colour attribute instead.
    coloured = any(len(o.data.color_attributes) for o in meshes)
    shading.color_type = "TEXTURE" if textures else "VERTEX" if coloured else "MATERIAL"
    camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    camera.data.type = "ORTHO"
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera, shading.color_type
