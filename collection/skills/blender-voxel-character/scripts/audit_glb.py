"""Read-only audit of an exported voxel GLB in rest pose: lattice, height, ground, materials, clips.

  blender -b --factory-startup --python-exit-code 1 --python audit_glb.py -- <in.glb> --cell 0.025
          [--height 1.8] [--grounded] [--materials 1] [--rest-only] [--tolerance 1e-5]

Prints a JSON report; exits 1 when a requested condition is not met.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from voxel_common import fail, import_glb, parse, read_glb, world_points


def main():
    parser = argparse.ArgumentParser(prog="audit_glb.py", description="Audit an exported voxel GLB in rest pose")
    parser.add_argument("asset", type=Path)
    parser.add_argument("--cell", type=float, required=True, help="smallest lattice spacing, metres")
    parser.add_argument("--height", type=float, help="expected height from the lowest to the highest point, metres")
    parser.add_argument("--grounded", action="store_true", help="require the lowest point at Blender Z=0")
    parser.add_argument("--materials", type=int, help="expected number of referenced materials")
    parser.add_argument("--rest-only", action="store_true", help="require a file without animation clips")
    parser.add_argument("--tolerance", type=float, default=1e-5, help="world-space tolerance, metres")
    args = parse(parser)
    if not math.isfinite(args.cell) or not 0 < args.tolerance < args.cell / 2:
        parser.error("use a positive --cell and a --tolerance in (0, cell/2)")
    if args.height is not None and not (math.isfinite(args.height) and args.height > 0):
        parser.error("--height must be a positive number of metres")
    asset, _ = read_glb(args.asset)
    primitives = [p for m in asset.get("meshes", []) for p in m["primitives"]]
    refs = {p.get("material") for p in primitives}
    clips = [a.get("name") for a in asset.get("animations", [])]

    objects, meshes = import_glb(args.asset, clips=False)
    for obj in objects:
        if obj.type == "ARMATURE":
            obj.data.pose_position = "REST"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    low, high = np.full(3, math.inf), np.full(3, -math.inf)
    max_error, off_grid, triangles = 0.0, [], 0
    for obj in meshes:
        points = world_points(obj, deps)
        if not np.isfinite(points).all():
            fail(f"non-finite position in {obj.name}")
        low, high = np.minimum(low, points.min(axis=0)), np.maximum(high, points.max(axis=0))
        error = float(np.abs(points - np.round(points / args.cell) * args.cell).max())
        max_error = max(max_error, error)
        if error > args.tolerance:
            off_grid.append(obj.name)
        obj.data.calc_loop_triangles()
        triangles += len(obj.data.loop_triangles)
    height = float(high[2] - low[2])
    errors = []
    if off_grid:
        errors.append("Rest vertices off the stated world lattice")
    if args.height is not None and abs(height - args.height) > args.tolerance:
        errors.append("Height differs from the requested height")
    if args.grounded and abs(low[2]) > args.tolerance:
        errors.append("Soles off ground")
    if args.materials is not None and len(refs) != args.materials:
        errors.append("Unexpected material count")
    if args.rest_only and clips:
        errors.append("Animation clips in rest-only deliverable")
    print(json.dumps(dict(
        asset=args.asset.name, bounds_blender_m=[low.tolist(), high.tolist()], height_m=height,
        max_grid_error_m=max_error, off_grid_meshes=off_grid, meshes=len(meshes), triangles=triangles,
        primitive_count=len(primitives), material_definitions=len(asset.get("materials", [])),
        referenced_materials=sum(i is not None for i in refs), implicit_default_material=None in refs,
        skins=len(asset.get("skins", [])), clips=clips, errors=errors), ensure_ascii=False, indent=2))
    if errors:
        fail(", ".join(errors))


main()
