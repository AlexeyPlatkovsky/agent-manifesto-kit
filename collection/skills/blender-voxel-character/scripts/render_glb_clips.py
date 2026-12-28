"""Render every animation of a GLB as evenly spaced frames, to see how the parts bend.

  blender -b --factory-startup --python-exit-code 1 --python render_glb_clips.py -- <in.glb> <out_dir> [frames per clip, 5]

Writes <clip>_<i>.png (500 px, 3/4 front-left, white background, one scale for all clips) and clips.json with the files,
the time and the world bounds of each frame. Join the frames with join_clip_frames.py outside Blender: Blender's
Python has no Pillow.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from voxel_common import IMPORT_FPS, aim, fail, frame_size, import_glb, neutral_studio, parse, read_glb, view_direction, world_bounds


def default_pose(objects):
    pose = {o.name: o.matrix_basis.copy() for o in objects}
    bones = {(o.name, pb.name): pb.matrix_basis.copy() for o in objects if o.type == "ARMATURE" for pb in o.pose.bones}
    return pose, bones


def main():
    parser = argparse.ArgumentParser(prog="render_glb_clips.py", description="Render the clips of a GLB as frames")
    parser.add_argument("asset", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("frames", type=int, nargs="?", default=5, help="frames per clip")
    args = parse(parser)
    if args.frames < 1:
        parser.error("frames per clip must be 1 or more")
    asset, _ = read_glb(args.asset)
    if not asset.get("animations"):
        fail(f"{args.asset.name} has no animation clips")

    objects, meshes = import_glb(args.asset, clips=False)
    pose, bones = default_pose(objects)
    low, high = world_bounds(meshes)
    height = high.z - low.z

    objects, meshes = import_glb(args.asset)
    scene = bpy.context.scene
    # The importer puts each clip on an NLA track named after it. One action may hold a slot per object, so take the
    # slot from the object's own strip: the first slot can belong to a lantern and not to the rig.
    clips = {}
    for owner in objects:
        data = owner.animation_data
        for track in list(data.nla_tracks) if data else []:
            for strip in track.strips:
                clips.setdefault(track.name, []).append((owner, strip.action, getattr(strip, "action_slot", None)))
            data.nla_tracks.remove(track)
    order = [a.get("name") for a in asset["animations"]]
    names = sorted(clips, key=lambda n: order.index(n) if n in order else len(order))

    def show(name, frame):
        for obj in objects:  # a channel that this clip does not have keeps the default pose, not the last clip's
            if obj.animation_data:
                obj.animation_data.action = None
            obj.matrix_basis = pose[obj.name]
            for pb in obj.pose.bones if obj.type == "ARMATURE" else []:
                pb.matrix_basis = bones[obj.name, pb.name]
        for owner, action, slot in clips[name]:
            owner.animation_data.action = action
            if slot is not None:
                owner.animation_data.action_slot = slot
        scene.frame_set(int(frame // 1), subframe=frame % 1)

    direction = view_direction(-45, 30)
    shots, side = {}, height * 2.3 / 1.8
    for name in names:
        start = min(action.frame_range[0] for _, action, _ in clips[name])
        end = max(action.frame_range[1] for _, action, _ in clips[name])
        shots[name] = []
        for i in range(args.frames):
            frame = start + (end - start) * i / max(1, args.frames - 1)
            show(name, frame)
            low, high = world_bounds(meshes)
            target = (low + high) / 2
            target.z = max(target.z, height / 2)
            side = max(side, frame_size(low, high, target, direction) * 1.02)
            shots[name].append((frame, low, high, target))

    camera, _ = neutral_studio(meshes)
    scene.render.resolution_x = scene.render.resolution_y = 500
    args.out_dir.mkdir(parents=True, exist_ok=True)
    report, used = [], set()
    for name in names:
        stem = base = re.sub(r"[^\w.-]+", "_", name) or "clip"
        number = 2
        while stem.casefold() in used:  # Walk and walk are one file name on macOS and Windows
            stem, number = f"{base}-{number}", number + 1
        used.add(stem.casefold())
        frames = []
        for i, (frame, low, high, target) in enumerate(shots[name]):
            show(name, frame)
            aim(camera, target, direction, side)
            file = f"{stem}_{i}.png"
            scene.render.filepath = str((args.out_dir / file).resolve())
            bpy.ops.render.render(write_still=True)
            frames.append(dict(file=file, seconds=round(frame / IMPORT_FPS, 4),
                               low_m=[round(v, 4) for v in low], high_m=[round(v, 4) for v in high]))
        report.append(dict(name=name, frames=frames))
        print("CLIP_OK", name, frames[0]["seconds"], frames[-1]["seconds"])
    (args.out_dir / "clips.json").write_text(json.dumps(dict(asset=args.asset.name, clips=report), indent=2, ensure_ascii=False))
    missing = [n for n in order if n and n not in clips]
    if missing:
        fail("clips not rendered: " + ", ".join(missing))


main()
