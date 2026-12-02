"""Blender-side test of machine-builder's mesh_fidelity.py: blender -b --python this.py -- <scripts dir>."""
import sys

sys.dont_write_bytecode = True   # the skill folder is a shipped payload: leave no __pycache__ in it
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import mesh_fidelity  # noqa: E402

# A unit cube: 8 vertices, 12 triangles.
V = [(x, y, z) for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)]
T = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
     (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]

same = mesh_fidelity.compare(V, T, V)
assert same["kept_share"] == 1.0 and same["lost"] == 0 and same["off_surface"] == 0, same
assert same["deviation_mm"]["max"] == 0.0, same

# One corner pulled 50 mm outward along x: one source vertex is lost, one model vertex is off the surface.
moved = [(1.05, 1.0, 1.0) if v == (1.0, 1.0, 1.0) else v for v in V]
drift = mesh_fidelity.compare(V, T, moved)
assert drift["lost"] == 1 and drift["kept_share"] == 0.875 and drift["off_surface"] == 1, drift
assert drift["deviation_mm"]["max"] == 50.0 and drift["deviation_mm"]["median"] == 0.0, drift

# A declared cut: the top four vertices are gone on purpose, so they are not expected.
bottom = [v for v in V if v[2] == 0.0]
cut = mesh_fidelity.compare(V, T, bottom, expected=bottom)
assert cut["kept_share"] == 1.0 and cut["expected"] == 4 and cut["off_surface"] == 0, cut
# ...and the cut itself stays visible: a perfect line still says how much of the source is gone.
assert cut["cut"] == 4 and cut["source"] == 8 and "cut 4 of 8 source vertices" in mesh_fidelity.line("cube", cut), cut
assert same["cut"] == 0
# The same cut without the declaration shows up as lost vertices.
assert mesh_fidelity.compare(V, T, bottom)["lost"] == 4

# A cap vertex in the middle of the missing top lies on the source surface; one lifted 20 mm does not.
cap = mesh_fidelity.compare(V, T, bottom + [(0.5, 0.5, 1.02)], expected=bottom)
assert cap["off_surface"] == 1 and cap["deviation_mm"]["max"] == 20.0, cap

assert mesh_fidelity.line("cube", drift).startswith("FIDELITY cube: kept 87.5 % (1 of 8 lost)")

# The gate is the count of lost vertices: one in 30 000 never prints "100.0 %" and never passes require().
many = [(i * 0.01, 0.0, 0.0) for i in range(30000)]
one_lost = mesh_fidelity.compare(V, T, many[:-1], expected=many)
assert one_lost["lost"] == 1 and "kept 99.9 % (1 of 30000 lost)" in mesh_fidelity.line("big", one_lost), one_lost
try:
    mesh_fidelity.require("big", one_lost)
except SystemExit as stop:
    assert "FAILED" in str(stop) and stop.code, stop
else:
    raise AssertionError("a lost vertex must stop the build")
assert mesh_fidelity.require("cube", same).startswith("FIDELITY cube: kept 100.0 % (0 of 8 lost)")

# A zone rebuilt on the user's word has no kept figures: deviation only, and require() lets it through.
rebuilt = mesh_fidelity.compare(V, T, [(0.5, 0.5, 1.02), (0.5, 0.5, 0.0)], rebuilt=True)
assert rebuilt["lost"] is None and rebuilt["deviation_mm"]["max"] == 20.0, rebuilt
assert mesh_fidelity.require("head", rebuilt) == "FIDELITY head (rebuilt): deviation mm median 0.0 p95 0.0 max 20.0"

try:
    mesh_fidelity.compare(V, T, [])
except ValueError:
    pass
else:
    raise AssertionError("empty model must be an error")
print("FIDELITY TEST OK")
