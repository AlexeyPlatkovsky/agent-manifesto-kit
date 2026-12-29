"""A two-legged body made of rigid parts (robot, golem, giant, puppet) and chains (tail, neck, scarf).
Space of a character: X = its right, Y = where it faces, Z = up. turn = 0 faces +Y and grows to the left.
Every part is modelled around its joint: limbs hang down along -Z from the joint, the foot stands with the ankle at 0,0,0 and the toes at +Y.
For a skinned model with an armature use assets.Clip instead.
The walk with locked feet (Walk) comes from nocodehack/film-director (Apache-2.0), rewritten for Blender."""
import math
from mathutils import Matrix, Vector, Quaternion
from .timing import V, bump, clamp, ease, giant, late, rnd

T = Matrix.Translation
def R(a, axis): return Matrix.Rotation(a, 4, axis)


def aim(a, b, front):
    """Matrix of a bone that starts at a, points its -Z to b, and keeps its Y as close to `front` as it can."""
    z = (a - b); z = z.normalized() if z.length > 1e-9 else V((0, 0, 1)); y = front - z * front.dot(z)
    y = y.normalized() if y.length > 1e-6 else z.orthogonal().normalized(); x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = a; return m


def bend(root, goal, l1, l2, pole):
    """Knee or elbow of a two-bone limb. Returns (joint, end, how many metres were missing)."""
    d = goal - root; dist = d.length; full = (l1 + l2) * .9995; short = max(dist - full, 0); dist = clamp(dist, abs(l1 - l2) * 1.001 + 1e-6, full)
    u = d.normalized() if d.length > 1e-9 else V((0, 0, -1)); p = pole - u * pole.dot(u); p = p.normalized() if p.length > 1e-6 else u.orthogonal().normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist); return root + u * x + p * math.sqrt(max(l1 * l1 - x * x, 0)), root + u * dist, short


def gather(*parts):
    """Put the points of several figures and your own points into the one dictionary that pose(t) returns."""
    out = {}
    for p in parts:
        for k, v in p.items(): out[k] = {**out.get(k, {}), **v} if k.startswith("_") else Vector(v)
    return out


class Foot:
    """p = the ball of the foot on the ground (this point is locked while down), roll = heel up, turn = where the toes point, tilt = the foot leans to its right side (lying, sliding, hanging)."""
    def __init__(self, p, turn=0., roll=0., down=True, tilt=0.): self.p, self.turn, self.roll, self.down, self.tilt = Vector(p), turn, roll, down, tilt
    def matrix(self): return R(self.turn, "Z") @ R(self.tilt, "Y") @ R(-self.roll, "X")


SIZES = dict(hips=.50, thigh=.245, shin=.235, ankle=.045, hip_w=.06, waist=.10, chest=.20, neck=.03, neck_y=0., shoulder_w=.13, upper_arm=.175, forearm=.155, ball=.075)   # shares of the height


class Biped:
    """b = Biped("hero", 12, arm=1.2); b.attach("forearm.L", obj); points = b.pose(...).
    Joints: pelvis chest head, and .L .R of upper_arm forearm hand thigh shin foot. Extra sizes: leg= arm= width= multiply the usual ones."""
    def __init__(self, name, height, leg=1., arm=1., width=1., **sizes):
        s = {**SIZES, **sizes}; self.name, self.height = name, height
        for k in ("thigh", "shin", "hips"): s[k] *= leg
        for k in ("upper_arm", "forearm"): s[k] *= arm
        for k in ("hip_w", "shoulder_w"): s[k] *= width
        self.s = {k: v * height for k, v in s.items()}; self.parts = []; self.M = {}; self.short = {}; self.hinges = {}; self.turns = {}

    def hinge(self, name, joint, at, axis="X"):
        """One more joint for a jaw, a lid, a finger, a wing: it hangs on `joint` at the point `at`. Set b.turns[name] = angle, or a whole matrix if it also slides, before pose()."""
        self.hinges[name] = (joint, T(at), axis); self.turns[name] = 0.; return name

    def attach(self, joint, *objs):
        """The object is modelled in the space of the joint. Its own location and rotation at this moment stay as an offset."""
        for o in objs: o["char"] = self.name; o["hero"] = 1.; self.parts.append((joint, o, o.matrix_basis.copy()))
        return objs[0]

    def pose(self, pelvis, feet, turn=0., lean=0., roll=0., twist=0., bow=0., head=(0., 0., 0.), hands=(None, None), elbows=(None, None), wrists=(0., 0.), fit=True):
        """pelvis: point. feet: (Foot left, Foot right). lean/roll: whole body, twist/bow: chest against hips, head: (yaw, nod, tilt).
        hands: each one (local, world, weight): local is a point in chest space, world a point in the scene, weight 0..1 blends them. None = hangs. wrists: for each hand an angle against its forearm, or the direction (in chest space) in which the fingers point.
        fit lowers the pelvis so that no leg has to stretch."""
        s, M = self.s, {}; pelvis = Vector(pelvis); ankles = []
        for f in feet: ankles.append(f.p + f.matrix() @ V((0, -s["ball"], s["ankle"])))
        body = R(turn, "Z") @ R(-lean, "X") @ R(roll, "Y"); full = (s["thigh"] + s["shin"]) * .992
        if fit:
            for side, a in zip((-1, 1), ankles):
                hip = pelvis + body @ V((side * s["hip_w"], 0, 0)); flat = math.hypot(hip.x - a.x, hip.y - a.y)
                pelvis.z -= max(hip.z - (a.z + math.sqrt(max(full * full - flat * flat, .01 * full * full))), 0)
        M["pelvis"] = T(pelvis) @ body; M["chest"] = M["pelvis"] @ T((0, 0, s["waist"])) @ R(twist, "Z") @ R(-bow, "X")
        M["head"] = M["chest"] @ T((0, s["neck_y"], s["chest"] + s["neck"])) @ R(head[0], "Z") @ R(-head[1], "X") @ R(head[2], "Y")
        self.short = {}
        for i, side in enumerate("LR"):
            k = 1 if i else -1; f = feet[i]; toes = R(f.turn, "Z") @ V((0, 1, 0)); hip = M["pelvis"] @ V((k * s["hip_w"], 0, 0))
            across = body @ V((1, 0, 0)); ahead = lambda d: across.cross(d.normalized()) * 1.6 + toes * .5            # "forward" for a bone that points along d: up when the leg reaches to the front. A fixed forward turned the knee round as soon as the foot swung high
            knee, end, miss = bend(hip, ankles[i], s["thigh"], s["shin"], ahead(ankles[i] - hip) + (body @ V((k * .25, 0, 0)))); self.short["leg." + side] = miss
            M["thigh." + side] = aim(hip, knee, ahead(knee - hip)); M["shin." + side] = aim(knee, end, ahead(end - knee))
            M["foot." + side] = T(end) @ f.matrix()
            sh = M["chest"] @ V((k * s["shoulder_w"], 0, s["chest"])); reach = s["upper_arm"] + s["forearm"]
            local, world, w = hands[i] or ((k * s["shoulder_w"] * 1.15, reach * .12, s["chest"] - reach * .96), None, 0.)
            goal = M["chest"] @ Vector(local)
            if world is not None and w > 0: goal = goal.lerp(Vector(world), w)
            pole = M["chest"].to_3x3() @ Vector(elbows[i] or (k * .5, -1., -.35)); el, wr, miss = bend(sh, goal, s["upper_arm"], s["forearm"], pole)
            self.short["arm." + side] = miss; M["upper_arm." + side] = aim(sh, el, -pole); M["forearm." + side] = aim(el, wr, -pole)
            h = M["forearm." + side].copy(); h.translation = wr; k = wrists[i]
            M["hand." + side] = h @ R(k, "X") if isinstance(k, (int, float)) else aim(wr, wr + M["chest"].to_3x3() @ Vector(k), (wr - el).normalized() - pole.normalized() * .35)
        for h, (joint, at, axis) in self.hinges.items(): q = self.turns[h]; M[h] = M[joint] @ at @ (q if isinstance(q, Matrix) else R(q, axis))
        self.M = M
        for joint, o, rest in self.parts: o.matrix_world = M[joint] @ rest
        n = self.name; pts = {f"{n}.{j}": m.translation.copy() for j, m in M.items()}
        for i, side in enumerate("LR"): pts[f"{n}.ball.{side}"] = feet[i].p.copy()
        # for the checks: planted feet, weight over the feet, limbs that could not reach
        pts["_feet"] = {f"{n}.{side}": (feet[i].down, feet[i].p.copy()) for i, side in enumerate("LR")}; pts["_balance"] = {n: self.balance(feet)}; pts["_short"] = {f"{n}.{k}": v for k, v in self.short.items()}; return pts

    def balance(self, feet):
        """(centre of mass, support points, both feet down). Rough: most of the weight sits in chest and pelvis."""
        m = self.M; com = m["pelvis"].translation * .35 + m["chest"].translation * .45 + m["head"].translation * .1 + (m["shin.L"].translation + m["shin.R"].translation) * .05
        return com, [f.p.copy() for f in feet if f.down], all(f.down for f in feet)


class Walk:
    """The feet come first, the body follows them. steps: [("L", lift, land, (x, y), turn)] in seconds and metres.
    A planted foot never moves. The body is lowest shortly after a landing and moves over the foot that stands. All delays grow with the size."""
    def __init__(self, height, stand, steps, hips=None, ground=lambda x, y: 0., lift=.055, drop=.022, sway=.018):
        self.h, self.k, self.ground = height, giant(height), ground; self.steps = sorted(steps, key=lambda s: s[1]); self.hips = hips or height * .5
        self.stand = stand; self.up, self.dip, self.side = lift * height, drop * height, sway * height
        self.mid = late(self._middle, 0, .16 * self.k)

    def _spot(self, xy): return V((xy[0], xy[1], self.ground(*xy)))

    def foot(self, side, t):
        x, y, turn = self.stand[side]; p = self._spot((x, y)); roll = 0.; k = self.k
        for who, a, b, xy, tn in self.steps:
            if who != side: continue
            q = self._spot(xy)
            if t >= b: p, turn = q, tn; roll = 0.; continue
            roll = .55 * ease(t, a - .10 * k, a)
            if t <= a: break
            x = (t - a) / (b - a); go = ease(x, 0, .94); z = math.sin(math.pi * x ** 1.45) * self.up * (.6 + .4 * clamp((q - p).length / (.4 * self.h)))   # slow up, fast down
            return Foot(p.lerp(q, go) + V((0, 0, z)), turn + (tn - turn) * go, .55 * (1 - ease(x, 0, .55)) - .22 * ease(x, .4, .75) * (1 - ease(x, .85, 1)), False)
        return Foot(p, turn, roll, True)

    def feet(self, t): return self.foot("L", t), self.foot("R", t)
    def _middle(self, t):
        a, b = self.feet(t); return (a.p + b.p) * .5 - V((0, 0, min(max(a.p.z, 0), max(b.p.z, 0))))
    def landings(self): return [(b, side, self._spot(xy)) for side, a, b, xy, _ in self.steps]
    def dropped(self, t): return sum(bump((t - b - .10 * self.k) / (.10 * self.k)) for _, a, b, _, _ in self.steps)
    def swayed(self, t): return sum((1 if s == "L" else -1) * bump((t - (a + b) / 2) / (.5 * (b - a))) for s, a, b, _, _ in self.steps)       # + = over the right foot
    def turned(self, t): a, b = self.feet(t); return (a.turn + b.turn) / 2
    def pelvis(self, t):
        m = self.mid(t); right = R(self.turned(t), "Z") @ V((1, 0, 0)); z = self.ground(m.x, m.y) + self.hips - self.dip * self.dropped(t)
        return V((m.x, m.y, z)) + right * self.side * self.swayed(t)


def stride(height, start, heading, count, begin, step=None, length=None, width=None, seed=0, first="L"):
    """Footsteps on a straight line: returns (stand, steps) for Walk. step = seconds per step, by default what physics says for this height.
    No two steps are the same, and the last one closes the legs."""
    k = giant(height); step = step or .52 * k; length = length or .38 * height; width = width or .13 * height
    f, r = R(heading, "Z") @ V((0, 1, 0)), R(heading, "Z") @ V((1, 0, 0)); o = V((*start[:2], 0)); at = lambda d, side: tuple((o + f * d + r * width * (.5 if side == "R" else -.5))[:2])
    stand = {s: (*at(0, s), heading) for s in "LR"}; steps = []; t = begin; d = 0.; side = first
    for i in range(count):
        n = .92 + .16 * rnd(seed, i); d += length * n * (.55 if i == 0 else 1) if i < count - 1 else 0
        steps.append((side, t, t + step * .78 * n, at(d + (.02 * height if i == count - 1 else 0), side), heading + .05 * (rnd(seed, i, 1) - .5))); t += step * n; side = "R" if side == "L" else "L"
    return stand, steps


class Chain:
    """Tail, neck, trunk, scarf: n links, each one repeats the direction of the link before it a little later. attach(i, obj): modelled along -Z from its joint."""
    def __init__(self, name, lengths): self.name, self.lengths, self.parts, self.M = name, lengths, [], {}
    def attach(self, i, obj, char=None): obj["char"] = char or self.name; obj["hero"] = 1.; self.parts.append((i, obj, obj.matrix_basis.copy())); return obj

    def pose(self, t, root, direction, delay, up=(0, 0, 1), floor=None):
        """root(t) -> point where it starts, direction(t, i) -> where link i wants to point. Link i uses the time t - i * delay."""
        p = Vector(root(t)); pts = {}; M = []
        for i, l in enumerate(self.lengths):
            d = Vector(direction(t - i * delay, i)).normalized(); q = p + d * l
            if floor is not None and q.z < floor: q.z = floor; q = p + (q - p).normalized() * l
            M.append(aim(p, q, Vector(up))); pts[f"{self.name}.{i}"] = p.copy(); p = q
        pts[f"{self.name}.tip"] = p; self.M = {f"{self.name}.{i}": m for i, m in enumerate(M)}
        for i, o, rest in self.parts: o.matrix_world = M[i] @ rest
        return pts


class Skin:
    """One living skin over the joints, for animals and monsters: rigid parts show their seams as soon as they bend.
    1. put the figure into a calm rest pose: arms away from the body, joints half bent, then skin = Skin("beast", body, tail)
    2. model everything where it stands in that pose: skin.melt("hide", parts, material) turns rough overlapping parts into one mesh; skin.add(obj) lets any other mesh follow, skin.add(obj, at=point) moves a horn or a plate as one piece
    3. in pose(t), after body.pose(...) and tail.pose(...): skin.pose()
    Every point follows the bones near it. The attribute "rest" keeps its place in the rest pose, for masks (on="rest")."""
    def __init__(self, char, body, *chains, **tips):
        self.char, self.rigs, self.sets = char, (body, *chains), []; self.rest = self._now(); s = body.s; tip = dict(pelvis=(0, 0, s["waist"]), chest=(0, s["neck_y"], s["chest"] + s["neck"]), head=(0, s["ball"], s["neck"]), upper_arm=(0, 0, -s["upper_arm"]), forearm=(0, 0, -s["forearm"]), hand=(0, 0, -s["ball"] * .8), thigh=(0, 0, -s["thigh"]), shin=(0, 0, -s["shin"]), foot=(0, s["ball"], -s["ankle"] * .5)); tip.update(tips)      # tips: head=(0, 9, 3) says where a bone ends, in the space of its joint
        self.bones = [(j, m.translation.copy(), m @ V(tip[j.split(".")[0]])) for j, m in body.M.items() if j.split(".")[0] in tip] + [(f"{c.name}.{i}", c.M[f"{c.name}.{i}"].translation.copy(), c.M[f"{c.name}.{i}"] @ V((0, 0, -l))) for c in chains for i, l in enumerate(c.lengths)]
        self.order = list(self.rest); self.thick = None

    def bone(self, joint, a, b): self.bones.append((joint, Vector(a), Vector(b)))
    def _now(self): return {k: m.copy() for r in self.rigs for k, m in r.M.items()}

    def _far(self, co):
        import numpy as np; co = np.asarray(co, "f8"); D = np.full((len(self.order), len(co)), 1e9)
        for j, a, b in self.bones:
            a, d = np.array(a), np.array(b - a); u = np.clip(((co - a) @ d) / (d @ d), 0, 1); k = self.order.index(j); D[k] = np.minimum(D[k], np.linalg.norm(co - a - u[:, None] * d, axis=1))
        return D

    def measure(self, co):
        """How thick the body is round every bone. Without it a thin arm would pull the flank of a thick chest along like a wing."""
        import numpy as np; D = self._far(co); r = np.ones(len(self.order))
        for _ in range(4): near = (D / r[:, None]).argmin(0); r = np.array([np.median(D[k, near == k]) if (near == k).sum() > 8 else r[k] for k in range(len(r))])
        self.thick = r

    def weights(self, co, hard=6.):
        import numpy as np; D = self._far(co); D = D / self.thick[:, None] if self.thick is not None else D; D = np.where(self._near()[D.argmin(0)].T, D, 1e9)
        w = (D.min(0) / np.maximum(D, 1e-6)) ** hard; w[w < .03] = 0; return w / w.sum(0)

    def add(self, o, at=None, joint=None, hard=6.):
        """at = the whole object takes the weights of this one point. joint = it follows one joint only (teeth, eyes)."""
        import bpy, numpy as np; bpy.context.view_layer.update(); me = o.data; me.transform(o.matrix_world); o.matrix_world = Matrix(); n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if joint: w = np.zeros((len(self.order), n)); w[self.order.index(joint)] = 1
        elif at is not None: w = np.repeat(self.weights([tuple(at)], hard), n, 1)
        else: w = self.weights(co, hard)
        a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", co.ravel()); use = [k for k in range(len(self.order)) if w[k].any()]
        self.sets.append((o, np.c_[co, np.ones(n)], [(self.order[k], w[k]) for k in use])); o["char"] = self.char; o["hero"] = 1.; return o

    def melt(self, name, parts, m, voxel=.3, smooth=6, bumps=None, line=True, width=1., crease=180., hard=6., folds=0.):
        """parts: closed overlapping meshes, already in place; they are used up. voxel = size of the finest detail in metres. bumps = function(point, normal) -> metres outwards: scales, folds, wrinkles.
        folds = size in metres of the hollows between muscles: they are written into the attribute "fold" (about .05 and more = a crease), so that mat(over=[(named("fold", .06), dark)]) draws them as lines."""
        import bpy, bmesh, numpy as np; from .look import ink; bpy.context.view_layer.update(); bm = bmesh.new()
        for o in parts: k = o.data; k.transform(o.matrix_world); bm.from_mesh(k); bpy.data.objects.remove(o)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); r = o.modifiers.new("melt", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.adaptivity = 0.
        if smooth: q = o.modifiers.new("smooth", "SMOOTH"); q.factor = .5; q.iterations = smooth
        bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = new; bpy.data.meshes.remove(me); new.name = name; new.materials.clear(); new.materials.append(m)
        if bumps:
            move = [v.co + v.normal * bumps(v.co, v.normal) for v in new.vertices]
            for v, c in zip(new.vertices, move): v.co = c
        co = np.empty(len(new.vertices) * 3, "f4"); new.vertices.foreach_get("co", co); co = co.reshape(-1, 3); e = np.empty(len(new.edges) * 2, "i4"); new.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T; nrm = np.empty(len(co) * 3, "f4"); new.vertices.foreach_get("normal", nrm); deg = np.bincount(np.r_[a, b], minlength=len(co))[:, None]; far = co.astype("f8")
        for _ in range(round(1.3 / voxel * folds) if folds else 0): add = np.zeros_like(far); np.add.at(add, a, far[b]); np.add.at(add, b, far[a]); far = add / deg
        if folds: d = new.attributes.new("fold", "FLOAT", "POINT"); d.data.foreach_set("value", (((far - co) * nrm.reshape(-1, 3)).sum(1) / folds).astype("f4"))
        if self.thick is None: self.measure(co)
        new.shade_smooth(); self.add(o, hard=hard)
        if line: ink(o, width=width, crease=crease)
        return o

    def _near(self):
        """Which joints may share a point: at most two steps apart in the skeleton. So a claw that hangs beside the thigh never sticks to it."""
        import numpy as np
        if not hasattr(self, "_ok"):
            n = len(self.order); A = np.eye(n, dtype=bool)
            for k, j in enumerate(self.order):
                if (p := self._parent(j)) in self.rest: i = self.order.index(p); A[k, i] = A[i, k] = True
            self._ok = (A.astype(int) @ A.astype(int)) > 0
        return self._ok

    def _parent(self, j):
        up = dict(chest="pelvis", head="chest", upper_arm="chest", forearm="upper_arm", hand="forearm", thigh="pelvis", shin="thigh", foot="shin"); a, _, b = j.partition(".")
        if a in up: return up[a] + ("." + b if up[a] + "." + b in self.rest else "")
        return f"{a}.{int(b) - 1}" if b.isdigit() and int(b) else ("pelvis" if "pelvis" in self.rest and j != "pelvis" else None)

    def pose(self):
        """Dual quaternions: the turns are mixed, not the points, so a bent or twisted limb keeps its thickness."""
        import numpy as np; now = self._now(); real, dual = {}, {}
        for k in self.order:
            m = now[k] @ self.rest[k].inverted(); q = m.to_quaternion(); p = self._parent(k)
            if p in real and np.dot(real[p], q) < 0: q = -q
            t = m.translation; d = Quaternion((0, *t)) @ q; real[k], dual[k] = np.array(q), np.array(d) * .5
        for o, co, ws in self.sets:
            r = np.zeros((len(co), 4)); d = np.zeros((len(co), 4))
            for j, w in ws: r += w[:, None] * real[j]; d += w[:, None] * dual[j]
            n = 1 / np.linalg.norm(r, axis=1, keepdims=True); r *= n; d *= n; w0, v, dw, dv = r[:, :1], r[:, 1:], d[:, :1], d[:, 1:]; c = co[:, :3]
            out = c + 2 * np.cross(v, np.cross(v, c) + w0 * c) + 2 * (w0 * dv - dw * v + np.cross(v, dv)); o.data.vertices.foreach_set("co", out.astype("f4").ravel()); o.data.update()
