"""Per-object mesh health, part contacts and cost report for a saved .blend or an exported GLB (read-only).

  blender -b --factory-startup model.blend --python-exit-code 1 --python mesh_report.py -- [--collection NAME] [--exclude-prefix SRC_] [--json out.json] [--strict] [--organic] [--pairs A:B,C:D]
          [--crossings [--allow A:B,Tail.*:Tail.*] [--allow-own]] [--origins PART=LANDMARK,... --trace trace.json] [--baseline approved.json [--protect A,B]]
  blender -b --factory-startup --python-exit-code 1 --python mesh_report.py -- --import model.glb [...]

Reports evaluated triangles, vertices, non-manifold edges, zero-area faces, loose vertices,
empty material slots, origin and dimensions. Non-manifold edges are acceptable on deliberately
open shells (hems, cards); treat them as findings to explain, not automatic failures.
--strict exits non-zero when any object has degenerate faces, loose vertices or empty slots.
--organic also requires faces, one connected component and no self-overlap per scoped object.
Self-overlap ignores face pairs sharing vertices. --pairs reports world-space surface
overlaps between named scoped meshes; --strict or --organic rejects non-zero counts.
Missing surfaces report null (not_tested) and fail required pair checks.
BVH surface checks do not detect containment without surface intersections.

Each of the following exits non-zero on its own findings, with or without --strict:
--crossings tests every pair of parts, and each part against itself, without naming them: parts that
  pass through each other, same-facing faces in one plane (flicker), parts swallowed by a closed part.
  Touching is allowed. An object with several shells counts as several parts (Body#1, Body#2).
  --allow lists intended ones, such as a ball in its socket; A:A allows them inside A, * stands for any text.
  --allow-own allows shells of one object to pass through each other (teeth in a jaw); a shared plane or a
  swallowed shell is still reported.
--origins compares object origins with landmarks_3d of trace.py (--tol-mm, default 10).
--baseline compares objects with an earlier --json of an approved state: a protected object that is
  missing, changed in shape, topology or materials, or moved is an error. --protect defaults to all.
  Compare like with like: .blend with .blend in the same pose, or export with export.
--import welds the split vertices of the export (1 micrometre) before the topology checks.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--collection")
p.add_argument("--exclude-prefix", default="")
p.add_argument("--json")
p.add_argument("--strict", action="store_true")
p.add_argument("--organic", action="store_true")
p.add_argument("--pairs", default="")
p.add_argument("--import", dest="glb", help="report an exported .glb/.gltf instead of the open file")
p.add_argument("--crossings", action="store_true")
p.add_argument("--allow", default="")
p.add_argument("--allow-own", action="store_true")
p.add_argument("--origins", default="")
p.add_argument("--trace")
p.add_argument("--tol-mm", type=float, default=10.0)
p.add_argument("--baseline")
p.add_argument("--protect", default="")
args = p.parse_args(argv)
if bool(args.origins) != bool(args.trace):
    p.error("--origins and --trace belong together")
if args.protect and not args.baseline:
    p.error("--protect needs --baseline")

if args.glb:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args.glb))
    helpers = bpy.data.collections.get("glTF_not_exported")  # bone shapes that the importer adds
    for ob in list(helpers.objects) if helpers else []:
        bpy.data.objects.remove(ob, do_unlink=True)

if args.collection:
    col = bpy.data.collections.get(args.collection)
    if col is None:
        raise SystemExit(f"no collection named {args.collection}")
    objects = [o for o in col.all_objects if o.type == "MESH"]
else:
    objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
objects = [o for o in objects if not (args.exclude_prefix and o.name.startswith(args.exclude_prefix))]
scoped = {o.name: o for o in objects}
pairs = []
for value in args.pairs.split(",") if args.pairs else []:
    names = value.split(":")
    if len(names) != 2 or names[0] == names[1] or any(n not in scoped for n in names):
        p.error(f"pair must name two distinct scoped meshes: {value}")
    pairs.append(tuple(names))
pair_names = {name for pair in pairs for name in pair}
allowed = set()
for value in args.allow.split(",") if args.allow else []:
    names = value.split(":")
    known = [{n} if n in scoped else set(fnmatch.filter(scoped, n)) if "*" in n else set() for n in names]
    if len(names) != 2 or not all(known):
        p.error(f"--allow must name two scoped meshes: {value}")
    allowed |= {tuple(sorted((a, b))) for a in known[0] for b in known[1]}


def digest(mesh):
    """Fingerprint of an evaluated mesh in its own space: positions to 1 micrometre, faces, materials."""
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    corners, starts, slots = (np.empty(n, np.int32) for n in (len(mesh.loops), len(mesh.polygons), len(mesh.polygons)))
    mesh.loops.foreach_get("vertex_index", corners)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("material_index", slots)
    out = hashlib.sha256((np.round(co.astype(float), 6) + 0.0).tobytes())
    for part in (corners, starts, slots):
        out.update(part.tobytes())
    out.update("|".join(m.name if m else "" for m in mesh.materials).encode())
    return out.hexdigest()


def mirror_error_mm(points, other):
    """Largest distance between one side and the other mirrored across X = 0."""
    tree = KDTree(len(other))
    for i, co in enumerate(other):
        tree.insert(co, i)
    tree.balance()
    return max(tree.find((-x, y, z))[2] for x, y, z in points) * 1000


dg = bpy.context.evaluated_depsgraph_get()
rows, problems = [], 0
trees = {}
points, triangles, triangle_part, part_names, part_closed = {}, [], [], [], []
for ob in sorted(objects, key=lambda o: o.name):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    if args.glb:  # an export splits vertices at sharp edges, UV and material seams
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    unseen = set(bm.verts)
    components = 0
    shell = {}
    for start in bm.verts:
        if start not in unseen:
            continue
        unseen.remove(start)
        pending = [start]
        while pending:
            current = pending.pop()
            shell[current] = components
            for edge in current.link_edges:
                for vertex in edge.verts:
                    if vertex in unseen:
                        unseen.remove(vertex)
                        pending.append(vertex)
        components += 1
    world = ob.matrix_world
    points[ob.name] = [world @ v.co for v in me.vertices]
    if args.crossings:
        first = len(part_names)
        part_names += [f"{ob.name}#{i + 1}" for i in range(components)] if components > 1 else [ob.name] * components
        part_closed += [True] * components
        for edge in bm.edges:
            if not edge.is_manifold:
                part_closed[first + shell[edge.verts[0]]] = False
        for loops in bm.calc_loop_triangles():
            triangles.append([world @ loop.vert.co for loop in loops])
            triangle_part.append(first + shell[loops[0].vert])
    self_overlaps = None
    if args.organic or ob.name in pair_names:
        bm.faces.ensure_lookup_table()
        bm.faces.index_update()
        bm.transform(ob.matrix_world)
        tree = BVHTree.FromBMesh(bm) if bm.faces else None
        if ob.name in pair_names:
            trees[ob.name] = tree
        if args.organic and tree is not None:
            face_verts = [set(f.verts) for f in bm.faces]
            self_overlaps = sum(1 for a, b in tree.overlap(tree)
                                if a < b and not face_verts[a].intersection(face_verts[b]))
    row = {
        "object": ob.name,
        "tris": sum(len(f.verts) - 2 for f in bm.faces),
        "verts": len(me.vertices),
        "components": components,
        "self_overlap_pairs": self_overlaps,
        "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        "degenerate_faces": degenerate_faces,
        "loose_verts": sum(1 for v in bm.verts if not v.link_edges),
        "empty_material_slots": sum(1 for s in ob.material_slots if s.material is None) + (0 if ob.material_slots else 1),
        "flipped_edges": sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous),
        "negative_scale": world.determinant() < 0,
        "materials": sorted({s.material.name for s in ob.material_slots if s.material}),
        "uv_layers": len(me.uv_layers),
        "digest": digest(me),
        "matrix": [round(c, 6) for line in world for c in line],
        "origin": [round(c, 4) for c in ob.matrix_world.translation],
        "dimensions": [round(c, 4) for c in ob.dimensions],
    }
    bm.free()
    ev.to_mesh_clear()
    problems += bool(row["degenerate_faces"] or row["loose_verts"] or row["empty_material_slots"]
                     or (args.organic and (not row["tris"] or components != 1 or self_overlaps)))
    rows.append(row)

overlaps = {f"{a} x {b}": len(trees[a].overlap(trees[b]))
            if trees[a] is not None and trees[b] is not None else None for a, b in pairs}
problems += sum(count is None or count > 0 for count in overlaps.values())
if not objects and (args.strict or args.organic):
    problems += 1

findings = []
mirrored = {}
for name, own in points.items():
    twin = name[:-1] + "R" if name.endswith((".L", "_L")) else None
    if twin in points and own and points[twin]:
        mirrored[name] = round(max(mirror_error_mm(own, points[twin]), mirror_error_mm(points[twin], own)), 3)

contacts = None
if args.crossings:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.dont_write_bytecode = True  # leave the installed skill folder as it is
    from crossing import parts_report
    used = sorted(set(triangle_part))  # vertices without faces are not a part
    contacts = {"crossing": [], "coplanar": [], "inside": []}
    if used:
        contacts = parts_report(triangles, np.searchsorted(used, triangle_part), [part_names[i] for i in used],
                                [part_closed[i] for i in used])
    else:
        findings.append("CROSSINGS not_tested: no faces in scope")
    for kind, text in (("crossing", "crosses"), ("coplanar", "shares a plane with"), ("inside", "is hidden inside")):
        for hit in contacts[kind]:
            owners = tuple(sorted(n if n in scoped else n.rpartition("#")[0] for n in (hit["a"], hit["b"])))
            hit["allowed"] = owners in allowed or (args.allow_own and kind == "crossing" and hit["a"] != hit["b"] and owners[0] == owners[1])
            if not hit["allowed"]:
                where = f", {hit['faces']} face pair(s) near {tuple(hit['at'])}" if "at" in hit else ""
                findings.append(f"{kind.upper()} {hit['a']} {text} {hit['b'] if hit['a'] != hit['b'] else 'itself'}{where}")

origins = {}
if args.origins:
    with open(args.trace) as f:
        landmarks = json.load(f)["landmarks_3d"]
    for value in args.origins.split(","):
        name, _, label = value.partition("=")
        if name not in scoped or label not in landmarks:
            p.error(f"--origins needs PART=LANDMARK with a scoped object and a traced landmark: {value}")
        known = [(c, landmarks[label][axis]) for c, axis in zip(scoped[name].matrix_world.translation, "xyz")
                 if landmarks[label][axis] is not None]
        off = sum((c - want) ** 2 for c, want in known) ** 0.5 * 1000
        origins[name] = {"landmark": label, "off_mm": round(off, 1), "axes_tested": len(known)}
        if off > args.tol_mm:
            findings.append(f"ORIGIN {name} is {off:.1f} mm from {label}")

if args.baseline:
    with open(args.baseline) as f:
        approved = {row["object"]: row for row in json.load(f)["objects"]}
    current = {row["object"]: row for row in rows}
    for name in args.protect.split(",") if args.protect else approved:
        if name not in approved or "digest" not in approved[name]:
            p.error(f"--baseline has no approved state of {name}")
        if name not in current:
            findings.append(f"PROTECTED {name} is missing")
            continue
        if current[name]["digest"] != approved[name]["digest"]:
            findings.append(f"PROTECTED {name} changed (shape, topology or materials)")
        if any(abs(a - b) > 1e-5 for a, b in zip(current[name]["matrix"], approved[name]["matrix"])):
            findings.append(f"PROTECTED {name} was moved, turned or scaled")
gate = len(findings)

print(f"{'object':24s} {'tris':>6s} {'verts':>6s} {'parts':>5s} {'self':>5s} {'nonman':>6s} {'degen':>5s} {'loose':>5s} {'nomat':>5s}  origin")
for r in rows:
    overlap_text = "-" if r["self_overlap_pairs"] is None else str(r["self_overlap_pairs"])
    print(f"{r['object'][:24]:24s} {r['tris']:6d} {r['verts']:6d} {r['components']:5d} {overlap_text:>5s} {r['non_manifold_edges']:6d} {r['degenerate_faces']:5d} "
          f"{r['loose_verts']:5d} {r['empty_material_slots']:5d}  {tuple(r['origin'])}")
for pair, count in overlaps.items():
    print(f"OVERLAP {pair}: {count if count is not None else 'not_tested'} face pair(s)")
for r in rows:
    if r["flipped_edges"]:
        print(f"NORMALS {r['object']}: {r['flipped_edges']} edge(s) between faces of opposite winding")
    if r["negative_scale"]:
        print(f"NORMALS {r['object']}: negative scale turns its faces inside out; apply the scale")
for name, error in mirrored.items():
    print(f"MIRROR {name} against its right side: {error} mm")
for name, o in origins.items():
    print(f"ORIGIN {name} to {o['landmark']}: {o['off_mm']} mm on {o['axes_tested']} axes")
for line in findings:
    print(line)
everything = [c for own in points.values() for c in own]
bounds = [[round(f(c[i] for c in everything), 4) for i in range(3)] for f in (min, max)] if everything else None
if bounds:
    print(f"BOUNDS lowest point Z {bounds[0][2]}, size {tuple(round(b - a, 4) for a, b in zip(*bounds))} m, "
          f"unit scale {bpy.context.scene.unit_settings.scale_length:g}")
total = sum(r["tris"] for r in rows)
print(f"TOTAL {len(rows)} objects, {total} triangles; {problems + gate} failing check(s)")
if args.json:
    with open(args.json, "w") as f:
        json.dump({"objects": rows, "total_tris": total, "organic_checked": args.organic,
                   "pair_overlaps": overlaps, "contacts": contacts, "mirror_error_mm": mirrored,
                   "origins": origins, "bounds": bounds, "findings": findings}, f, indent=2)
if gate or ((args.strict or args.organic) and problems):
    sys.exit(1)
