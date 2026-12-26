"""Validate a machine built from rigid parts parented to armature bones.

blender -b unit.blend --python-exit-code 1 --python validate.py -- --spec spec.yaml --out report.json

Exits 0 when every check passes and 1 otherwise. Any error (bad spec, unknown bone, missing armature)
also exits 1 and writes a report with "passed": false, so a stale passing report never survives a crash.

Checks, per test pose, sweep step and clip frame from the spec:
  - collisions between parts that are not on the same or directly connected bones
  - joint collisions: parts on directly connected bones that touch now and do not touch at rest. Pairs that
    touch at rest (a pin in its fork) cannot be judged this way; "joint_contacts_at_rest" lists them
  - that the rig reaches the pose: a limit, IK or driver that holds a posed bone back is a failure, because
    the check would pass on a pose that never happened
  - centre of mass over the support polygon of the contact parts (when the ground check applies; not in clips)
Plus static checks: part count, triangles, loose islands per part, missing sockets, unparented meshes, and parts
in hidden or excluded collections (Blender does not move them with their bones, so they cannot be checked).

Part custom properties (optional): "density" (default 1.0), "contact" (True for feet/tracks/wheels),
"max_islands" (default 1).
Spec keys used:
  test_poses {pose: {bone: VALUE}}         any name but "rest", which is always checked; VALUE = [x, y, z] rotation in degrees,
                                           or {"rot": [x, y, z], "loc": [x, y, z]} (loc in bone-local metres,
                                           e.g. suspension travel)
  sweeps {name: {bone, axis, from, to, step, pose?}}   pose = a base pose (same format) applied first,
                                           e.g. a turret sweep at full gun depression
  clips {name: {action?, step?}}           an action stored in the file (default: named like the clip), checked
                                           for collisions every `step` frames (default 2) and on its last frame
  hardpoints [{id}], allowed_contacts [[partA, partB]], budgets {tris_lod0}, min_support_margin_m,
  profile (walker/tracked/wheeled/hover/rotorcraft/fixed_wing/static),
  ground_check (overrides the profile default), ground_check_poses [pose names] (check only these poses,
  e.g. gear_down for a rotorcraft).

Rotations are Euler XYZ in Blender BONE-LOCAL space: Y runs along the bone (twist / yaw of an upright bone),
X and Z bend it. A torso twist on an upright torso bone is [0, angle, 0].
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

GROUND_PROFILES = ("walker", "tracked", "wheeled", "static")
AXIS = {"x": 0, "y": 1, "z": 2}
POSE_TOLERANCE_DEG = 0.1
POSE_TOLERANCE_M = 0.001


class SpecError(Exception):
    pass


def load_spec(path):
    with open(path) as f:
        if path.endswith(".json"):
            return json.load(f)
        try:
            import yaml
        except ImportError as e:
            raise SpecError("PyYAML missing in Blender's Python: install it or pass a .json copy of the spec") from e
        return yaml.safe_load(f)


def vec3(value, what):
    if not isinstance(value, (list, tuple)) or len(value) != 3 or not all(isinstance(v, (int, float)) for v in value):
        raise SpecError(f"{what} must be three numbers, got {value!r}")
    return [float(v) for v in value]


def normalise_pose(pose, where):
    out = {}
    for bone, value in (pose or {}).items():
        if isinstance(value, dict):
            unknown = set(value) - {"rot", "loc"}
            if unknown:
                raise SpecError(f"{where}: bone {bone} has unknown keys {sorted(unknown)}")
            out[bone] = (vec3(value.get("rot", [0, 0, 0]), f"{where}.{bone}.rot"),
                         vec3(value.get("loc", [0, 0, 0]), f"{where}.{bone}.loc"))
        else:
            out[bone] = (vec3(value, f"{where}.{bone}"), [0.0, 0.0, 0.0])
    return out


def build_poses(spec):
    poses = {"rest": {}}
    for name, pose in (spec.get("test_poses") or {}).items():
        if name == "rest":
            raise SpecError("test_poses.rest: the name is taken by the rest pose, which is always checked; rename the pose")
        poses[name] = normalise_pose(pose, f"test_poses.{name}")
    for name, sw in (spec.get("sweeps") or {}).items():
        missing = {"bone", "from", "to", "step"} - set(sw)
        if missing:
            raise SpecError(f"sweeps.{name} is missing {sorted(missing)}")
        axis = sw.get("axis", "y")
        if axis not in AXIS:
            raise SpecError(f"sweeps.{name}.axis must be x, y or z, got {axis!r}")
        if not sw["step"] > 0:
            raise SpecError(f"sweeps.{name}.step must be positive")
        base = normalise_pose(sw.get("pose"), f"sweeps.{name}.pose")
        a = sw["from"]
        while a <= sw["to"] + 1e-9:
            pose = dict(base)
            rot, loc = pose.get(sw["bone"], ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0]))
            rot = list(rot)
            rot[AXIS[axis]] = float(a)
            pose[sw["bone"]] = (rot, loc)
            poses[f"{name}@{a:g}"] = pose
            a += sw["step"]
    return poses


def build_clips(spec):
    clips = {}
    for name, clip in (spec.get("clips") or {}).items():
        clip = clip or {}
        unknown = set(clip) - {"action", "step"}
        if unknown:
            raise SpecError(f"clips.{name} has unknown keys {sorted(unknown)}")
        step = clip.get("step", 2)
        if not isinstance(step, int) or step < 1:
            raise SpecError(f"clips.{name}.step must be a whole number of frames from 1")
        action = bpy.data.actions.get(clip.get("action", name))
        if action is None:
            raise SpecError(f"clips.{name}: no action {clip.get('action', name)!r} in the file")
        first, last = (round(f) for f in action.frame_range)
        clips[name] = (action, sorted({*range(first, last + 1, step), last}))
    return clips


def islands(bm):
    bm.faces.ensure_lookup_table()
    seen, count = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        count += 1
        stack = [f]
        while stack:
            cur = stack.pop()
            if cur.index in seen:
                continue
            seen.add(cur.index)
            for e in cur.edges:
                stack.extend(lf for lf in e.link_faces if lf.index not in seen)
    return count


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def inside_margin(p, poly):
    """Signed distance from p to the convex polygon edges (positive = inside)."""
    if len(poly) < 3:
        return None
    best = float("inf")
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        length = math.hypot(ex, ey) or 1e-9
        best = min(best, (ex * (p[1] - a[1]) - ey * (p[0] - a[0])) / length)
    return best


def validate(spec):
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if arm is None:
        raise SpecError("no armature in the file: build the skeleton first")
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    parts = [o for o in meshes if o.parent == arm and o.parent_type == "BONE"]
    if not parts:
        raise SpecError("no mesh parts parented to armature bones")
    for o in parts:  # a hidden object keeps its old position when bones move; the file is not saved
        o.hide_viewport = False
        if o.name in bpy.context.view_layer.objects:
            o.hide_set(False)
    bpy.context.view_layer.update()
    allowed = {frozenset(p) for p in spec.get("allowed_contacts", [])}
    ground = spec.get("ground_check", spec.get("profile", "walker") in GROUND_PROFILES)
    ground_poses = spec.get("ground_check_poses")
    poses = build_poses(spec)
    clips = build_clips(spec)
    for name, pose in poses.items():
        for bone in pose:
            if bone not in arm.pose.bones:
                raise SpecError(f"pose {name} references unknown bone {bone}")
    for name in ground_poses or []:
        if name not in poses:
            raise SpecError(f"ground_check_poses names unknown pose {name}")

    def connected(a, b):
        ba, bb = arm.data.bones[a.parent_bone], arm.data.bones[b.parent_bone]
        return ba == bb or ba.parent == bb or bb.parent == ba

    def world_mesh(obj, dg):
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ev.matrix_world)
        ev.to_mesh_clear()
        return bm

    modes = {pb.name: pb.rotation_mode for pb in arm.pose.bones}
    if arm.animation_data:  # an active action or NLA strip would overwrite the test poses
        arm.animation_data.action = None
        arm.animation_data.use_nla = False

    def clear_pose():
        for pb in arm.pose.bones:
            pb.rotation_euler = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_axis_angle = (0, 0, 1, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)

    def set_pose(pose):
        clear_pose()
        for pb in arm.pose.bones:
            pb.rotation_mode = "XYZ"
        for bone, (rot, loc) in pose.items():
            arm.pose.bones[bone].rotation_euler = [math.radians(d) for d in rot]
            arm.pose.bones[bone].location = loc
        bpy.context.view_layer.update()

    def set_clip_frame(action, frame):
        for pb in arm.pose.bones:
            pb.rotation_mode = modes[pb.name]
        clear_pose()
        data = arm.animation_data or arm.animation_data_create()
        data.action = action
        if getattr(data, "action_slot", True) is None and action.slots:  # layered actions, Blender 4.4+
            data.action_slot = action.slots[0]
        bpy.context.scene.frame_set(frame)

    def held_back(pose):
        """Posed bones that end up elsewhere than the spec asks: [(bone, degrees, metres)]."""
        out = []
        for name, (rot, loc) in pose.items():
            pb = arm.pose.bones[name]
            basis = Matrix.LocRotScale(Vector(loc), Euler([math.radians(d) for d in rot], "XYZ"), None)
            parent = {} if pb.parent is None else {"parent_matrix": pb.parent.matrix,
                                                   "parent_matrix_local": pb.parent.bone.matrix_local}
            want = pb.bone.convert_local_to_pose(basis, pb.bone.matrix_local, **parent)
            deg = math.degrees(want.to_quaternion().rotation_difference(pb.matrix.to_quaternion()).angle)
            deg = min(deg, 360 - deg)
            dist = (want.translation - pb.matrix.translation).length
            if deg > POSE_TOLERANCE_DEG or dist > POSE_TOLERANCE_M:
                out.append((name, deg, dist))
        return out

    report = {"static": {}, "poses": {}, "failures": []}

    # ---- static checks (rest pose)
    set_pose({})
    dg = bpy.context.evaluated_depsgraph_get()
    tris, loose = 0, {}
    for o in parts:
        bm = world_mesh(o, dg)
        tris += sum(len(f.verts) - 2 for f in bm.faces)
        n = islands(bm)
        if n > o.get("max_islands", 1):
            loose[o.name] = n
        bm.free()
    report["static"] = {
        "parts": len(parts),
        "triangles": tris,
        "unparented_meshes": [o.name for o in meshes if o not in parts],
        "parts_in_hidden_collections": [o.name for o in parts if not o.visible_get()],
        "parts_with_extra_islands": loose,
        "missing_sockets": [h["id"] for h in spec.get("hardpoints", []) if f"socket_{h['id']}" not in bpy.data.objects],
    }
    budget = spec.get("budgets", {}).get("tris_lod0")
    if budget and tris > budget:
        report["failures"].append(f"triangles {tris} > budget {budget}")
    for key in ("unparented_meshes", "parts_in_hidden_collections", "parts_with_extra_islands", "missing_sockets"):
        if report["static"][key]:
            report["failures"].append(f"{key}: {report['static'][key]}")

    # ---- per-pose checks
    steps = [(name, lambda pose=pose: set_pose(pose), pose) for name, pose in poses.items()]
    steps += [(f"{name}#{frame}", lambda a=action, f=frame: set_clip_frame(a, f), None)
              for name, (action, frames) in clips.items() for frame in frames]
    rest_contacts = set()
    for name, apply, pose in steps:
        apply()
        for bone, deg, dist in held_back(pose or {}):
            report["failures"].append(f"pose {name}: bone {bone} does not reach it (off by {deg:.1f} degrees, {dist:.3f} m); "
                                      "a constraint, IK or driver holds it")
        dg = bpy.context.evaluated_depsgraph_get()
        data = {}
        for o in parts:
            bm = world_mesh(o, dg)
            verts = [v.co.copy() for v in bm.verts]
            if not verts:
                bm.free()
                report["failures"].append(f"pose {name}: part {o.name} has no geometry")
                continue
            polys = [[v.index for v in f.verts] for f in bm.faces]
            vol = abs(bm.calc_volume()) or 1e-6
            data[o.name] = {
                "tree": BVHTree.FromPolygons(verts, polys),
                "centroid": sum(verts, Vector()) / len(verts),
                "mass": vol * o.get("density", 1.0),
                "verts": verts,
                "contact": bool(o.get("contact", False)),
            }
            bm.free()
        if not data:
            continue

        hits, joint_hits = [], []
        names = list(data)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                oa, ob = bpy.data.objects[a], bpy.data.objects[b]
                pair = frozenset((a, b))
                if oa.parent_bone == ob.parent_bone or pair in allowed or pair in rest_contacts:
                    continue
                if data[a]["tree"].overlap(data[b]["tree"]):
                    if not connected(oa, ob):
                        hits.append([a, b])
                    elif name == "rest":
                        rest_contacts.add(pair)
                    else:
                        joint_hits.append([a, b])
        result = {"collisions": hits, "joint_collisions": joint_hits}
        if name == "rest":
            report["static"]["joint_contacts_at_rest"] = sorted(sorted(p) for p in rest_contacts)
        if hits:
            report["failures"].append(f"pose {name}: {len(hits)} colliding pairs")
        if joint_hits:
            report["failures"].append(f"pose {name}: {len(joint_hits)} pairs collide at a joint: "
                                      + ", ".join(f"{a} x {b}" for a, b in joint_hits[:5]))

        check_ground = pose is not None and (name in ground_poses if ground_poses else ground)
        if check_ground:
            total = sum(d["mass"] for d in data.values())
            com = sum((d["centroid"] * d["mass"] for d in data.values()), Vector()) / total
            contact_verts = [v for d in data.values() if d["contact"] for v in d["verts"]]
            if not contact_verts:
                report["failures"].append(f"pose {name}: no ground contact parts (set custom prop contact=True)")
            else:
                ground_z = min(v.z for v in contact_verts)
                lowest = min(v.z for d in data.values() for v in d["verts"])
                contact_pts = [(v.x, v.y) for v in contact_verts if v.z - ground_z < 0.03]
                margin = inside_margin((com.x, com.y), hull(contact_pts))
                result.update({"com": [round(c, 3) for c in com], "ground_z": round(ground_z, 3),
                               "support_margin_m": None if margin is None else round(margin, 3)})
                if lowest < ground_z - 0.03:
                    report["failures"].append(f"pose {name}: a non-contact part is {ground_z - lowest:.2f} m below the contacts")
                if margin is None:
                    report["failures"].append(f"pose {name}: contact parts give no support polygon")
                elif margin < spec.get("min_support_margin_m", 0.0):
                    report["failures"].append(f"pose {name}: centre of mass outside support polygon by {-margin:.2f} m")
        report["poses"][name] = result

    if arm.animation_data:
        arm.animation_data.action = None
    set_pose({})
    report["passed"] = not report["failures"]
    return report


def same_file(a, b):
    """True for one file under two names: a link, or another letter case on a case-insensitive disk."""
    if os.path.exists(a) and os.path.exists(b):
        return os.path.samefile(a, b)
    return os.path.abspath(a) == os.path.abspath(b)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = dict(zip(argv[::2], argv[1::2]))
    out_path = args.get("--out", "report.json")
    if "--spec" in args and same_file(out_path, args["--spec"]):
        sys.exit("--out names the spec file: the report would overwrite it")
    if os.path.exists(out_path):
        os.remove(out_path)  # never leave a stale report behind
    try:
        if "--spec" not in args:
            raise SpecError("usage: blender -b unit.blend --python-exit-code 1 --python validate.py -- --spec spec.yaml [--out report.json]")
        report = validate(load_spec(args["--spec"]) or {})
    except Exception as e:  # any failure is a failed validation, never a silent pass
        report = {"passed": False, "failures": [f"error: {type(e).__name__}: {e}"]}
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps({"passed": report["passed"], "failures": report["failures"]}, indent=2))
    sys.exit(0 if report["passed"] else 1)


main()
