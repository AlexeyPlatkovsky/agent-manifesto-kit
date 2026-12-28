"""Which parts of a triangle set cross, lie in one plane or are swallowed (numpy only, used by mesh_report.py).

Works on world-space triangles, so it can be tested without Blender. Touching is not crossing: a crossing
needs both triangles to pass through each other over more than `eps` metres.
"""
import numpy as np

EPS = 1e-6


def _dot(a, b):
    return (a * b).sum(-1)


def _unit(a):
    return a / np.maximum(1e-16, np.linalg.norm(a, axis=-1, keepdims=True))


def _candidates(tri, eps):
    """Index pairs of triangles whose bounding boxes meet, by a sweep along y."""
    lo, hi = tri.min(1) - eps, tri.max(1) + eps
    order = lo[:, 1].argsort()
    starts = lo[order, 1]
    first, second = [], []
    for i in range(0, len(tri), 128):
        a = order[i:i + 128]
        b = order[i:np.searchsorted(starts, hi[a, 1].max(), side="right")]
        meet = hi[a, None, 1] >= lo[b, 1]
        for axis in (0, 2):
            meet &= (hi[a, None, axis] >= lo[b, axis]) & (hi[b, axis] >= lo[a, None, axis])
        u, v = np.where(meet)
        later = u < v  # b starts with the block itself, so this keeps each pair once
        first.append(a[u[later]])
        second.append(b[v[later]])
    return np.concatenate(first), np.concatenate(second)


def _interval(along, dist):
    """Range on the intersection line that a triangle covers; dist = signed distances to the other plane."""
    p, d = np.roll(along, -1, axis=1), np.roll(dist, -1, axis=1)
    share = dist / np.where(np.abs(dist - d) > 1e-15, dist - d, 1)
    at, cuts = along + share * (p - along), dist * d <= 0
    return np.where(cuts, at, np.inf).min(1), np.where(cuts, at, -np.inf).max(1)


def find(tri, eps=EPS):
    """Returns (crossing, coplanar): arrays of triangle index pairs.

    coplanar holds pairs that overlap in one plane and face the same way, which flicker when both are
    visible; a part resting flat on another faces the other way and is not listed.
    """
    tri = np.asarray(tri, float)
    if len(tri) < 2:
        return np.empty((0, 2), int), np.empty((0, 2), int)
    u, v = _candidates(tri, eps)
    normal = _unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    a, b, n, m = tri[u], tri[v], normal[u], normal[v]
    da = _dot(a - b[:, :1], m[:, None])
    db = _dot(b - a[:, :1], n[:, None])

    flat = np.flatnonzero((np.abs(da).max(1) < eps) & (np.abs(db).max(1) < eps) & (_dot(n, m) > 0.5))
    for poly in (a, b):  # separating axes: the edge normals of both triangles inside the plane
        for k in range(3):
            axis = _unit(np.cross(poly[flat, k] - poly[flat, k - 1], n[flat]))[:, None]
            s, t = _dot(a[flat], axis), _dot(b[flat], axis)
            flat = flat[(s.max(1) - t.min(1) > eps) & (t.max(1) - s.min(1) > eps)]

    cut = np.flatnonzero((da.min(1) < -eps) & (da.max(1) > eps) & (db.min(1) < -eps) & (db.max(1) > eps))
    line = _unit(np.cross(n[cut], m[cut]))[:, None]
    low_a, high_a = _interval(_dot(a[cut], line), da[cut])
    low_b, high_b = _interval(_dot(b[cut], line), db[cut])
    cut = cut[np.minimum(high_a, high_b) - np.maximum(low_a, low_b) > eps]
    return np.column_stack((u[cut], v[cut])), np.column_stack((u[flat], v[flat]))


def contains(tri, points, margin=0.0):
    """Which points are inside the closed surface, by parity of the triangles that one skew ray hits.

    With a margin, points closer to the surface than about that distance do not count.
    """
    ray = np.array([0.5377, 0.6291, 0.5617])
    ab, ac = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(ray, ac)
    det = _dot(ab, p)
    ok = np.abs(det) > 1e-18
    inv = 1 / np.where(ok, det, 1)
    result = np.ones(len(points), bool)
    moves = [np.zeros(3)] if not margin else np.vstack((np.eye(3), -np.eye(3))) * margin
    for move in moves:
        s = (np.asarray(points, float) + move)[:, None] - tri[:, 0]
        q = np.cross(s, ab)
        u, v, t = _dot(s, p) * inv, _dot(q, ray) * inv, _dot(ac, q) * inv
        result &= (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum(1) % 2 == 1
    return result


def parts_report(tri, part, names, closed, eps=EPS):
    """Crossing, coplanar and swallowed parts by name.

    tri: (n, 3, 3) world triangles; part: part index of each triangle; names, closed: one entry per part.
    A pair of a part with itself is a self-intersection.
    """
    tri, part = np.asarray(tri, float), np.asarray(part, int)
    crossing, coplanar = find(tri, eps)

    def group(pairs):
        found = {}
        for i, k in pairs:
            key = tuple(sorted((int(part[i]), int(part[k]))))
            found.setdefault(key, []).append((i, k))
        return [{"a": names[a], "b": names[b], "faces": len(hits),
                 "at": [round(float(c), 4) for c in tri[np.array(hits).ravel()].mean((0, 1))]}
                for (a, b), hits in sorted(found.items(), key=lambda item: -len(item[1]))]

    met = {tuple(sorted((int(part[i]), int(part[k])))) for i, k in crossing}
    report = {"crossing": group(crossing), "coplanar": group(coplanar), "inside": []}
    low = np.array([tri[part == i].min((0, 1)) for i in range(len(names))])
    high = np.array([tri[part == i].max((0, 1)) for i in range(len(names))])
    # Parts whose edges lie exactly in the other surface never pass through a triangle, and a swallowed
    # part touches nothing: sample points of each remaining pair for being inside the other one.
    for outer in (i for i in range(len(names)) if closed[i]):
        meet = ((low < high[outer] - eps) & (high > low[outer] + eps)).all(1)
        for inner in np.flatnonzero(meet):
            key = tuple(sorted((int(inner), outer)))
            if inner == outer or key in met:
                continue
            corners = np.unique(tri[part == inner].reshape(-1, 3), axis=0)
            points = corners[np.linspace(0, len(corners) - 1, min(len(corners), 64)).astype(int)]
            deep = contains(tri[part == outer], points, max(eps, 1e-5))
            if deep.all():
                report["inside"].append({"a": names[inner], "b": names[outer]})
            elif deep.any():
                met.add(key)
                report["crossing"].append({"a": names[key[0]], "b": names[key[1]], "faces": 0,
                                           "at": [round(float(c), 4) for c in points[deep][0]]})
    return report
