"""Has the approved mesh stayed in the model? Numbers for the generated-mesh route.

A library for Blender's Python (it needs mathutils, nothing else). The build script calls it per zone, with
both meshes in one frame: after the source has been scaled and placed, before the assembly poses anything.

    import mesh_fidelity
    r = mesh_fidelity.compare(source_verts, source_tris, model_verts, expected=kept_source_verts)
    print(mesh_fidelity.require("torso", r))      # exits non-zero with the line when a vertex is lost
    r = mesh_fidelity.compare(source_verts, source_tris, head_verts, rebuilt=True)
    print(mesh_fidelity.line("head", r))          # a zone the user allowed to rebuild: deviation only

source_verts, source_tris   the untouched source pieces of the zone: points (x, y, z) and index triples
model_verts                 the vertices of the zone in the model
expected                    the source vertices the script claims to have kept; leave out to mean all of them.
                            Vertices cut away on purpose are not in it.
tol                         metres; a vertex within it counts as in place (default 0.5 mm)
rebuilt                     True for a zone rebuilt on the user's word: no kept figures, deviation only

Result:
  lost          expected vertices with no model vertex within tol; must be 0 for a kept zone (gate on this
                count with require(), not on the rounded share)
  kept_share    1 - lost / expected
  source, cut   source vertices in all, and how many of them the declared cuts removed (source - expected)
  deviation_mm  distance from every model vertex to the source surface: median, p95, max
  off_surface   model vertices further than tol from the source surface (caps, added parts, anything moved)
For a rebuilt zone lost, kept_share, expected and cut are None.

Distances are taken at the model's vertices: for a body with few large faces add face centres to model_verts.
"""
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


def compare(source_verts, source_tris, model_verts, expected=None, tol=0.0005, rebuilt=False):
    expected = source_verts if expected is None else expected
    if not (source_verts and source_tris and model_verts) or not (rebuilt or expected):
        raise ValueError("mesh_fidelity.compare: source, model and expected vertices must not be empty")
    kept = dict(expected=None, lost=None, kept_share=None, cut=None)
    if not rebuilt:
        tree = KDTree(len(model_verts))
        for i, v in enumerate(model_verts):
            tree.insert(v, i)
        tree.balance()
        lost = sum(1 for v in expected if tree.find(v)[2] > tol)
        kept = dict(expected=len(expected), lost=lost, kept_share=1 - lost / len(expected),
                    cut=len(source_verts) - len(expected))
    surface = BVHTree.FromPolygons([Vector(v) for v in source_verts], [tuple(t) for t in source_tris])
    dist = sorted(surface.find_nearest(Vector(v))[3] for v in model_verts)
    at = lambda share: round(dist[int(share * (len(dist) - 1))] * 1000, 2)
    return dict(kept, rebuilt=rebuilt, source=len(source_verts), model_verts=len(dist),
                off_surface=sum(1 for d in dist if d > tol),
                deviation_mm=dict(median=at(0.5), p95=at(0.95), max=at(1.0)))


def line(zone, r):
    """One report line for the log and for the reviewer."""
    d = r["deviation_mm"]
    deviation = f"deviation mm median {d['median']} p95 {d['p95']} max {d['max']}"
    if r["rebuilt"]:
        return f"FIDELITY {zone} (rebuilt): {deviation}"
    share = 100.0 if r["lost"] == 0 else min(r["kept_share"] * 100, 99.9)     # never "100.0 %" with a vertex lost
    return (f"FIDELITY {zone}: kept {share:.1f} % ({r['lost']} of {r['expected']} lost), "
            f"cut {r['cut']} of {r['source']} source vertices, {deviation}, {r['off_surface']} off the surface")


def require(zone, r):
    """Return the report line; exit non-zero with it when a kept zone has lost a vertex."""
    text = line(zone, r)
    if not r["rebuilt"] and r["lost"]:
        raise SystemExit(text + " - FAILED: source vertices are not in place")
    return text
