"""Building blocks: simple meshes, things of a known size (they tell the viewer how big the hero is), dust and flying pieces.
Everything takes metres. Meshes are made without bpy.ops, so it is quick and has no hidden state."""
import bpy, bmesh, math
from mathutils import Euler, Matrix, Vector
from .timing import G, V, clamp, ease, rnd
from .look import _N, ink, mat, set_input

T = Matrix.Translation


def put(name, bm, *mats, at=(0, 0, 0), smooth=False, line=True, width=1., crease=None):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.location = at; bpy.context.scene.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    if smooth: me.shade_smooth()
    if line: ink(o, width=width, crease=crease)
    return o


def _cube(bm, size, at, m=0, bevel=0., rot=None):
    M = T(at) @ (rot or Matrix()) @ Matrix.Diagonal((*size, 1)); v = bmesh.ops.create_cube(bm, size=1, matrix=M)["verts"]; f = {x for a in v for x in a.link_faces}
    for x in f: x.material_index = m
    if bevel: 
        for x in bmesh.ops.bevel(bm, geom=list({e for a in v for e in a.link_edges}), offset=bevel, segments=1, affect="EDGES")["faces"]: x.material_index = m


def box(name, size, m, at=(0, 0, 0), center=(0, 0, 0), bevel=0., **k):
    """center moves the mesh against its own origin: a limb that hangs from its joint has center=(0, 0, -length / 2)."""
    bm = bmesh.new(); _cube(bm, size, center, 0, bevel); return put(name, bm, m, at=at, **k)
def boxes(name, parts, *mats, at=(0, 0, 0), **k):
    """Many boxes in one mesh: parts = [(size, center, material index, bevel)]."""
    bm = bmesh.new()
    for p in parts: _cube(bm, p[0], p[1], p[2] if len(p) > 2 else 0, p[3] if len(p) > 3 else 0.)
    return put(name, bm, *mats, at=at, **k)
def tube(name, r1, r2, length, m, at=(0, 0, 0), start=(0, 0, 0), seg=20, **k):
    """A cone or cylinder that hangs from `start` along -Z. r1 = radius at the start."""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r2, radius2=r1, depth=length, matrix=T(Vector(start) - V((0, 0, length / 2)))); return put(name, bm, m, at=at, smooth=False, **k)
def ball(name, size, m, at=(0, 0, 0), center=(0, 0, 0), seg=28, **k):
    s = size if isinstance(size, (tuple, list)) else (size,) * 3; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1, matrix=T(center) @ Matrix.Diagonal((*s, 1))); return put(name, bm, m, at=at, smooth=True, **k)
def loft(name, rings, m, at=(0, 0, 0), seg=24, power=2., **k):
    """A body from slices: rings = [(z, half width x, half depth y, offset x, offset y)] from bottom to top. power 2 = oval, 4 = rounded box. For torsos, limbs, helmets, tails."""
    bm = bmesh.new(); loops = []
    for r in rings:
        z, a, b, ox, oy = (*r, 0., 0.)[:5]; c = []
        for i in range(seg): s = 2 * math.pi * i / seg; cs, sn = math.cos(s), math.sin(s); q = (abs(cs) ** power + abs(sn) ** power) ** (-1 / power); c.append(bm.verts.new((ox + a * cs * q, oy + b * sn * q, z)))
        loops.append(c)
    for a, b in zip(loops, loops[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(loops[0][::-1]); bm.faces.new(loops[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return put(name, bm, m, at=at, smooth=power < 3.5, **k)      # boxy bodies stay flat: smooth light on flat walls gives striped shadows
def slab(name, outline, thick, m, face="front", center=(0, 0, 0), bevel=0., **k):
    """A plate cut out of a drawing: outline = [(a, b)] around its edge. face "front": a = X, b = Z, "side": a = Y, b = Z, "top": a = X, b = Y. Armour, fins, signs, wings: anything a box can't give."""
    bm = bmesh.new(); put3 = dict(front=lambda a, b, t: (a, t, b), side=lambda a, b, t: (t, a, b), top=lambda a, b, t: (a, b, t))[face]; q = [[bm.verts.new(V(center) + V(put3(a, b, s * thick / 2))) for a, b in outline] for s in (-1, 1)]; n = len(outline)
    caps = [bm.faces.new(q[0]), bm.faces.new(q[1][::-1])]; [bm.faces.new((q[0][i], q[1][i], q[1][(i + 1) % n], q[0][(i + 1) % n])) for i in range(n)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=list({e for f in caps for e in f.edges}), offset=bevel, segments=1, affect="EDGES")
    return put(name, bm, m, **k)
def rock(name, size, m, at=(0, 0, 0), center=(0, 0, 0), seed=0, rough=.22, detail=2, **k):
    s = size if isinstance(size, (tuple, list)) else (size,) * 3; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    planes = [(V((rnd(seed, i, 0) - .5, rnd(seed, i, 1) - .5, rnd(seed, i, 2) - .5)).normalized(), 1 - rough * (.5 + rnd(seed, i, 3))) for i in range(14)]
    for v in bm.verts:                                         # cut by planes: large flat faces, like broken stone
        for n, d in planes:
            x = v.co.dot(n)
            if x > d: v.co -= n * (x - d)
        v.co = V((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + V(center)
    bmesh.ops.dissolve_limit(bm, angle_limit=.09, verts=bm.verts, edges=bm.edges); return put(name, bm, m, at=at, **k)


def show(o, on):
    """Switch a thing on or off. Both flags, because the checks look at the viewport one."""
    o.hide_render = o.hide_viewport = not on


def ref(o, kind):
    """Mark a thing whose size everybody knows (door, car, person, lamp post). The size check looks for these."""
    o["ref"] = kind; return o


def person(name, m_body, m_skin, at=(0, 0, 0), turn=0., height=1.75, hat=None):
    h = height; bm = bmesh.new()
    for s, c, i in (((.10, .12, .47), (-.055, 0, .235), 0), ((.10, .12, .47), (.055, 0, .235), 0), ((.25, .15, .34), (0, 0, .64), 0), ((.06, .08, .33), (-.16, 0, .62), 0), ((.06, .08, .33), (.16, 0, .62), 0), ((.12, .13, .15), (0, .01, .905), 1)): _cube(bm, tuple(x * h for x in s), tuple(x * h for x in c), i, .02 * h)
    if hat: _cube(bm, (.24 * h, .24 * h, .02 * h), (0, 0, .965 * h), 2); _cube(bm, (.13 * h, .13 * h, .06 * h), (0, 0, 1. * h), 2)
    o = put(name, bm, m_body, m_skin, *([hat] if hat else []), at=at, crease=60); o.rotation_euler.z = turn; return ref(o, "person")


def car(name, m_body, m_glass, m_tyre, at=(0, 0, 0), turn=0.):
    p = [((1.72, 4.2, .60), (0, 0, .64), 0, .12), ((1.50, 2.3, .58), (0, -.2, 1.18), 1, .20), ((1.34, 1.75, .10), (0, -.2, 1.47), 0, .04)] + [((.24, .64, .64), (x, y, .32), 2, .12) for x in (-.8, .8) for y in (-1.3, 1.3)]
    o = boxes(name, p, m_body, m_glass, m_tyre, at=at, crease=50); o.rotation_euler.z = turn; return ref(o, "car")


def lamp_post(name, m, m_glow, at=(0, 0, 0), turn=0., height=5.):
    o = boxes(name, [((.14, .14, height), (0, 0, height / 2)), ((.08, 1.2, .08), (0, .55, height - .1)), ((.26, .5, .12), (0, 1.1, height - .18), 1)], m, m_glow, at=at); o.rotation_euler.z = turn; return ref(o, "lamp post")


def house(name, size, m_wall, m_roof, m_window, m_frame, at=(0, 0, 0), turn=0., floor=3., gable=True, lit=.5, seed=0):
    """A house with floors of 3 m: rows of windows are the best ruler for a giant. size = (width, depth, height to the roof). The front looks to -Y.
    Give two window materials as a tuple (dark, lit); `lit` = share of windows with light."""
    w, d, h = size; dark, on = m_window if isinstance(m_window, tuple) else (m_window, m_window); bm = bmesh.new(); _cube(bm, (w, d, h), (0, 0, h / 2), 0); nf = max(int(h // floor), 1)
    for f in range(nf):
        for side, span, off in ((-1, w, d), (1, w, d), (-2, d, w), (2, d, w)):
            c = max(int(span // 2.6), 1)
            for i in range(c):
                x = (i + .5) * span / c - span / 2; z = (f + .55) * h / nf; door = f == 0 and side == -1 and i == c // 2; s = (1.0, .10, 1.25) if not door else (1.1, .12, 2.1); z = z if not door else 1.05
                y = (off / 2 + .02) * (1 if side > 0 else -1); k = 3 if rnd(seed, f, side, i) < lit and not door else 2; flat = abs(side) == 1
                for grow, dep, mm in ((.22, .0, 4), (0., .06, k)):
                    ss = (s[0] + grow, s[1] + dep, s[2] + grow); _cube(bm, ss if flat else (ss[1], ss[0], ss[2]), (x, y, z) if flat else (y, x, z), mm)
    if gable:
        r = d * .34; e = .5; q = [bm.verts.new(v) for v in ((-w / 2 - e, -d / 2 - e, h - .1), (w / 2 + e, -d / 2 - e, h - .1), (w / 2 + e, d / 2 + e, h - .1), (-w / 2 - e, d / 2 + e, h - .1), (-w / 2 - e, 0, h + r), (w / 2 + e, 0, h + r))]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)): bm.faces.new([q[i] for i in f]).material_index = 1
    else: _cube(bm, (w + .5, d + .5, .7), (0, 0, h + .3), 1)
    o = put(name, bm, m_wall, m_roof, dark, on, m_frame, at=at, crease=50, width=.7); o.rotation_euler.z = turn; return ref(o, "house")


def puff_mesh(fine=3):
    """One puff of drawn smoke: a ball made of round lobes with creases between them, like a cauliflower. Mean radius 1.07."""
    me = bpy.data.meshes.get(f"puff shape {fine}")
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=fine, radius=1.); lobes = []
    for i in range(12): z = 1 - 2 * (i + .5) / 12; a = 2.39996 * i + .5 * rnd("lobe", i); q = math.sqrt(1 - z * z); lobes.append((Vector((q * math.cos(a), q * math.sin(a), z)) * (.50 + .14 * rnd("lobe", i, 1)), .52 + .16 * rnd("lobe", i, 2)))
    for v in bm.verts:
        d = v.co.normalized(); far = .62
        for c, r in lobes:
            b = c.dot(d); k = r * r - c.length_squared + b * b
            if k > 0 and b > 0: far = max(far, b + math.sqrt(k))
        v.co = d * far
    k = 1.07 * len(bm.verts) / sum(v.co.length for v in bm.verts); [setattr(v, "co", v.co * k) for v in bm.verts]; me = bpy.data.meshes.new(f"puff shape {fine}"); bm.to_mesh(me); bm.free(); me.use_fake_user = True; return me


def chunk_mesh():
    """One broken piece: a cube of size 1 whose edges and corners are knocked off."""
    me = bpy.data.meshes.get("chunk shape")
    if me: return me
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for i, v in enumerate(bm.verts):
        far = sum(abs(abs(x) - .5) < 1e-4 for x in v.co)      # 3 = corner, 2 = edge, 1 = inside a face
        k = {3: .30, 2: .16, 1: .03}.get(far, 0) * (.15 + rnd("chip", i)); v.co = Vector([x * (1 - k * (.4 + 1.2 * rnd("chip", i, j))) for j, x in enumerate(v.co)])
    me = bpy.data.meshes.new("chunk shape"); bm.to_mesh(me); bm.free(); me.use_fake_user = True; return me


def _shape_object(shape):
    """The mesh above as an object that is never drawn itself, only copied."""
    name = "one " + shape; o = bpy.data.objects.get(name)
    if not o: o = bpy.data.objects.new(name, puff_mesh(int(shape.removeprefix("puff"))) if shape.startswith("puff") else chunk_mesh()); bpy.context.scene.collection.objects.link(o); o.hide_render = True; o.location = (0, 0, -950)
    return o


def _points(name, n, m, shape, smooth):
    """n copies of a small shape. size, turn and place of each one are rewritten for every frame."""
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)] * n, [], []); me.attributes.new("size", "FLOAT_VECTOR", "POINT"); me.attributes.new("turn", "FLOAT_VECTOR", "POINT")
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o["fx"] = 1; o.visible_shadow = True
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); q = _N(g); i = q("NodeGroupInput"); e = q("NodeGroupOutput")
    a = lambda k: q("GeometryNodeInputNamedAttribute", {"Name": k}, data_type="FLOAT_VECTOR").outputs["Attribute"]
    piece = q("GeometryNodeObjectInfo", [_shape_object(shape)], transform_space="ORIGINAL").outputs["Geometry"]
    pts = q("GeometryNodeMeshToPoints", {0: i.outputs[0]}); rot = q("FunctionNodeEulerToRotation", [a("turn")]); inst = q("GeometryNodeInstanceOnPoints", {"Points": pts, "Selection": q("FunctionNodeCompare", [q("ShaderNodeVectorMath", [a("size")], operation="LENGTH").outputs["Value"], 1e-3], data_type="FLOAT", operation="GREATER_THAN"), "Instance": piece, "Rotation": rot, "Scale": a("size")})
    out = q("GeometryNodeSetShadeSmooth", {0: q("GeometryNodeRealizeInstances", [inst])}); out.inputs["Shade Smooth"].default_value = smooth; g.links.new(q("GeometryNodeSetMaterial", {"Geometry": out, "Material": m}).outputs[0], e.inputs[0])
    o.modifiers.new("Pieces", "NODES").node_group = g; ink(o, width=.8, crease=70 if shape.startswith("puff") else 30); return o


def _write(o, co, size, turn):
    me = o.data; flat = lambda v: [x for p in v for x in p]; me.vertices.foreach_set("co", flat(co)); me.attributes["size"].data.foreach_set("vector", flat(size)); me.attributes["turn"].data.foreach_set("vector", flat(turn)); me.update()


class Dust:
    """Drawn smoke: lobed puffs that burst out fast, stop, and shrink away (cel smoke never fades). puffs: [(second, place, reach, size, life)], n of them each.
    A big thing needs many small puffs and a long life: life about 1.2 * giant(height)."""
    def __init__(self, name, m, puffs, n=30, flat=.5, fine=4): self.puffs, self.n, self.flat = puffs, n, flat; self.o = _points(name, max(len(puffs), 1) * n, m, f"puff{fine}", True); self.turns = [(6.3 * rnd("turn", i), 3.1 * rnd("turn", i, 1), 6.3 * rnd("turn", i, 2)) for i in range(max(len(puffs), 1) * n)]          # fine 5 = close to the lens
    def pose(self, t):
        co, sz = [], []
        for j, (when, at, reach, size, life) in enumerate(self.puffs):
            if not when < t < when + 1.07 * life: co += [at] * self.n; sz += [(0, 0, 0)] * self.n; continue          # not born yet or already gone
            heads = max(self.n // 5, 3)                         # every fifth puff leads a cloud, the others stick to it: cauliflower, not ping-pong
            for i in range(self.n):
                c = i % heads; r = lambda k: rnd(j, i, k); g = lambda k: rnd(j, "cloud", c, k); lead = i < heads; x = (t - when - .06 * g(0) * life) / (life * (.65 + .35 * g(1)) * (1 if lead else .8 + .2 * r(1)))
                if not 0 < x < 1: co.append(at); sz.append((0, 0, 0)); continue
                a = 6.2832 * (c + .8 * g(2)) / heads; far = reach * (.5 + .5 * g(3)) * (1 - math.exp(-5 * x)); up = size * (.3 + self.flat * 1.6 * g(4) * (1 - math.exp(-3 * x))); grow = ease(x, -.05, .16) * (1 - ease(x, .45, 1))
                q = size * grow * (.8 + .5 * g(5) if lead else .35 + .4 * r(5)); w = 0 if lead else size * grow * .95; b, e = 6.2832 * r(6), 1.3 * r(7) - .2
                co.append((at[0] + math.cos(a) * far + math.cos(b) * math.cos(e) * w, at[1] + math.sin(a) * far + math.sin(b) * math.cos(e) * w, at[2] + up + math.sin(e) * w)); sz.append((q, q, q * .92))
        _write(self.o, co, sz, [(a, b, c + .5 * t) for a, b, c in self.turns])


class Pieces:
    """Things that fly and fall with real gravity, bounce once and lie still. bodies: [(second, start, speed, size xyz, seed)]. Before their second they rest at the start.
    hide=True: they do not exist before their second. ground = height where they land."""
    def __init__(self, name, m, bodies, ground=0., hide=True, bounce=.28): self.b, self.g, self.hide, self.e = bodies, ground, hide, bounce; self.o = _points(name, max(len(bodies), 1), m, "box", False)
    def pose(self, t):
        co, sz, tn = [], [], []
        for i, (when, p, v, size, seed) in enumerate(self.b):
            s = t - when; p, v = Vector(p), Vector(v); low = self.g + min(size) * .5; spin = [(rnd(seed, i, k) - .5) * 9 for k in range(3)]
            if s <= 0: co.append(p); sz.append((0, 0, 0) if self.hide else size); tn.append((0, 0, 0)); continue
            q = p + v * s - V((0, 0, .5 * G * s * s)); fall = (v.z + math.sqrt(max(v.z ** 2 + 2 * G * max(p.z - low, 0), 0))) / G; turn = min(s, fall)
            if s > fall:
                vz = (G * fall - v.z) * self.e; s2 = min(s - fall, 2 * vz / G); hit = p + v * fall; q = V((hit.x + v.x * .35 * s2, hit.y + v.y * .35 * s2, low + vz * s2 - .5 * G * s2 * s2)); turn = fall + s2 * .4
            co.append(q); sz.append(size); tn.append(tuple(a * turn for a in spin))
        _write(self.o, co, sz, tn)


def burst(when, at, n, speed, size, up=.8, seed=0, away=None):
    """Bodies for Pieces: n fragments thrown out of one point. away = main direction."""
    out = []; d = Vector(away).normalized() if away is not None else V((0, 0, 0))
    for i in range(n):
        r = lambda k: rnd(seed, i, k); a = 6.2832 * r(0); s = speed * (.35 + .65 * r(1)); v = V((math.cos(a) * s, math.sin(a) * s, s * up * (.4 + r(2)))) * (1 if away is None else .55) + d * s; q = size * (.35 + .9 * r(3) ** 2)
        out.append((when + .02 * r(4), tuple(Vector(at) + V((r(5) - .5, r(6) - .5, r(7) - .5)) * size), tuple(v), (q, q * (.6 + .5 * r(8)), q * (.4 + .5 * r(9))), seed * 1000 + i))
    return out


def collapse(when, at, size, cells, push=(0, 0, 0), wave=9., seed=0):
    """Bodies for Pieces(hide=False): a block (house, wall, tower) already cut into cells = (nx, ny, nz), that breaks from its foot upwards. wave = m/s of the break.
    Hide the whole house and show this from `when` on. size and at describe the block: at = middle of its foot."""
    out = []; nx, ny, nz = cells; c = (size[0] / nx, size[1] / ny, size[2] / nz)
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                r = lambda q: rnd(seed, i, j, k, q); p = V((at[0] + (i + .5) * c[0] - size[0] / 2, at[1] + (j + .5) * c[1] - size[1] / 2, at[2] + (k + .5) * c[2])); far = (p - Vector(at)); d = V((far.x, far.y, 0))
                v = Vector(push) * (.4 + .8 * r(0)) + d * (.25 + .5 * r(1)); out.append((when + p.z / wave * (.6 + .7 * r(2)), tuple(p), tuple(v), tuple(x * .97 for x in c), seed * 7919 + i * 961 + j * 31 + k))
    return out
