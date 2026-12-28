"""Render a GLB from the turnaround angles, the same way for every source, for comparison boards.

  blender -b --factory-startup --python-exit-code 1 --python render_model_views.py -- <in.glb> <out_dir>
          [--yaw 0] [--height 0] [--game-ppm 120] [--game-elevation 30] [--game-azimuth -45]

--yaw turns the model about the vertical axis (degrees) so that it faces -Y; some generators face another way.
--height > 0 scales the model to that height; 0 keeps the file's own size (it must already be in metres).
--game-* describe the orthographic game camera: pixels per metre, elevation, azimuth (0 front, -45 front-left).
Writes front.png, left.png (the character faces left in the image), back.png, iso.png (3/4 front-left, 30 degrees
elevation), game.png (the game camera at its real size) and stats.json. Clips in the file are left out.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from voxel_common import aim, fail, frame_size, import_glb, neutral_studio, parse, view_direction, world_bounds

PX_PER_METRE = 520
MARGIN = 1.15
MAX_SIDE = 8192


def main():
    parser = argparse.ArgumentParser(prog="render_model_views.py", description="Render the turnaround views of a GLB")
    parser.add_argument("asset", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--yaw", type=float, default=0, help="degrees about the vertical axis")
    parser.add_argument("--height", type=float, default=0, help="scale to this height in metres; 0 keeps the size")
    parser.add_argument("--game-ppm", type=float, default=120, help="pixels per metre of the game camera")
    parser.add_argument("--game-elevation", type=float, default=30)
    parser.add_argument("--game-azimuth", type=float, default=-45)
    args = parse(parser)
    if not all(math.isfinite(v) for v in (args.yaw, args.height, args.game_ppm, args.game_elevation, args.game_azimuth)) \
            or args.height < 0 or args.game_ppm <= 0:
        parser.error("--height must be 0 or more, --game-ppm more than 0")

    objects, meshes = import_glb(args.asset, clips=False)
    scene = bpy.context.scene
    pivot = bpy.data.objects.new("pivot", None)
    scene.collection.objects.link(pivot)
    for obj in objects:
        if obj.parent is None:
            obj.parent = pivot
    pivot.rotation_euler = (0, 0, math.radians(args.yaw))
    bpy.context.view_layer.update()
    low, high = world_bounds(meshes)
    if args.height > 0:
        if high.z - low.z <= 0:
            fail("the model has no height to scale")
        pivot.scale = [args.height / (high.z - low.z)] * 3
        bpy.context.view_layer.update()
        low, high = world_bounds(meshes)
    centre = (low + high) / 2
    pivot.location = (-centre.x, -centre.y, -low.z)
    bpy.context.view_layer.update()
    low, high = world_bounds(meshes)
    size = high - low

    target = Vector((0, 0, size.z / 2))
    views = [("front", 0, 0), ("left", 90, 0), ("back", 180, 0), ("iso", -45, 30),
             ("game", args.game_azimuth, args.game_elevation)]
    # One frame for all views, so that they can be laid side by side. It grows for a figure wider than tall.
    side = max(size.z * MARGIN, *(frame_size(low, high, target, view_direction(a, e)) * 1.02 for _, a, e in views))
    if side * max(PX_PER_METRE, args.game_ppm) > MAX_SIDE:
        fail(f"the model is {size.z:.2f} m tall and {max(size.x, size.y):.2f} m wide: apply its scale in metres, "
             "or pass --height")

    camera, colour = neutral_studio(meshes)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, azimuth, elevation in views:
        aim(camera, target, view_direction(azimuth, elevation), side)
        pixels = max(4, round(side * (args.game_ppm if name == "game" else PX_PER_METRE)))
        scene.render.resolution_x = scene.render.resolution_y = pixels
        scene.render.filepath = str((args.out_dir / f"{name}.png").resolve())
        bpy.ops.render.render(write_still=True)

    for obj in meshes:
        obj.data.calc_loop_triangles()
    stats = {
        "file_bytes": args.asset.stat().st_size,
        "meshes": len(meshes),
        "triangles": sum(len(o.data.loop_triangles) for o in meshes),
        "vertices": sum(len(o.data.vertices) for o in meshes),
        "materials": len({m.name for o in meshes for m in o.data.materials if m}),
        "textures": [(i.name, list(i.size)) for i in bpy.data.images if i.type == "IMAGE" and i.size[0] > 0],
        "armature_bones": sum(len(o.data.bones) for o in objects if o.type == "ARMATURE"),
        "size_m": [round(v, 3) for v in size],
        "frame_m": round(side, 3),
        "colour_shown_as": colour,
    }
    (args.out_dir / "stats.json").write_text(json.dumps(stats, indent=2))
    print("VIEWS_OK", json.dumps(stats))


main()
