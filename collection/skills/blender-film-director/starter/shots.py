"""CUTS AND CAMERAS, and the looks the whole film can wear. A shot has a kind, and the kind has a speed limit (see references/camera.md of the skill)."""
from filmkit import *

FILM = Film(title="The Bell", fps=24, size=(1920, 1080), on=2, line=("bo.chest", "bell"), look="A", looks={
    "A": dict(base="cel", line=2.4, haze="#f3b98c", haze_from=25, haze_to=260, haze_max=.72),                                   # evening, drawn
    "B": dict(base="cel", line=3.4, ink="#241a3a", haze="#8a86b8", haze_from=10, haze_to=120, haze_max=.85, shade_dark=.52, shade_mix=.5, grain=.024, bars=4 / 3),   # old tape: thick line, mist, 4:3
    "C": dict(base="soft", haze="#e8b28c", haze_from=25, haze_to=260, haze_max=.6, ambient=.55, grain=.006, halation=.25)})      # modern soft 3D

SHOTS = [
    Shot("01", 2.4, kind="hold", story=.45, subject="bo.head", hand=.25, shake={"step1": (.5, "bo.foot.L"), "step2": (.8, "bo.foot.R")}, keys=[.2, "step1", "step2"],
         note="Street height, behind the watchman: something very big is coming",
         cam=rail([(0, (4.5, 9.2, 1.25), (-.4, -5, 5.2), 24), (2.4, (4.5, 9.2, 1.25), (-.4, -5, 5.6), 24)])),
    Shot("02", 2.3, kind="move", subject="bo.head", hand=.15, shake={"step3": (.4, "bo.foot.L")}, keys=[.3, "step3"],
         note="Over the roofs: he walks to the bell, the town reaches his chest",
         cam=rail([(0, (7.9, -29.5, 12.2), (.4, 6, 7.4), 30), (2.3, (7.4, -26, 13.1), (.4, 7, 7.8), 30)])),
    Shot("03", 1.45, kind="move", subject="bo.head", keys=[.2, 1.35],
         note="From below, slow push: the arm goes back",
         cam=rail([(0, (9.6, 8.6, 1.5), (.4, 2.0, 7.8), 24), (1.45, (8.9, 7.8, 1.4), (.6, 1.8, 8.4), 24)])),
    Shot("04", 1.25, kind="hold", story=6.3, subject="bo.chest", stop={"hit": 4}, flash={"hit": 2}, rays="bo.hand.R", ones=["hit"], shake={"hit": 1.1}, keys=[.1, "hit", .75],
         note="From the side: fist and bronze meet in the middle of the picture",
         cam=rail([(0, (19.5, 3.2, 3.6), (0, 6.6, 7.6), 34), (1.25, (19.2, 3.2, 3.6), (0, 6.8, 7.6), 34)])),
    Shot("05", 3.0, kind="move", subject="bell", hand=.2, keys=[.4, 2.6],
         note="Wide and quiet: the bell swings, the dust settles",
         cam=rail([(0, (13.5, -11.5, 2.2), (.3, 7, 7.4), 27), (3, (15.2, -13.4, 2.5), (.6, 7, 7.8), 27)])),
]
