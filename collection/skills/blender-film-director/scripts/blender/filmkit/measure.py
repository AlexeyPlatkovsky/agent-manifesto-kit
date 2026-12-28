"""Numbers for the checks. Everything is measured from the real scene, without drawing a picture."""
import bpy, math
from mathutils import Vector


class Contact:
    """At this beat the point must touch the surface of the object: Contact("hit", "hero.hand.R", ["bell"], gap=.4). gap = metres between the point and the surface,
    usually the radius of the fist. early = seconds before the beat when it must still be clearly away."""
    def __init__(self, beat, point, objects, gap=.2, slack=.15, early=.12): self.beat, self.point, self.objects, self.gap, self.slack, self.early = beat, point, [objects] if isinstance(objects, str) else list(objects), gap, slack, early


def distance(point, names, dg):
    """Distance to the nearest surface, negative inside."""
    best = None
    for n in names:
        o = bpy.data.objects[n].evaluated_get(dg)
        if not o.data or not len(o.data.polygons): continue
        inv = o.matrix_world.inverted(); ok, q, normal, _ = o.closest_point_on_mesh(inv @ point)
        if ok:
            w = o.matrix_world @ q; d = (point - w).length * (1 if (inv @ point - q).dot(normal) >= 0 else -1)
            if best is None or abs(d) < abs(best): best = d
    return best


def cast(dg, origin, direction, far=1e5):
    """First solid thing on a line: (object or None, distance, seen from its inside). Dust and flying pieces do not count."""
    o, gone = Vector(origin), 0.; d = Vector(direction).normalized()
    for _ in range(12):
        ok, p, n, _, ob, _ = bpy.context.scene.ray_cast(dg, o, d, distance=far - gone)
        if not ok: return None, far, False
        gone += (p - o).length
        if not ob.get("fx") and not ob.hide_render: return ob, gone, n.dot(d) > .05
        o = p + d * .01; gone += .01
    return None, far, False


def view(cam, size):
    """Function: world point -> (x, y, depth) with x, y from 0 to 1, 0,0 = left bottom."""
    m = cam.matrix().inverted(); a = size[0] / size[1]
    def f(p): q = m @ Vector(p); z = max(-q.z, 1e-6); return .5 + q.x / z * cam.lens / 36, .5 + q.y / z * cam.lens / 36 * a, -q.z
    return f


def look_around(dg, cam, size, points, subject, refs):
    """What the camera sees in this frame: is the subject visible, how big are known things, is there something near, middle and far."""
    see = view(cam, size); out = {}
    if subject:
        p = points[subject]; x, y, z = see(p); who = subject.split(".")[0]; ob, d, _ = cast(dg, cam.pos, p - cam.pos); far = (p - cam.pos).length
        mine = ob is not None and (ob.get("char") == who or ob.name.split(".")[0] == who); out["subject"] = dict(inside=bool(z > 0 and .02 < x < .98 and .02 < y < .98), blocked=ob.name if ob and not mine and d < far * .97 else None, x=x, y=y, far=far)
    known = []
    for name, kind, h in refs:
        o = bpy.data.objects[name]; b = o.matrix_world.translation; x, y, z = see(b); top = see(b + Vector((0, 0, h)))
        if z > .1 and top[2] > .1 and -.05 < x < 1.05 and (0 < y < 1 or 0 < top[1] < 1): known.append((kind, round(abs(top[1] - y), 4)))
    out["refs"] = sorted(known, key=lambda k: -k[1])[:4]; m = cam.matrix().to_3x3(); a = size[0] / size[1]; base = out.get("subject", {}).get("far") or 20.; n = [0, 0, 0]; inside = {}
    for i in range(24):                                        # 336 lines of sight; far enough apart to be quick, close enough to meet a lamp post
        for j in range(14):
            d = m @ Vector((((i + .5) / 24 - .5) * 36 / cam.lens, ((j + .5) / 14 - .5) * 36 / cam.lens / a, -1)); ob, far, back = cast(dg, cam.pos, d); inside.update({ob.name: inside.get(ob.name, 0) + 1} if back else {}); n[0 if far < base * .55 else 1 if far < base * 1.6 else 2] += 1
    out["depth"] = [round(k / 336, 3) for k in n]; out["inside"] = next((k for k, v in inside.items() if v > 112), None); return out
