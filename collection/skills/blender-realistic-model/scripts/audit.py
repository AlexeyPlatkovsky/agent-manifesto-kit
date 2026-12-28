"""Read-only Blender audit. Run in a background process on a trusted project."""
import argparse
import json
import sys
from pathlib import Path
import bpy

cli = argparse.ArgumentParser()
cli.add_argument("--report", required=True, type=Path)
cli.add_argument("--collection", help="Exact collection name, including nested objects")
cli.add_argument("--rig", help="Armature object with an active action")
cli.add_argument("--root", help="Root bone name")
cli.add_argument("--period", type=int, help="Frame intervals from scene start to duplicate endpoint")
cli.add_argument("--contacts", type=Path, help="JSON list of [bone, first, last] inclusive stance windows")
a = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
motion = any(x is not None for x in (a.rig, a.root, a.period, a.contacts))
if motion and (not a.rig or not a.root or a.period is None or a.period < 1):
    cli.error("Supply --rig, --root and positive --period together")
scene = bpy.context.scene
obs = list(bpy.data.collections[a.collection].all_objects if a.collection else scene.objects)
dg = bpy.context.evaluated_depsgraph_get()
data = dict(scene=scene.name, collection=a.collection, frame=scene.frame_current,
            fps=scene.render.fps / scene.render.fps_base, triangles=0, vertices=0,
            curves=0, meshes=[], rigs={}, actions=sorted(x.name for x in bpy.data.actions),
            images=[], materials=[])
mats = set()
for obj in obs:
    ev = obj.evaluated_get(dg)
    if obj.type == 'ARMATURE':
        ad = obj.animation_data
        data['rigs'][obj.name] = dict(bones=len(obj.data.bones),
            active=ad.action.name if ad and ad.action else None)
    elif ev.type == 'CURVES':
        data['curves'] += len(ev.data.curves)
    elif ev.type == 'MESH':
        mesh = ev.data
        mesh.calc_loop_triangles()
        n = len(mesh.loop_triangles)
        data['triangles'] += n
        data['vertices'] += len(mesh.vertices)
        mats.update(m.name for m in mesh.materials if m)
        data['meshes'].append(dict(name=obj.name, triangles=n, uv=len(mesh.uv_layers)))
data['materials'] = sorted(mats)
for im in bpy.data.images:
    if im.source in {'FILE', 'TILED', 'SEQUENCE'}:
        data['images'].append(dict(name=im.name, size=list(im.size),
            packed=bool(im.packed_files), tiles=len(im.tiles), available=bool(im.size[0] and im.size[1])))
if motion:
    rig = scene.objects[a.rig]
    start = scene.frame_start
    end = start+a.period
    windows = json.loads(a.contacts.read_text()) if a.contacts else []
    for bone, first, last in windows:
        if bone not in rig.pose.bones or not start <= first < last <= end:
            cli.error("Invalid contact interval for "+bone)
    original = scene.frame_current
    original_sub = scene.frame_subframe
    anchors = {}
    drift = [0.0]*len(windows)
    try:
        for frame in range(start,end+1):
            scene.frame_set(frame)
            ev = rig.evaluated_get(dg)
            bones = ev.pose.bones
            if frame in (start,end):
                root = (ev.matrix_world @ bones[a.root].matrix).translation.copy()
                pose = {b.name: ev.matrix_world @ b.matrix for b in bones}
                if frame == start:
                    initial = pose
                    origin = root
            for i,(name,first,last) in enumerate(windows):
                if first <= frame <= last:
                    tip = ev.matrix_world @ bones[name].tail
                    anchors.setdefault(i,tip.copy())
                    drift[i] = max(drift[i],(tip-anchors[i]).length)
        travel = root-origin
        data['motion'] = dict(period=a.period,travel=list(travel),
            max_endpoint_position_error=max(((pose[n].translation-initial[n].translation)-travel).length for n in pose),
            max_endpoint_angle_rad=max(initial[n].to_quaternion().rotation_difference(pose[n].to_quaternion()).angle
                                       if initial[n].to_quaternion().dot(pose[n].to_quaternion())>=0 else
                                       initial[n].to_quaternion().rotation_difference(-pose[n].to_quaternion()).angle for n in pose),
            stance_drift=[dict(window=w,max_distance=d) for w,d in zip(windows,drift)])
    finally:
        scene.frame_set(original,subframe=original_sub)
with a.report.open("x",encoding="utf-8") as stream:
    json.dump(data,stream,ensure_ascii=False,indent=2)
print("Audit",a.report,data["triangles"],"mesh triangles")
