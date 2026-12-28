"""Project evaluated object origins or bone endpoints into a matched reference crop."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view

parser = argparse.ArgumentParser()
parser.add_argument('--spec', required=True, type=Path)
parser.add_argument('--report', required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
spec = json.loads(args.spec.read_text(encoding='utf-8'))
scene = bpy.context.scene
if 'frame' in spec:
    scene.frame_set(spec['frame'])
dg = bpy.context.evaluated_depsgraph_get()
cam = (scene.objects[spec['camera']] if 'camera' in spec else scene.camera).evaluated_get(dg)
if cam.data.type not in {'ORTHO','PERSP'}:
    parser.error('Use an orthographic or perspective camera')
w,h = spec['image_px']
r = scene.render
aspect = (r.resolution_x*r.pixel_aspect_x)/(r.resolution_y*r.pixel_aspect_y)
if w<=0 or h<=0 or abs(aspect*h/w-1)>.002 or r.use_border:
    parser.error('Match the full camera aspect ratio to the reference crop and disable render borders')
x0,y0,x1,y1 = spec['subject_box_px']
diag = math.hypot(x1-x0,y1-y0)
if x1<=x0 or y1<=y0 or not spec['points']:
    parser.error('Check the subject box and landmark list')
rows = []
for point in spec['points']:
    ob = scene.objects[point['object']].evaluated_get(dg)
    if 'bone' in point:
        bone = ob.pose.bones[point['bone']]
        pos = ob.matrix_world @ {'head':bone.head,'tail':bone.tail}[point.get('end','head')]
    else:
        pos = ob.matrix_world.translation
    view = world_to_camera_view(scene,cam,pos)
    px = [w*view.x,h*(1-view.y)]
    delta = [px[i]-point['xy'][i] for i in (0,1)]
    inside = 0<=view.x<=1 and 0<=view.y<=1 and cam.data.clip_start<=view.z<=cam.data.clip_end
    rows.append(dict(label=point['label'], projected_px=px, delta_px=delta,
                     error_fraction=math.hypot(*delta)/diag,inside_frame=inside))
result = dict(camera=cam.name,frame=scene.frame_current,
              rms_fraction=math.sqrt(sum(row['error_fraction']**2 for row in rows)/len(rows)),
              outside=sum(not row['inside_frame'] for row in rows),
              points=sorted(rows,key=lambda row:-row['error_fraction']))
with args.report.open('x',encoding='utf-8') as stream:
    json.dump(result,stream,ensure_ascii=False,indent=2)
print('Landmark RMS / subject diagonal',result['rms_fraction'],'outside',result['outside'])
