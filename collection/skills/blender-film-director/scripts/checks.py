"""Reads out/motion.json and says what is wrong, where and why. FAIL = broken, WARN = look at it and decide.
The numbers find what the eye misses on stills. They do not say that a shot is beautiful: for that look at the pictures.
The idea of limits for the camera comes from nocodehack/film-director (Apache-2.0); the checks here are new."""
import math

KINDS = {"hold": (3, 1.5), "move": (14, 3), "follow": (45, 9), "orbit": (35, 4), "whip": (None, None), "free": (None, None)}
sub = lambda a, b: [x - y for x, y in zip(a, b)]
size = lambda a: math.sqrt(sum(x * x for x in a))
unit = lambda a: [x / (size(a) or 1) for x in a]


def check(m):
    fps = m["fps"]; out = []; add = lambda level, what, at, text: out.append(dict(level=level, check=what, at=at, text=text)); frames = m["frames"]; shots = []
    for s in m["shots"]: shots.append((s, frames[s["first"]:s["first"] + s["count"]]))
    sec = lambda s, f: round((s["first"] + f) / fps, 2)

    # camera: turn speed and jolts, with a limit for each kind of shot
    for s, fr in shots:
        lim, jolt = KINDS[s["kind"]]; d = [unit(sub(f["look"], f["cam"])) for f in fr]; turn = [math.degrees(math.acos(max(-1, min(1, sum(a * b for a, b in zip(x, y)))))) * fps for x, y in zip(d, d[1:])]
        if lim and turn:
            w = max(range(len(turn)), key=turn.__getitem__)
            if turn[w] > lim: add("FAIL", "camera", sec(s, w), f"shot {s['name']} ({s['kind']}) turns {turn[w]:.0f} deg/s, limit {lim}. Slow it down, or call it follow / whip if the speed is the idea")
            j = [abs(a - b) for a, b in zip(turn, turn[1:])]
            if j and max(j) > jolt: w = j.index(max(j)); add("FAIL", "camera", sec(s, w + 1), f"shot {s['name']}: the turn jumps by {j[w]:.1f} deg/s in one frame, limit {jolt}. Add or move a row in its rail")
        far = [size(sub(f["look"], f["cam"])) or 1 for f in fr]; step = [size(sub(b["cam"], a["cam"])) * fps for a, b in zip(fr, fr[1:])]; push = [abs(b - a) / far[i] for i, (a, b) in enumerate(zip(step, step[1:]))]
        if lim and push and max(push) > .12: w = push.index(max(push)); add("FAIL", "camera", sec(s, w + 1), f"shot {s['name']}: the camera jerks, speed changes by {push[w]:.2f} distances/s in one frame, limit 0.12")
        close = [f for f in fr if "view" in f and f["view"]["inside"]]
        if close: add("FAIL", "camera", sec(s, close[0]["f"]), f"shot {s['name']}: the camera is inside {close[0]['view']['inside']}")

    # subject visible, size readable, depth
    for s, fr in shots:
        v = [f for f in fr if "view" in f]; sub_ = [f for f in v if "subject" in f["view"]]
        if sub_:
            hid = [f for f in sub_ if f["view"]["subject"]["blocked"]]; off = [f for f in sub_ if not f["view"]["subject"]["inside"]]
            if len(hid) > .34 * len(sub_): add("WARN", "subject", sec(s, hid[0]["f"]), f"shot {s['name']}: the subject is hidden by {hid[0]['view']['subject']['blocked']} in {len(hid)} of {len(sub_)} samples")
            if len(off) > .34 * len(sub_): add("WARN", "subject", sec(s, off[0]["f"]), f"shot {s['name']}: the subject is outside the picture in {len(off)} of {len(sub_)} samples")
        else: add("WARN", "subject", sec(s, 0), f"shot {s['name']} names no subject, so nobody checks if the viewer can see it")
        if m["heights"] and max(m["heights"].values()) > 5 and not any(k[1] > .012 for f in v for k in f["view"]["refs"]): add("WARN", "size", sec(s, 0), f"shot {s['name']}: no door, car, person or lamp post of readable size in the picture, so the giant has no size here")
        d = [sum(f["view"]["depth"][i] for f in v) / len(v) for i in range(3)] if v else [1, 1, 1]
        if d[0] < .006: add("WARN", "depth", sec(s, 0), f"shot {s['name']}: nothing stands near the camera. Something close (roof edge, wires, car) gives depth and size")
        if d[2] < .02: add("WARN", "depth", sec(s, 0), f"shot {s['name']}: nothing is far away, the picture ends right behind the subject")

    # the line between two figures: left stays left
    for (a, fa), (b, fb) in zip(shots, shots[1:]):
        x, y = fa[-1].get("line"), fb[0].get("line")
        if x and y and x[2] and y[2] and not b.get("cross") and (x[0] - x[1]) * (y[0] - y[1]) < 0 and min(abs(x[0] - x[1]), abs(y[0] - y[1])) > .04: add("FAIL", "line", sec(b, 0), f"cut {a['name']} -> {b['name']}: the two sides swap places on screen. Move the camera to the other side, or set cross=True if this is the idea")

    # feet, stretched limbs, balance, jumps. Only while the story runs on without a cut in time
    names = sorted({k for f in frames for k in f.get("feet", {})}); slid = {}
    for a, b in zip(frames, frames[1:]):
        dt = b["t"] - a["t"]
        if a["shot"] != b["shot"] and not 0 < dt < 2.5 / fps: continue
        h = lambda n: m["heights"].get(n.split(".")[0], 1.75)
        for k in names:
            x, y = a.get("feet", {}).get(k), b.get("feet", {}).get(k)
            if x and y and x[0] and y[0]:
                d = size(sub(y[1], x[1]))
                if d > slid.get(k, (0,))[0]: slid[k] = (d, b)
        for k, p in b["points"].items():
            q = a["points"].get(k); who = k.split(".")[0]
            if q and who in m["heights"] and size(sub(p, q)) > .45 * h(k) and dt > 0: add("FAIL", "jump", _at(m, b), f"{k} moves {size(sub(p, q)):.1f} m in one frame ({size(sub(p, q)) / h(k):.0%} of the height). A missing key or a wrong side?"); break
    for k, (d, f) in slid.items():
        if d > .001 * m["heights"].get(k.split(".")[0], 1.75): add("FAIL", "feet", _at(m, f), f"the planted foot {k} slides {d * 100:.1f} cm in one frame")
    for k in names:
        low = min(((f["feet"][k][1][2] - f["ground"][k], f) for f in frames if k in f.get("feet", {})), key=lambda x: x[0])
        if low[0] < -.01 * m["heights"].get(k.split(".")[0], 1.75): add("FAIL", "feet", _at(m, low[1]), f"the foot {k} goes {-low[0]:.2f} m into the ground")
    worst = {}
    for f in frames:
        for k, v in f.get("short", {}).items():
            if v > worst.get(k, (0,))[0]: worst[k] = (v, f)
    for k, (v, f) in worst.items():
        if v > .02 * m["heights"].get(k.split(".")[0], 1.75): add("WARN", "reach", _at(m, f), f"{k} is {v:.2f} m too short for its goal, so it stops before it")
    lean = {}
    for f in frames:
        for k, (com, sup, both) in f.get("balance", {}).items():
            if both and len(sup) == 2:
                a, b = sup[0][:2], sup[1][:2]; ab = sub(b, a); L = sum(x * x for x in ab) or 1e-9; u = max(0, min(1, sum(x * y for x, y in zip(sub(com[:2], a), ab)) / L)); d = size(sub(com[:2], [a[0] + ab[0] * u, a[1] + ab[1] * u])) / m["heights"].get(k, 1.75)
                if d > lean.get(k, (0,))[0]: lean[k] = (d, f)
    for k, (d, f) in lean.items():
        if d > .16: add("WARN", "balance", _at(m, f), f"{k} stands on both feet but its weight is {d:.0%} of its height outside them. It should be falling or stepping")

    # steps too quick for the size
    for who, h in m["heights"].items():
        land = []
        for a, b in zip(frames, frames[1:]):
            for k in names:
                if k.startswith(who + ".") and k in a.get("feet", {}) and k in b.get("feet", {}) and not a["feet"][k][0] and b["feet"][k][0]: land.append((b["t"], b))
        land.sort(key=lambda x: x[0]); gaps = [(y[0] - x[0], y[1]) for x, y in zip(land, land[1:]) if y[0] - x[0] > .05]
        if gaps:
            g, f = min(gaps, key=lambda x: x[0]); real = .52 * math.sqrt(h / 1.75)
            if g < .45 * real: add("WARN", "weight", _at(m, f), f"{who} ({h:g} m) puts its feet down {g:.2f} s apart; a body of this size walks at about {real:.1f} s and runs at about {real * .5:.1f} s. Quicker looks small")

    # blows that must land
    for c in m["contacts"]:
        at = (m["beats"].get(c["beat"]) or [None])[0]; at = at and round(at, 2); name = f"{c['point']} on {', '.join(c['objects'])[:40]} at '{c['beat']}'"
        if c["at"] is None: add("FAIL", "contact", at, name + ": the target has no surface"); continue
        off = c["at"] - c["gap"]
        if off > c["slack"]: add("FAIL", "contact", at, f"{name}: does not touch, {off:.2f} m of air are left")
        elif off < -c["slack"] - .25 * c["gap"]: add("FAIL", "contact", at, f"{name}: goes {-off:.2f} m into the target")
        if c["before"] is not None and c["before"] - c["gap"] < c["slack"]: add("WARN", "contact", at, f"{name}: it is already touching just before the blow, so there is no blow")
    return out


def _at(m, f):
    s = next(s for s in m["shots"] if s["name"] == f["shot"]); return round((s["first"] + f["f"]) / m["fps"], 2)


NAMES = ["camera", "subject", "size", "depth", "line", "feet", "reach", "jump", "balance", "weight", "contact"]


def report(m):
    r = check(m); lines = []
    for n in NAMES:
        x = [k for k in r if k["check"] == n]; state = "FAIL" if any(k["level"] == "FAIL" for k in x) else "warn" if x else "ok"
        lines.append(f"{n:8} {state}")
        for k in sorted(x, key=lambda k: k["at"] or 0): lines.append(f"    {k['level']} {k['at'] if k['at'] is not None else '?'} s  {k['text']}")
    return r, "\n".join(lines)
