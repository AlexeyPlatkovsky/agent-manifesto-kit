"""HOW THINGS LOOK and where they stand. Nothing in here decides when something moves: story.py does.
build() makes everything once and returns it. Metres, Z is up. The starter: a small town at dusk, a stone giant of 12 m and a bell."""
from types import SimpleNamespace
from filmkit import *


def giant_body(h):
    """Bo, 12 m. Few big stones, small head, long arms: a heavy silhouette that reads as a black shape."""
    stone, dark, moss = mat("stone", "#a39784", light="#d8cdb4"), mat("stone dark", "#6f675f"), mat("moss", "#6d8a45"); eye = mat("eye", "#ffd873", glow=1.6)
    b = Biped("bo", h, arm=1.15, width=1.28)
    b.attach("pelvis", rock("hips", (1.6, 1.15, 1.1), dark, center=(0, 0, .1), seed=1), rock("belly", (1.35, 1.1, .95), stone, center=(0, .08, 1.0), seed=21))
    b.attach("chest", rock("torso", (2.2, 1.55, 1.85), stone, center=(0, .1, 1.35), seed=2), rock("back moss", (1.75, 1.2, .5), moss, center=(0, -.25, 2.75), seed=3))
    b.attach("head", rock("skull", (.84, .86, .88), stone, center=(0, .2, .72), seed=4), box("brow", (1.35, .3, .26), dark, center=(0, .98, .98), bevel=.06),
             *[box(f"eye{x}", (.26, .12, .17), eye, center=(x, 1.0, .74), line=False) for x in (-.34, .34)])
    for i, s in enumerate("LR"):
        b.attach("upper_arm." + s, rock("shoulder" + s, (.98, .98, .86), stone, center=(0, 0, -.12), seed=5 + i), rock("arm" + s, (.64, .66, 1.6), dark, center=(0, 0, -1.3), seed=7 + i))
        b.attach("forearm." + s, rock("forearm" + s, (.86, .88, 1.45), stone, center=(0, 0, -.95), seed=9 + i)); b.attach("hand." + s, rock("fist" + s, (.88, .84, .82), stone, center=(0, .05, -.4), seed=11 + i))
        b.attach("thigh." + s, rock("thigh" + s, (.9, .96, 1.95), dark, center=(0, 0, -1.4), seed=13 + i)); b.attach("shin." + s, rock("shin" + s, (.86, .92, 1.85), stone, center=(0, 0, -1.3), seed=15 + i))
        b.attach("foot." + s, box("foot" + s, (1.5, 2.5, .74), stone, center=(0, .42, -.17), bevel=.2))
    return b


def build():
    wall = [mat(f"wall{i}", c) for i, c in enumerate(("#e3bd8c", "#cf9a78", "#d8c7a4", "#b98a86"))]; roof = [mat(f"roof{i}", c) for i, c in enumerate(("#a8483c", "#8a3f44", "#7d5148"))]
    pane = (mat("pane", "#54607e"), mat("pane lit", "#ffcf6e", glow=1.25)); frame = mat("frame", "#f1e2c3"); road, walk, iron = mat("road", "#8f7f7c"), mat("sidewalk", "#b7a08d"), mat("iron", "#3d3a48")

    # light and air. sun() says where the light comes from; the low sun gives long shadows that show the size
    sun((.50, .70, .40), "#ffe9c4", 1.15); sky("#33518c", "#ffb163", cloud="#ffd9a0", cloud_dark="#d9798a", amount=.47, size=1.7, sun_from=(.10, .95, .13), sun_size=2.6)

    # the street runs along +Y, with a square on the right side in front of the bell
    boxes("ground", [((400, 400, .2), (0, 0, -.1), 0), ((3, 200, .16), (-7.2, 0, .08), 1), ((3, 60, .16), (7.2, -38, .08), 1)], road, walk, crease=180)
    for i in range(9): house(f"left{i}", (8.5 + 2 * rnd(i, 1), 8.5, 6 + 3 * int(3 * rnd(i))), wall[i % 4], roof[i % 3], pane, frame, at=(-13.4 - rnd(i, 3), -44 + i * 11.4, 0), turn=1.5708, seed=i)
    for i in range(3): house(f"right{i}", (9.5, 8.5, 6 + 3 * int(3 * rnd(i, 9))), wall[(i + 2) % 4], roof[(i + 1) % 3], pane, frame, at=(13.6, -43 + i * 11.6, 0), turn=-1.5708, seed=20 + i)
    for i in range(9): house(f"east{i}", (10.5, 10, 9 + 3 * int(4 * rnd(i, 5))), wall[i % 4], roof[i % 3], pane, frame, at=(33 + 3 * rnd(i, 6), -38 + i * 11.5, 0), turn=-1.5708, seed=40 + i)
    for i in range(12): house(f"north{i}", (10.5, 10, 9 + 3 * int(5 * rnd(i, 8))), wall[(i + 1) % 4], roof[i % 3], pane, frame, at=(-74 + i * 11.5, 52 + 5 * rnd(i, 6), 0), seed=60 + i)
    for i, y in enumerate((-30, -14, 2)): lamp_post(f"post{i}", iron, pane[1], at=(-5.4, y, 0), turn=-1.5708)
    lamp_post("post9", iron, pane[1], at=(12.0, 1.1, 0), turn=.2); boxes("wires", [((17.6, .05, .05), (0, y, z)) for y, z in ((-22, 11.2), (-21.6, 10.8), (-7, 9.4))], iron, line=False)
    car("car1", mat("car red", "#c8503f"), pane[0], iron, at=(-4.0, -3.5, 0), turn=.04); car("car2", mat("car blue", "#4f7d92"), pane[0], iron, at=(10.5, 21, 0), turn=1.2)

    # the bell hangs from its hinge: the origin of the object is the hinge, so turning it is enough
    bronze, wood = mat("bronze", "#c98d3a", light="#ffe09a"), mat("wood", "#7a5140"); hinge = V((0, 10, 11.4))
    boxes("gantry", [((.8, .8, 12.2), (x, 10, 6.1), 0, .06) for x in (-4.2, 4.2)] + [((10.4, .9, .9), (0, 10, 12), 0, .06), ((9, .5, .5), (0, 10, 9.9), 0)][:1], wood)
    bell = loft("bell", [(-4.6, 2.35, 2.35), (-4.35, 2.3, 2.3), (-3.9, 1.95, 1.95), (-3.1, 1.62, 1.62), (-2.0, 1.42, 1.42), (-1.2, 1.15, 1.15), (-.75, .7, .7), (-.6, .3, .3), (0, .25, .25)], bronze, at=hinge, crease=30); bell["hero"] = 1.                # white in the impact frame, like the giant

    man = person("watchman", mat("coat", "#3f5d7a"), mat("skin", "#e8b58e"), at=(5.3, 4.6, 0), turn=2.9, hat=mat("hat", "#2d2a3a")); lantern = lamp("lantern", (4.86, 4.75, .85), "#ffb45e", reach=3.6, bulb=.15)
    return SimpleNamespace(bo=giant_body(12.), bell=bell, hinge=hinge, man=man, lantern=lantern, dust=mat("dust", "#e9cfae", shade="#a98a94"), chip=mat("chip", "#8f8576"))
