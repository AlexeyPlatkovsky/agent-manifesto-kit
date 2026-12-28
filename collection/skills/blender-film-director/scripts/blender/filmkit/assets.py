"""Downloaded models and motion clips (glb, gltf, fbx, obj, blend). Keep the file in assets/ and its author and licence in assets/CREDITS.md."""
import bpy, math, os
from mathutils import Matrix, Vector
from .look import LOOK, _mats, ink, mat

FOLDER = "."                                                   # run.py sets the film folder


def _bounds(objs):
    bpy.context.view_layer.update(); p = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    if not p: raise ValueError("the file has no mesh")
    return Vector(map(min, zip(*p))), Vector(map(max, zip(*p)))


def load(file, height=None, turn=0., recolor=None, line=1., char=None):
    """Import a file and return its root empty: feet at 0,0,0, scaled to `height` metres. Move the root, not the parts.
    recolor: {"part of a material name": mat(...)}; every other material gets a flat tone made from its own colour, so all sources end up in one style."""
    path = os.path.join(FOLDER, file); ext = os.path.splitext(path)[1].lower(); before = set(bpy.data.objects); actions = set(bpy.data.actions)
    if not os.path.exists(path): raise FileNotFoundError(path)
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx": (bpy.ops.wm.fbx_import if hasattr(bpy.ops.wm, "fbx_import") else bpy.ops.import_scene.fbx)(filepath=path)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path) as (a, b): b.objects = a.objects
        for o in b.objects: bpy.context.scene.collection.objects.link(o)
    else: raise ValueError("cannot read " + ext)
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type in ("LIGHT", "CAMERA")]: new.remove(o); bpy.data.objects.remove(o)
    arms = [o for o in new if o.type == "ARMATURE"]; shapes = {b.custom_shape for o in arms for b in o.pose.bones if b.custom_shape}      # the glTF importer adds a 2 m ball as a bone shape: it is not part of the figure
    for o in shapes: o.hide_render = o.hide_viewport = True
    new = [o for o in new if o not in shapes]
    for o in arms: o.data.pose_position = "REST"               # measure the standing figure, not the first frame of a clip
    lo, hi = _bounds(new)
    for o in arms: o.data.pose_position = "POSE"
    k = height / (hi.z - lo.z) if height else 1.
    root = bpy.data.objects.new(os.path.basename(file), None); bpy.context.scene.collection.objects.link(root); inner = bpy.data.objects.new(root.name + ".fit", None); bpy.context.scene.collection.objects.link(inner); inner.parent = root
    inner.matrix_basis = Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    for o in new:
        if o.parent is None: o.parent = inner
        if char: o["char"] = char; o["hero"] = 1.
        if o.type != "MESH": continue
        for s in o.material_slots:
            old = s.material
            if old is None: continue
            swap = next((m for key, m in (recolor or {}).items() if key.lower() in old.name.lower()), None); c = tuple(old.diffuse_color[:3]); img = None
            if old.node_tree:
                b = next((n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b: c = tuple(b.inputs["Base Color"].default_value[:3]); img = bool(b.inputs["Base Color"].links)
            if swap: s.material = swap
            elif not (LOOK["base"] == "soft" or img): s.material = mat("flat " + old.name, tuple(x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c))
        if line: ink(o, width=line, crease=50)
    root["armature"] = next((o.name for o in new if o.type == "ARMATURE"), ""); root["actions"] = [a.name for a in bpy.data.actions if a not in actions]; return root


class Clip:
    """A motion clip as a pure function of time: Clip(root, "Walk").pose(seconds). speed slows it: for a giant use 1 / giant(height), never the raw clip."""
    def __init__(self, root, action=None, speed=1., loop=True, still=True):
        self.arm = bpy.data.objects[root["armature"]]; names = list(root["actions"]); a = action or names[0]
        self.action = next(x for x in bpy.data.actions if x.name == a or a.lower() in x.name.lower()); self.lo, self.hi = self.action.frame_range; self.speed, self.loop, self.still = speed, loop, still
        if self.arm.animation_data: self.arm.animation_data.action = None      # otherwise Blender would play it by its own clock
        self.fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    def seconds(self): return (self.hi - self.lo) / self.fps / self.speed
    def pose(self, t, prefix="clip"):
        f = t * self.fps * self.speed; n = max(self.hi - self.lo, 1e-6); f = f % n if self.loop else min(max(f, 0), n); self.arm.pose.apply_pose_from_action(self.action, evaluation_time=self.lo + f)
        if self.still:                                         # keep the hips over the root: the film moves the root, the clip moves the limbs
            h = next((b for b in self.arm.pose.bones if b.parent is None), None)
            if h: r = h.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1)); h.location = r * h.location.dot(r)
        bpy.context.view_layer.update(); return {f"{prefix}.{b.name}": self.arm.matrix_world @ b.head for b in self.arm.pose.bones}
