"""Print what crossing.py reports for pairs of boxes: python3 blender-model-from-sheet-crossing.py SCRIPTS_DIR"""
import json
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
from crossing import parts_report  # noqa: E402

QUADS = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(low, high):
    low, high = np.array(low, float), np.array(high, float)
    v = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)]) * (high - low) + low
    return np.array([[v[i] for i in t] for a, b, c, d in QUADS for t in ((a, b, c), (a, c, d))])


# An octahedron whose middle ring lies exactly in the top of the box: no triangle passes through another.
tips = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) * .3 + [.5, .5, 1]
octahedron = tips[np.array([(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)])]
base = box((0, 0, 0), (1, 1, 1))
cases = {
    "through": box((.5, .3, .3), (1.5, .6, .7)), "resting": box((.2, .2, 1), (.7, .7, 2)),
    "swallowed": box((.2, .2, .2), (.7, .7, .7)), "flicker": box((.2, .2, -.5), (.7, 1, 0)) + [0, 0, 1],
    "apart": box((3, 0, 0), (4, 1, 1)), "ring": octahedron,
}
print(json.dumps({name: parts_report(np.concatenate((base, other)), [0] * len(base) + [1] * len(other),
                                     ["base", "other"], [True, True]) for name, other in cases.items()}))
