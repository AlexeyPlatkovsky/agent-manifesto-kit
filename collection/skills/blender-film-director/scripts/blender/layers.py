"""THE LAYERED PICTURE. draw() writes a frame as layers, assemble() puts them together in Blender's compositor. run.py calls both.
One render gives <frame>.exr: the picture and three helpers that cost nothing extra: film_air (0 = haze_from, 1 = haze_to), film_hero (1 on the figures,
without their ink) and film_glow (light of glowing materials). Every name asked for costs one more render: <frame>.line.exr is the picture without ink,
<frame>.<lamp>.exr the picture without that lamp. picture - picture without X = what X adds, so any strength of X is only arithmetic.
Every setting has a neutral value; with all of them neutral the picture of the one-pass render comes out again."""
import bpy, json, math, os
from filmkit.look import _N, rgb

# The colour comes first: in Blender 5.2 a number listed before a colour stays empty (right in 5.3).
HELPERS = (("film_glow", "COLOR"), ("film_air", "VALUE"), ("film_hero", "VALUE"))


def _format(multi):
    i = bpy.context.scene.render.image_settings
    i.media_type = "MULTI_LAYER_IMAGE" if multi else "IMAGE"; i.file_format = "OPEN_EXR_MULTILAYER" if multi else "OPEN_EXR"
    i.color_depth = "16"; i.exr_codec = "ZIP"
    if not multi: i.color_mode = "RGB"


def _switch(name):
    """[(thing, attribute, value when off)] for "line" or the name of a light."""
    if name == "line": return [(m, "show_render", False) for o in bpy.data.objects for m in o.modifiers if m.name == "FilmLine"]
    return [(o, "hide_render", True) for o in bpy.data.objects if o.get("light") == name]


def check_names(names):
    lights = sorted({o["light"] for o in bpy.data.objects if o.get("light")})
    for n in names:
        if n != "line" and n not in lights: raise ValueError(f"there is no layer {n}. Possible: line, {', '.join(lights)}")
        if n == "line" and not _switch(n): raise ValueError("this look has no ink lines, so there is no layer line")


def draw(shoot, path, names, meta):
    """path ends in .exr. The .json is written last: a frame without it counts as not drawn."""
    layer = bpy.context.view_layer
    for name, kind in HELPERS:
        if name not in layer.aovs: a = layer.aovs.add(); a.name, a.type = name, kind
    _format(True); shoot(path); _format(False)
    for name in () if meta["flash"] else names:                 # an impact frame is black and white: nothing to adjust
        old = [(x, k, getattr(x, k)) for x, k, _ in _switch(name)]
        for x, k, off in _switch(name): setattr(x, k, off)
        shoot(f"{path[:-4]}.{name}.exr")
        for x, k, on in old: setattr(x, k, on)
    json.dump(dict(meta, layers=list(names)), open(path[:-4] + ".json", "w"))


def assemble(job):
    """job["frames"] = [(layers of the frame, picture to write, settings)], see SETTINGS in director.py."""
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; r = S.render
    r.resolution_x, r.resolution_y = job["size"]; r.resolution_percentage = 100; r.use_compositing = True; r.dither_intensity = .6
    r.image_settings.file_format = "PNG"; r.image_settings.compression = 20; S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"
    for source, target, s in job["frames"]:
        tree = bpy.data.node_groups.new("layers", "CompositorNodeTree"); tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        S.compositing_node_group = tree; n = _N(tree); n.t.links.new(_picture(n, source, s, job), n("NodeGroupOutput").inputs[0])
        os.makedirs(os.path.dirname(target), exist_ok=True); r.filepath = target + ".tmp.png"; bpy.ops.render.render(write_still=True)
        json.dump(dict(json.load(open(source[:-4] + ".json")), settings=s), open(target[:-4] + ".json", "w")); os.replace(target + ".tmp.png", target)
        S.compositing_node_group = None; bpy.data.node_groups.remove(tree)
        for im in list(bpy.data.images): bpy.data.images.remove(im)


def _picture(n, source, s, job):
    def load(path): return n("CompositorNodeImage", image=bpy.data.images.load(path)).outputs
    def scaled(a, k): return n("ShaderNodeVectorMath", {0: a, "Scale": k}, operation="SCALE").outputs[0]
    def plus(a, b): return n.vec("ADD", a, b).outputs[0]
    L, h = job["look"], job["size"][1]; meta = json.load(open(source[:-4] + ".json")); here = load(source); out = here["Combined"]
    if meta["flash"]: return out
    # ink and lamps
    for name, k in {"line": s["line"], **s["lights"]}.items():
        if k == 1: continue
        without = f"{source[:-4]}.{name}.exr"
        if not os.path.exists(without): raise ValueError(f"no layer {name} in {source}. Render it: --layers {','.join([*meta['layers'], name])}")
        out = plus(out, scaled(n.vec("SUBTRACT", here["Combined"], load(without)[0]), k - 1))
    if out is not here["Combined"]: out = n.vec("MAXIMUM", out, (0., 0., 0.)).outputs[0]
    # haze: take the old one out, put the new one in
    was = n.math("MULTIPLY", here["film_air"], L["haze_max"]); near = here["film_air"] if s["haze_near"] == 1 else n.math("POWER", here["film_air"], 1 / s["haze_near"])
    now = n.math("MULTIPLY", near, s["haze_max"], use_clamp=True)
    if (s["haze_max"], s["haze"], s["haze_near"]) != (L["haze_max"], L["haze"], 1):
        keep = n.math("DIVIDE", n.math("SUBTRACT", 1., now), n.math("MAXIMUM", n.math("SUBTRACT", 1., was), .02))
        bare = n.vec("MAXIMUM", n.vec("SUBTRACT", out, scaled(rgb(L["haze"]), was)), (0., 0., 0.)); out = plus(scaled(bare, keep), scaled(rgb(s["haze"]), now))
    clear = n.math("SUBTRACT", 1., now)
    # an edge of light: where the figure is, and is not a few pixels further towards the light
    if s["rim"]:
        x, y = s["rim_from"]; k = s["rim_width"] * h / 1080 / max(math.hypot(x, y), 1e-6)
        moved = n("CompositorNodeTranslate", {"Image": here["film_hero"], "X": -x * k, "Y": -y * k}); edge = n.math("SUBTRACT", here["film_hero"], moved, use_clamp=True)
        edge = n.math("MULTIPLY", n.math("MULTIPLY", edge, clear), min(s["rim"], 1.)); out = n.mixc(edge, out, rgb(s["rim_color"]))
    # light around glowing things, and what glows on a figure leaves behind (a shaking camera would smear every lit window)
    if s["glow"]: out = plus(out, scaled(n("CompositorNodeBlur", {"Image": scaled(here["film_glow"], clear), "Size": (h * s["glow_size"],) * 2}), s["glow"]))
    if s["trail"]:
        path, number = os.path.split(source); number = int(number[:-4]); tail = None
        for k in range(1, s["trail_frames"] + 1):
            old = os.path.join(path, f"{number - k:04d}.exr")
            if not os.path.exists(old): break                   # the shot begins here
            before = load(old); x = scaled(before["film_glow"], n.math("MULTIPLY", before["film_hero"], 1 - k / (s["trail_frames"] + 1))); tail = n.vec("MAXIMUM", tail, x).outputs[0] if tail else x
        if tail: out = plus(out, scaled(n.vec("MAXIMUM", n.vec("SUBTRACT", tail, here["film_glow"]), (0., 0., 0.)), s["trail"]))
    return out
