"""Exact checks and mesh export for machine nodes built as solids with build123d (geometry: solids).

A zone script builds its parts, calls check() and exits non-zero until it passes, then calls export():

    import solidkit
    parts = [dict(id="thigh_beam", node="thigh_L", mat="armour", solid=<build123d solid>), ...]
    result = solidkit.check(parts, joints=[dict(name="knee", moving={"shin_L"}, fixed={"thigh_L"},
                                                origin=(0.85, 0.75, 1.74), axis=(1, 0, 0), rom=(-54, 40))])
    solidkit.report(result)                       # prints, returns True when everything passed
    solidkit.export(parts, "assets/units/<id>/cad/leg.json", interfaces={"ankle": [0.85, -0.4, 0.43]})

A part is a dict: id (unique), node (the bone or rigid node it is parented to), mat (material slot), solid,
and optionally level ("macro", "medium" or "micro") and one_sided (not mirrored by the assembly).
Units are metres. Needs build123d (tested with 0.13.0); the export is plain JSON with no dependency.

check() verifies what mesh tests cannot:
  bodies  - every part is one valid, closed solid with volume;
  joints  - every pair closer than `near` either touches with zero common volume (a joint face) or is an
            error: an overlap always, a gap when both parts belong to the same node (unless the pair is
            declared in allow_gaps: two bodies of one node on either side of a thin third part);
  motion  - the moving nodes of each joint are rotated through the whole range of motion; their common
            volume with the fixed nodes must stay zero. The spare travel past each limit is reported in degrees,
            counted up to spare_limit.

It does not see the shape of a seam: a groove closed by a zero-thickness skin is still a valid solid. Cut the
exported meshes with section.py for that.
"""
import json

from build123d import Axis

try:
    from nanocct.BRepTools import BRepTools  # the kernel binding of build123d 0.15 and later
except ImportError:
    from OCP.BRepTools import BRepTools      # up to 0.14

TOUCH = 1e-6       # m: closer than this is contact
NO_VOLUME = 1e-9   # m3: common volume below this is none


def _common(a, b):
    c = a.intersect(b)
    if c is None:
        return 0.0
    return sum(x.volume for x in (c if isinstance(c, (list, tuple)) else [c]) if hasattr(x, "volume"))


def _near(a, b, pad):
    ba, bb = a.bounding_box(), b.bounding_box()
    return all(getattr(ba.min, k) - pad <= getattr(bb.max, k) and getattr(bb.min, k) - pad <= getattr(ba.max, k)
               for k in "XYZ")


def check(parts, joints=(), near=0.03, spare_limit=6, allow_gaps=()):
    """Return dict(passed, failures, parts, joints, motion). See the module docstring for the rules.

    joints: dicts with name, moving (set of nodes), fixed (set of nodes), origin, axis, rom (two limits in
    degrees, either order), optional step (default 4 degrees; lower it for parts thinner than one step).
    allow_gaps: pairs of part ids whose gap inside one node is by design; reported, not failed."""
    rows, bad = [], []
    allowed = {frozenset(pair) for pair in allow_gaps}
    ids = [p["id"] for p in parts]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        bad.append(f"{dup}: duplicate part id")
    for p in parts:
        s = p["solid"]
        ok = bool(s.is_valid and s.is_manifold and len(s.solids()) == 1 and s.volume > 0)
        rows.append(dict(id=p["id"], solid=ok, volume_l=round(s.volume * 1000, 2)))
        if not ok:
            bad.append(f"{p['id']}: not a single valid closed solid")
    pairs = []
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            if not _near(a["solid"], b["solid"], near):
                continue
            d = a["solid"].distance_to(b["solid"])
            if d > near:
                continue
            vol = _common(a["solid"], b["solid"])
            kind = "overlap" if vol > NO_VOLUME else ("contact" if d < TOUCH else "gap")
            declared = kind == "gap" and frozenset((a["id"], b["id"])) in allowed
            pairs.append(dict(a=a["id"], b=b["id"], gap_mm=round(d * 1000, 3), common_cm3=round(vol * 1e6, 3),
                              kind="allowed gap" if declared else kind))
            if kind == "overlap" or (kind == "gap" and a["node"] == b["node"] and not declared):
                bad.append(f"{a['id']} | {b['id']}: {kind}, gap {d * 1000:.2f} mm, common volume {vol * 1e6:.2f} cm3")
    moves = []
    for j in joints:
        ax = Axis(j["origin"], j["axis"])
        mov = [p for p in parts if p["node"] in j["moving"]]
        fix = [p for p in parts if p["node"] in j["fixed"]]
        if not mov or not fix:
            bad.append(f"{j['name']}: no parts on the moving or the fixed side")
            continue
        lo, hi = sorted(j["rom"])
        n = max(1, round((hi - lo) / j.get("step", 4)))

        def common_at(ang, mov=mov, fix=fix, ax=ax):
            best = (0.0, None)
            for p in mov:
                s = p["solid"].rotate(ax, ang)
                for q in fix:
                    if _near(s, q["solid"], 0.0):
                        v = _common(s, q["solid"])
                        if v > best[0]:
                            best = (v, f"{p['id']} | {q['id']}")
            return best

        worst, hit = (0.0, None, None), []
        for k in range(n + 1):
            ang = lo + (hi - lo) * k / n
            v, pair = common_at(ang)
            if v > NO_VOLUME:
                hit.append(ang)
            if v > worst[0]:
                worst = (v, ang, pair)
        spare = {}                       # degrees past each limit before the bodies meet (capped)
        for end, sign in ((lo, -1), (hi, 1)):
            extra = 0
            while extra < spare_limit and common_at(end + sign * (extra + 1))[0] <= NO_VOLUME:
                extra += 1
            spare[str(end)] = extra
        ok = worst[0] <= NO_VOLUME
        moves.append(dict(joint=j["name"], rom=[lo, hi], steps=n + 1, passed=ok, worst_cm3=round(worst[0] * 1e6, 3),
                          worst_at=worst[1], worst_pair=worst[2],
                          meets_deg=[round(min(hit), 2), round(max(hit), 2)] if hit else None, spare_deg=spare))
        if not ok:
            bad.append(f"{j['name']}: bodies meet from {min(hit):.1f} to {max(hit):.1f} deg (checked steps), "
                       f"worst {worst[0] * 1e6:.1f} cm3 at {worst[1]:.1f} deg ({worst[2]})")
    return dict(passed=not bad, failures=bad, parts=rows, joints=pairs, motion=moves)


def report(result, out=None):
    """Print a short summary, optionally write the full result as JSON, return result['passed']."""
    if out:
        json.dump(result, open(out, "w"), indent=1)
    for m in result["motion"]:
        print(f"MOTION {m['joint']} {m['rom']} {'ok' if m['passed'] else 'FAIL'} spare {m['spare_deg']}")
    for f in result["failures"]:
        print("FAIL", f)
    print(f"SOLIDS {'OK' if result['passed'] else 'FAILED'}: {len(result['parts'])} bodies, "
          f"{len(result['joints'])} close pairs, {len(result['failures'])} failures")
    return result["passed"]


def export(parts, path, linear=0.0005, angular=0.05, **head):
    """Write part meshes for the assembly script: {**head, "parts": {id: {node, mat, verts, tris}}}; a part's
    optional level and one_sided keys are copied into its record.

    Put the points where the zone meets its neighbours into head as interfaces={name: [x, y, z]}: the assembly
    script reads them from here instead of keeping its own copy, and compares them between neighbouring zones.
    Returns (triangles, parts)."""
    meshes = {}
    for p in parts:
        BRepTools.Clean_s(p["solid"].wrapped)     # drop a cached finer triangulation, or a coarser export returns it
        vs, tris = p["solid"].tessellate(linear, angular)
        meshes[p["id"]] = dict(node=p["node"], mat=p["mat"],
                               verts=[[round(v.X, 6), round(v.Y, 6), round(v.Z, 6)] for v in vs],
                               tris=[list(t) for t in tris],
                               **{k: p[k] for k in ("level", "one_sided") if k in p})
    json.dump(dict(head, parts=meshes), open(path, "w"))
    return sum(len(m["tris"]) for m in meshes.values()), len(meshes)
