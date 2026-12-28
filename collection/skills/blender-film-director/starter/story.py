"""WHAT MOVES, WHEN AND HOW MUCH. How it looks is in world.py, how it is filmed in shots.py.
start(w) plans the story once and returns pose(t): it puts everything where it is at story second t and returns the points that cameras and checks may ask for.
pose(t) must give the same picture for the same t, in any order: no random(), no memory of the frame before."""
from filmkit import *

H = 12.; K = giant(H)                                          # K = 2.6: Bo moves 2.6 times slower than a person
HEIGHTS = {"bo": H}                                            # who is measured by the checks
STAND, STEPS = stride(H, (0, -9.3), 0., 4, .2, step=1.22, length=4.55, seed=4)
LANDS = sorted(s[2] for s in STEPS)
BEATS = {"step1": LANDS[0], "step2": LANDS[1], "step3": LANDS[2], "step4": LANDS[3], "wind": 5.0, "hit": 6.7, "rest": 9.2}
CONTACTS = [Contact("hit", "bo.hand.R", "bell", gap=1.18, slack=.2)]     # the wrist is one fist away from the bronze


def start(w):
    bo, walk = w.bo, Walk(H, STAND, STEPS); B = BEATS; top = B["wind"] + (B["hit"] - B["wind"]) * .7
    # weight: small dust at every landing, big dust and chips of stone at the blow
    dust = Dust("dust", w.dust, [(t, p, 2.5, .62, 1.8) for t, _, p in walk.landings()] + [(B["hit"], (0, 9.6, 11.6), 1.8, .55, 1.9)], n=35)
    chips = Pieces("chips", w.chip, burst(B["hit"], (0, 8.2, 8.4), 26, 6.5, .34, away=(0, -.6, .5), seed=3))
    legs = lambda t: (lambda a, b: (a.p.y - b.p.y) / 4.5)(*walk.feet(t)); arms = late(legs, .12 * K, .25 * K)      # the arms follow the legs, and come later
    look = late(lambda t: mix(t, [(0, .10), (3.6, .05), (B["wind"] + .4, -.12), (B["hit"], .10), (B["rest"], -.05)]), .05 * K, .1 * K)

    def ringing(t):                                            # a pendulum of 3 m: it swings slowly because it is big
        s = t - B["hit"]; return 0. if s <= 0 else .42 * math.exp(-.32 * s) * math.sin(math.sqrt(G / 3.) * s)

    def pose(t):
        feet = walk.feet(t); k = strike(t, B["wind"], B["hit"], B["rest"]); out = ease(t, B["hit"] + .55, B["rest"]); wound = ease(t, B["wind"], top) * (1 - out); go = rush(t, top, B["hit"], 2.4) * (1 - out); a = arms(t)
        # the hips push first, then the chest turns, the fist comes last: k moves the whole body, `go` only the hand
        pelvis = walk.pelvis(t) + V((0, .75 * k if k > 0 else 1.1 * k, -.35 * abs(k)))
        right = V((2.3, .5 + 1.5 * a, -1.5)).lerp(V((2.5, -2.5, 1.3)), wound), V((.1, 7.24, 8.3)), go
        left = V((-2.3, .5 - 1.5 * a, -1.5)).lerp(V((-1.9, 2.2, .9)), wound), None, 0.
        pts = bo.pose(pelvis, feet, turn=walk.turned(t), lean=.05 + (.13 * k if k > 0 else .10 * k), roll=.035 * walk.swayed(t), twist=-.10 * a + (.45 * k if k > 0 else 1.5 * k), bow=.05, head=(-.6 * (.45 * k if k > 0 else 1.2 * k), look(t), 0.), hands=(left, right))
        w.bell.rotation_euler.x = ringing(t); dust.pose(t); chips.pose(t)
        return gather(pts, {"bell": w.hinge + V((0, 0, -3)), "man": w.man.location + V((0, 0, 1.6))})
    return pose


# Step 3, the audition: the poses the story needs, as story seconds or as functions of w.
POSES = {"stands": 0, "passes": 2.0, "lands": LANDS[1], "winds up": 6.1, "hits": BEATS["hit"], "comes back": 8.2}
