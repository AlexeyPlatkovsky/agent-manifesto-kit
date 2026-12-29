"""HOW IT LOOKS. One function for every material, mat(), and one dictionary, LOOK, that turns the whole film into another style.
base "cel": flat tones with hard edges and ink lines. base "soft": rounded light like a modern 3D film. base "clay": cheap grey for storyboard and animatic.
Written against Blender 5.3. Where 5.x changed the API, the difference is hidden here."""
import bpy, colorsys, math
from mathutils import Vector

DEFAULT = dict(base="cel", line=2.4, crease=38., line_fade=400., ink="#15101c", edge=.30, edge_light=.86, shade_hue=.68, shade_mix=.30, shade_dark=.66, bounce=0.,
               haze="#8fb4c8", haze_from=60., haze_to=900., haze_max=.8, haze_low=0., ambient=.35, grain=.014, halation=.18, vignette=0., bars=0.)
LOOK = dict(DEFAULT)                                           # run.py fills this from shots.py before build()
_mats, _state = {}, {}


def rgb(c):
    """'#rrggbb' or three 0..1 numbers as you see them on screen -> linear light for Blender."""
    if isinstance(c, str): c = [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c[:3])
def _srgb(c):
    if isinstance(c, str): return [int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return list(c[:3])


def shade_of(c):
    """The shadow colour of a flat colour: darker and pulled to the shadow hue of the look, never just grey-black."""
    r, g, b = _srgb(c); h, s, v = colorsys.rgb_to_hsv(r, g, b); m = LOOK["shade_mix"]; tr, tg, tb = colorsys.hsv_to_rgb(LOOK["shade_hue"], .55, v)
    d = LOOK["shade_dark"]; return tuple((x * (1 - m) + y * m) * d for x, y in ((r, tr), (g, tg), (b, tb)))


class _N:
    """Short way to write node trees: n = _N(tree); a = n('ShaderNodeMath', operation='ADD', i=[x, 1.0]); i holds links or values."""
    def __init__(self, tree): self.t = tree
    def __call__(self, kind, i=(), name=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        if name: n.name = name
        for k, v in (i.items() if isinstance(i, dict) else enumerate(i)):
            if v is None: continue
            s = n.inputs[k]
            if isinstance(v, bpy.types.Node): v = v.outputs[0]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = v
        return n
    def math(self, op, *a, **k): return self("ShaderNodeMath", a, operation=op, **k)
    def vec(self, op, *a, **k): return self("ShaderNodeVectorMath", a, operation=op, **k)
    def value(self, name, v): n = self("ShaderNodeValue", name=name); n.outputs[0].default_value = v; return n
    def color(self, name, c): n = self("ShaderNodeRGB", name=name); n.outputs[0].default_value = (*c, 1); return n
    def mixc(self, f, a, b, how="MIX"):
        n = self("ShaderNodeMix", data_type="RGBA", blend_type=how); s = [x for x in n.inputs if x.enabled]      # factor, A, B
        for sock, v in zip(s, (f, a, b)):
            if isinstance(v, bpy.types.Node): v = v.outputs[0]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, sock)
            else: sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return next(o for o in n.outputs if o.enabled)
    def extra(self, name, **v): self("ShaderNodeOutputAOV", {k.capitalize(): x for k, x in v.items()}, aov_name=name)      # a helper picture for layers.py; ignored by a normal render
    def emit(self, c, s=1.): return self("ShaderNodeEmission", [(*c, 1) if isinstance(c, tuple) else c, s])


def _tree(m):
    if not m.node_tree: m.use_nodes = True
    m.node_tree.nodes.clear(); return m.node_tree


def _air():
    """One group for all materials: haze by distance and height, and the flash of an impact frame. Change it once, everything follows."""
    g = bpy.data.node_groups.get("FilmAir")
    if g: return g
    g = bpy.data.node_groups.new("FilmAir", "ShaderNodeTree"); g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    n = _N(g); i = n("NodeGroupInput"); o = n("NodeGroupOutput"); L = LOOK; far = n("ShaderNodeCameraData").outputs["View Distance"]
    a, b = n.value("haze_from", L["haze_from"]), n.value("haze_to", L["haze_to"]); d = n.math("DIVIDE", n.math("SUBTRACT", far, a), n.math("SUBTRACT", b, a), use_clamp=True)
    z = n("ShaderNodeSeparateXYZ", [n("ShaderNodeNewGeometry").outputs["Position"]]).outputs[2]; low = n.value("haze_low", max(L["haze_low"], 1e-3))
    ground = n.math("EXPONENT", n.math("MULTIPLY", n.math("DIVIDE", n.math("MAXIMUM", z, 0.), low), -1.)); use = 1. if L["haze_low"] else 0.
    d = n.math("POWER", d, .6); d = n.math("MULTIPLY", d, n.math("ADD", n.math("MULTIPLY", ground, use), 1. - use)); n.extra("film_air", value=d); d = n.math("MULTIPLY", d, n.value("haze_max", 0. if L["base"] == "clay" else L["haze_max"]))
    s = n("ShaderNodeMixShader", [d, i.outputs[0], n.emit(n.color("haze", rgb(L["haze"])))])
    fl = n.value("flash", 0.); hero = n("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="hero").outputs["Fac"]; n.extra("film_hero", value=hero)
    neg = n.math("GREATER_THAN", fl, 1.5); w = n.math("ABSOLUTE", n.math("SUBTRACT", hero, neg)); s = n("ShaderNodeMixShader", [n.math("GREATER_THAN", fl, .5), s, n.emit(n("ShaderNodeCombineColor", [w, w, w]))])
    g.links.new(s.outputs[0], o.inputs[0]); return g


def _finish(n, shader):
    a = n("ShaderNodeGroup", node_tree=_air()); n.t.links.new(shader.outputs[0], a.inputs[0]); o = n("ShaderNodeOutputMaterial"); n.t.links.new(a.outputs[0], o.inputs[0])


def _where(n, on): return n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=on).outputs["Vector"] if on else n("ShaderNodeTexCoord").outputs["Object"]


# Masks for mat(over=...): where the second colour lies. on="rest" for a Skin, so that the drawing moves with the body.
def cells(size, line=.06, amount=.5, on=None, patch=6.):
    """Lines between cells: scales, cracks, paving. They come in patches (amount 0..1 of the surface), like an artist hints at them. line = share of a cell."""
    def mask(n):
        p = _where(n, on); f = n("ShaderNodeTexVoronoi", {"Vector": p, "Scale": 1 / size}, feature="DISTANCE_TO_EDGE").outputs["Distance"]; q = n("ShaderNodeTexNoise", {"Vector": p, "Scale": 1 / (size * patch), "Detail": 2.}).outputs[0]
        return n.math("LESS_THAN", f, n.math("MULTIPLY", n.math("MULTIPLY", n.math("SUBTRACT", q, .70 - .4 * amount), 6., use_clamp=True), line))
    return mask
def blots(size, amount=.3, on=None): return lambda n: n.math("GREATER_THAN", n("ShaderNodeTexNoise", {"Vector": _where(n, on), "Scale": 1 / size, "Detail": 4., "Roughness": .6}).outputs[0], .72 - .44 * amount)
def bands(size, along=(1, 0, 1), share=.5, on=None): return lambda n: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n.vec("DOT_PRODUCT", _where(n, on), tuple(Vector(along).normalized())).outputs["Value"], size)), share)
def named(attribute, above=.5): return lambda n: n.math("GREATER_THAN", n("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=attribute).outputs["Fac"], above)


def mat(name, color, shade=None, light=None, glow=0., rough=.6, metal=0., edge=None, over=(), bounce=None):
    """The one material function. color, shade (shadow tone), light (highlight tone, cel only): '#rrggbb'. glow > 0 shines by itself.
    over = more flat colours on the same thing, later ones on top: [(mask, color)] or [(mask, color, shade)]. Masks: cells, blots, bands, named, or your own function(n) -> 0 or 1.
    Remember to give a glowing thing a lamp() as well, or its light touches nothing and it looks like a sticker."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); n = _N(_tree(m)); L = LOOK; c = color
    if L["base"] == "clay":
        r, g, b = _srgb(color); y = .3 * r + .59 * g + .11 * b; c = tuple(.70 * (.25 + .75 * y) + .30 * x for x in (r, g, b)); shade = light = None; over = ()
    spots = [(o[0](n), rgb(o[1]), rgb(o[2] if len(o) > 2 else shade_of(o[1]))) for o in over]
    def tone(first, k):
        for s in spots: first = n.mixc(s[0], first, s[k])
        return first
    if glow: _finish(n, n.emit(rgb(c), glow if L["base"] != "clay" else 1.)); n.extra("film_glow", color=tuple(x * glow for x in rgb(c)) + (1.,))
    elif L["base"] == "soft":
        _finish(n, n("ShaderNodeBsdfPrincipled", {"Base Color": tone((*rgb(c), 1), 1), "Roughness": rough, "Metallic": metal}))
    else:
        # The light that arrives, cut into flat tones. A coloured lamp keeps its colour in the lit tone.
        lit = n("ShaderNodeShaderToRGB", [n("ShaderNodeBsdfDiffuse", [(1, 1, 1, 1)])]); hsv = n("ShaderNodeSeparateColor", [lit], mode="HSV"); v = hsv.outputs[2]
        tint = n("ShaderNodeCombineColor", [hsv.outputs[0], n.math("MULTIPLY", hsv.outputs[1], .6), 1.], mode="HSV")
        step = lambda e: n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", v, e), 45.), .5, use_clamp=True)      # a very narrow ramp: a face that lies exactly on the border gets one calm tone instead of flickering stripes
        dark = tone((*rgb(shade or shade_of(c)), 1.), 2)
        soft = L["bounce"] if bounce is None else bounce
        if soft: dark = n.mixc(n.math("MULTIPLY", n.math("DIVIDE", v, edge or L["edge"], use_clamp=True), soft), dark, n("ShaderNodeVectorMath", {0: n.mixc(1., dark, tint, "MULTIPLY"), "Scale": 2.}, operation="SCALE"))      # weak light colours the shadow before it reaches the lit tone: neon on a wall
        out = n.mixc(step(edge or L["edge"]), dark, n.mixc(1., tone((*rgb(c), 1.), 1), tint, "MULTIPLY"))
        if light: out = n.mixc(step(L["edge_light"]), out, n.mixc(1., tone((*rgb(light), 1.), 1), tint, "MULTIPLY"))
        _finish(n, n.emit(out))
    _mats[name] = m; return m


def _ink_material():
    m = bpy.data.materials.get("FilmInk")
    if m: return m
    m = bpy.data.materials.new("FilmInk"); n = _N(_tree(m)); _finish(n, n.emit(rgb(LOOK["ink"]))); m.use_backface_culling = True; m.use_backface_culling_shadow = True
    # in an impact frame the line is always the opposite of the figure
    g = _air(); inv = bpy.data.node_groups.get("FilmAirInk") or g.copy(); inv.name = "FilmAirInk"
    for x in inv.nodes:
        if x.type == "ATTRIBUTE":
            for l in list(x.outputs["Fac"].links): s = l.to_socket; inv.links.remove(l); s.default_value = 0.
    next(x for x in m.node_tree.nodes if x.type == "GROUP").node_tree = inv; return m


def _ink_group():
    """Outline and inner edges as real geometry, with the same width on screen at every distance."""
    g = bpy.data.node_groups.get("FilmLine")
    if g: return g
    g = bpy.data.node_groups.new("FilmLine", "GeometryNodeTree"); S = g.interface.new_socket; S("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for k, v in (("Width", 1.), ("Crease", .66)): S(k, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
    S("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); n = _N(g); i = n("NodeGroupInput"); o = n("NodeGroupOutput"); geo = i.outputs["Geometry"]
    cam = n("GeometryNodeObjectInfo", [n("GeometryNodeInputActiveCamera")], transform_space="RELATIVE").outputs["Location"]
    far = n.vec("DISTANCE", n("GeometryNodeInputPosition"), cam).outputs["Value"]; px = n.math("MULTIPLY", n.value("pixel", .001), i.outputs["Width"])
    w = n.math("MULTIPLY", n.math("MULTIPLY", far, px), n.math("DIVIDE", 1., n.math("ADD", 1., n.math("DIVIDE", far, n.value("fade", LOOK["line_fade"])))))
    off = n("ShaderNodeVectorMath", {0: n("GeometryNodeInputNormal"), "Scale": w}, operation="SCALE"); hull = n("GeometryNodeFlipFaces", [n("GeometryNodeSetPosition", {"Geometry": geo, "Offset": off})])
    sharp = n("FunctionNodeCompare", [n("GeometryNodeInputMeshEdgeAngle").outputs[0], i.outputs["Crease"]], data_type="FLOAT", operation="GREATER_THAN")
    tube = n("GeometryNodeCurveToMesh", {"Curve": n("GeometryNodeMeshToCurve", {0: geo, "Selection": sharp}), "Profile Curve": n("GeometryNodeCurvePrimitiveCircle", {"Resolution": 4, "Radius": 1.}), "Scale": n.math("MULTIPLY", w, .5)})
    ink = _ink_material(); j = n("GeometryNodeJoinGeometry")
    for x in (geo, n("GeometryNodeSetMaterial", {"Geometry": hull, "Material": ink}).outputs[0], n("GeometryNodeSetMaterial", {"Geometry": tube, "Material": ink}).outputs[0]): g.links.new(x, j.inputs[0])
    g.links.new(j.outputs[0], o.inputs[0]); return g


def set_input(mod, name, value):
    """Set an input of a Geometry Nodes modifier. Blender 5.3 moved them from mod[id] to mod.properties.inputs.<id>.value."""
    ident = next(i.identifier for i in mod.node_group.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name == name)
    p = getattr(mod, "properties", None)
    if p is not None and hasattr(getattr(p, "inputs", None), ident): getattr(p.inputs, ident).value = value
    else: mod[ident] = value


def ink(*objs, width=1., crease=None):
    """Give objects ink lines. width multiplies LOOK['line'] (pixels at 1080p). crease = degrees from which an inner edge gets a line, 180 = outline only."""
    if LOOK["base"] == "soft" or LOOK["line"] <= 0: return objs[0]
    for o in objs:
        if o.modifiers.get("FilmLine"): continue
        m = o.modifiers.new("FilmLine", "NODES"); m.node_group = _ink_group(); set_input(m, "Width", width); set_input(m, "Crease", math.radians(crease if crease is not None else LOOK["crease"]))
    return objs[0]


def sun(direction, color="#ffffff", power=1., name="sun", soft=None):
    """direction = where the light comes FROM, as a vector. power 1 = full lit tone."""
    d = bpy.data.lights.new(name, "SUN"); d.energy = power * math.pi; d.color = rgb(color); d.angle = math.radians((0. if LOOK["base"] != "soft" else 3.) if soft is None else soft)
    o = bpy.data.objects.new(name, d); o.rotation_euler = (Vector(direction)).to_track_quat("Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); o["light"] = name; return o


def lamp(name, at, color="#ffb35a", reach=6., radius=None, bulb=0.):
    """A small light. reach = how many metres away it still makes the lit tone. Move it every frame with lamp.location.
    bulb = radius of a glowing ball around it that moves along and throws no shadow (a normal ball would lock the light in)."""
    d = bpy.data.lights.new(name, "POINT"); d.color = rgb(color); d.energy = LOOK["edge"] * 4 * math.pi ** 2 * reach ** 2; d.shadow_soft_size = radius if radius is not None else (.0 if LOOK["base"] != "soft" else .15)
    o = bpy.data.objects.new(name, d); o.location = at; bpy.context.scene.collection.objects.link(o); o["light"] = name
    if bulb:
        from .shapes import ball; b = ball(name + " bulb", bulb, mat(name + " glow", tuple(.45 * x + .55 for x in _srgb(color)), glow=1.8), line=False); b.parent = o; b.visible_shadow = False
    return o


def sky(top="#2b3f77", low="#f2a65a", cloud=None, cloud_dark=None, amount=.5, size=2.2, sun_from=None, sun_color="#fff2c9", sun_size=2.2):
    """Flat painted sky: two colours, two-tone clouds with hard edges, a sun disc. Only the camera sees it, it does not light the cel tones."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; n = _N(_tree(w)); d = n("ShaderNodeTexCoord").outputs["Generated"]; z = n("ShaderNodeSeparateXYZ", [d]).outputs
    up = n.math("POWER", n.math("MAXIMUM", z[2], 0.), .55); c = n.mixc(up, rgb(low), rgb(top))
    if cloud and LOOK["base"] != "clay":
        flat = n.math("ADD", n.math("ABSOLUTE", z[2]), .12); p = n("ShaderNodeCombineXYZ", [n.math("DIVIDE", z[0], flat), n.math("DIVIDE", z[1], flat), 0.])
        near = n.math("MULTIPLY", up, .22)
        for k, (col, more) in enumerate(((cloud, 0.), (cloud_dark, .07))):
            if not col: continue
            f = n("ShaderNodeTexNoise", {"Vector": n.vec("ADD", p, (0., .10 * k, 0.)), "Scale": size, "Detail": 5., "Roughness": .55}); c = n.mixc(n.math("GREATER_THAN", n.math("SUBTRACT", f.outputs[0], near), 1. - amount + more - .12), c, rgb(col))
    if sun_from is not None: c = n.mixc(n.math("GREATER_THAN", n.vec("DOT_PRODUCT", d, tuple(Vector(sun_from).normalized())).outputs["Value"], math.cos(math.radians(sun_size))), c, rgb(sun_color))
    fl = n.value("flash", 0.); c = n.mixc(n.math("GREATER_THAN", fl, .5), c, n.mixc(n.math("GREATER_THAN", fl, 1.5), (0., 0., 0.), (1., 1., 1.)))
    seen = n("ShaderNodeLightPath").outputs["Is Camera Ray"]; power = n.math("ADD", seen, n.math("MULTIPLY", n.math("SUBTRACT", 1., seen), LOOK["ambient"] if LOOK["base"] == "soft" else 0.))
    o = n("ShaderNodeOutputWorld"); n.t.links.new(n("ShaderNodeBackground", [c, power]).outputs[0], o.inputs[0]); return w


def per_frame(lens, width, height, flash):
    """Called by run.py before every picture."""
    g = bpy.data.node_groups.get("FilmLine")
    if g: g.nodes["pixel"].outputs[0].default_value = 2 * (18 / lens) * (height / width) / 1080 * LOOK["line"]
    if _state.get("flash") != flash:
        _state["flash"] = flash
        for t in (bpy.data.node_groups.get("FilmAir"), bpy.data.node_groups.get("FilmAirInk"), bpy.context.scene.world and bpy.context.scene.world.node_tree):
            if t and t.nodes.get("flash"): t.nodes["flash"].outputs[0].default_value = float(flash)


def reset(look): LOOK.clear(); LOOK.update({**DEFAULT, **look}); _mats.clear(); _state.clear()
