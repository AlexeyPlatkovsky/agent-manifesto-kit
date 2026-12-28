"""WHEN and HOW MUCH. Every tool is a pure function of time, so any frame can be drawn alone, in any order, on any worker.
Times are seconds, lengths are metres, angles are radians. Values can be numbers, tuples or Vectors.
ease, mix, late, swing, path and the walk idea come from nocodehack/film-director (Apache-2.0), rewritten for Blender (Z is up)."""
import json, math, os
from mathutils import Vector

V = Vector
G = 9.81                                                       # real gravity: debris only looks big when it falls like real debris


def clamp(x, a=0., b=1.): return min(max(x, a), b)
def bump(x): return math.exp(-x * x)
def _val(x): return Vector(x) if isinstance(x, (tuple, list)) else x


def giant(height):
    """How many times slower a body of this height moves than a person. 1.75 m -> 1, 12 m -> 2.6, 40 m -> 4.8, 80 m -> 6.8.
    It is the physical truth and a starting point, not a law: used on everything it is dull. Full in low street shots, about half in high shots."""
    return math.sqrt(height / 1.75)


def rnd(*k):
    """A number from 0 to 1 that is always the same for the same arguments."""
    n = 2166136261
    for x in k:
        for b in repr(x).encode(): n = ((n ^ b) * 16777619) & 0xffffffff
    n ^= n >> 15; n = (n * 2246822519) & 0xffffffff; n ^= n >> 13
    return n / 4294967296


def noise(x, seed=0):
    i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
    return rnd(i, seed) * (1 - f) + rnd(i + 1, seed) * f


def ease(t, a, b):
    """0 before a, 1 after b, soft at both ends. With b before a it goes from 1 to 0."""
    x = clamp((t - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10)


def rush(t, a, b, power=3.):
    """0 before a, 1 at b, slow start and full speed at the end: something heavy that falls or hits."""
    return clamp((t - a) / (b - a)) ** power


def mix(t, keys):
    """A value from a list of (time, value). It rests on every value."""
    v = _val(keys[0][1]); v = v.copy() if isinstance(v, Vector) else v
    for (a, x), (b, y) in zip(keys, keys[1:]): v = v + (_val(y) - _val(x)) * ease(t, a, b)
    return v


def path(rows):
    """One smooth curve through all rows (time, value, value...). Starts and stops slowly, never stops in between."""
    rows = [(r[0], [_val(x) for x in r[1:]]) for r in rows]; n = len(rows)

    def slope(i, c):
        return rows[0][1][c] * 0 if i in (0, n - 1) else (rows[i + 1][1][c] - rows[i - 1][1][c]) * (1 / (rows[i + 1][0] - rows[i - 1][0]))

    def at(t):
        if n == 1: return rows[0][1]
        t = clamp(t, rows[0][0], rows[-1][0]); i = max(next(i for i, r in enumerate(rows) if r[0] >= t), 1) - 1
        (ta, a), (tb, b) = rows[i], rows[i + 1]; d = tb - ta; k = (t - ta) / d
        return [a[c] * ((1 + 2 * k) * (1 - k) ** 2) + slope(i, c) * (d * k * (1 - k) ** 2) + b[c] * (k * k * (3 - 2 * k)) - slope(i + 1, c) * (d * k * k * (1 - k)) for c in range(len(a))]
    return at


def late(move, delay, soft):
    """The same movement, some time later and softer. For a person: head .1, body .3. For a giant multiply both by giant(height)."""
    ks = [(k, 1 - abs(k)) for k in (-.75, -.45, -.15, .15, .45, .75)]; total = sum(w for _, w in ks)

    def at(t):
        s = None
        for k, w in ks:
            v = _val(move(t - delay + k * soft)) * (w / total); s = v if s is None else s + v
        return s
    return at


def swing(move, speed, brake, seconds, start=0.):
    """Something that hangs or wobbles: follows with its own weight, goes too far, comes back, stops last.
    speed = swings per second (slower for big things), brake = 0 never stops .. 1 no overshoot. Simulated once for start..start+seconds."""
    step = 1 / 240; w = speed * 2 * math.pi; x = _val(move(start)); x = x.copy() if isinstance(x, Vector) else x; v = x * 0; saved = []
    for i in range(int((seconds + 1) / step) + 1):
        saved.append(x.copy() if isinstance(x, Vector) else x)
        v = v + ((_val(move(start + i * step)) - x) * (w * w) - v * (2 * brake * w)) * step; x = x + v * step

    def at(t):
        i = clamp((t - start) / step, 0, len(saved) - 2); k = int(i); return saved[k] + (saved[k + 1] - saved[k]) * (i - k)
    return at


def strike(t, start, hit, rest, back=.35):
    """A blow as one number: 0 at rest, -back at the end of the slow wind-up, 1 at the hit, held a moment, 0 again at `rest`.
    Two thirds of the time go into the wind-up: the viewer has to see it coming, and weight is read there."""
    top = start + (hit - start) * .68; hold = hit + (rest - hit) * .3
    if t <= top: return -back * ease(t, start, top)
    if t <= hit: return -back + (1 + back) * rush(t, top + (hit - top) * .15, hit, 2.6)
    return 1 - ease(t, hold, rest)


def load_words(folder):
    p = os.path.join(folder, "voice.words.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def word(words, name, otherwise):
    """The second when a spoken word starts, from voice.words.json [{"w","s","e"}]. Without a voice you get the other number."""
    if not words: return otherwise
    clean = lambda s: "".join(c for c in s.lower() if c.isalnum() or c == "'")
    for w in words:
        if clean(w["w"]) == clean(name): return w["s"]
    raise ValueError(f'The voice never says "{name}"')
