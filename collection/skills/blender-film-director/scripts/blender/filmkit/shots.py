"""CUTS AND CAMERA. A film is a list of shots. Each shot has its own camera and its own clock into the story,
so the same blow can be seen twice, slowly, or stopped for three frames at the moment of contact."""
import math
from mathutils import Matrix, Vector
from .timing import V, noise, path

# How fast the view may turn (degrees per second) and how much this may change from one frame to the next. None = free.
KINDS = {"hold": (3, 1.5), "move": (14, 3), "follow": (45, 9), "orbit": (35, 4), "whip": (None, None), "free": (None, None)}


class Cam:
    def __init__(self, pos, look, lens=35., roll=0.): self.pos, self.look, self.lens, self.roll = Vector(pos), Vector(look), float(lens), roll
    def matrix(self):
        m = (self.look - self.pos).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(self.roll, 4, "Z"); m.translation = self.pos; return m


class Film:
    """fps, size, looks={"A": {...}, ...} and which one is used, on = how many frames a pose is held (1 smooth, 2 classic drawn animation, 3 limited),
    line = two tracked points that must keep their left-right order from cut to cut, blur = sub-frames for motion blur (soft look only)."""
    def __init__(self, looks, look, fps=24, size=(1920, 1080), on=1, line=None, blur=1, title=""): self.looks, self.look, self.fps, self.size, self.on, self.line, self.blur, self.title = looks, look, fps, tuple(size), on, line, blur, title


class Shot:
    """Shot("03", 1.5, kind="hold", cam=rail(...), subject="hero.head", note="what the viewer must understand")
    story  second of the story where it begins; None = goes on from the end of the shot before
    speed  1 normal, .5 slow motion, or a function of the seconds inside the shot
    stop   {"hit": 3}: the figures freeze for 3 frames at this beat (weight!), the camera lives on
    ones   beats around which poses change on every frame, although the film is `on` twos
    flash  {"hit": 2}: impact frames, first white figure on black, then the negative. rays: a tracked point where speed lines meet during the flash
    shake  {"hit": .4} degrees, or {"hit": (.4, "hero.hand.R")}: then it arrives after distance / 343 m/s, late like the real sound
    hand   degrees of slow hand-held drift. keys: moments for the storyboard, seconds inside the shot or beat names
    subject what must be visible, cross=True: this cut may cross the line on purpose"""
    def __init__(self, name, seconds, cam, kind="hold", story=None, speed=1., stop=None, ones=(), on=None, flash=None, rays=None, shake=None, hand=0., keys=None, subject=None, cross=False, fstop=None, note=""):
        if kind not in KINDS: raise ValueError(f"shot {name}: kind {kind} is not one of {list(KINDS)}")
        self.__dict__.update(name=str(name), seconds=seconds, cam=cam, kind=kind, story=story, speed=speed, stop=stop or {}, ones=tuple(ones), on=on, flash=flash or {}, rays=rays, shake=shake or {}, hand=hand, keys=keys, subject=subject, cross=cross, fstop=fstop, note=note)


def rail(rows):
    """Camera from a table: (seconds in the shot, position, look at, lens[, roll]). Position and look are points, names of tracked points ("hero.head"),
    or (name, (dx, dy, dz)). The look runs .12 s ahead of the position, as an operator does."""
    def cam(u, P):
        def at(x): return P(x) if isinstance(x, str) else P(x[0]) + V(x[1]) if isinstance(x[0], str) else V(x)
        full = [(r[0], at(r[1]), at(r[2]), float(r[3]), float(r[4]) if len(r) > 4 else 0.) for r in rows]; c = path(full); a, b = c(u), c(u + .12); return Cam(a[0], b[1], a[2], a[3])
    return cam


class Timeline:
    def __init__(self, film, shots, beats):
        self.film, self.shots, self.beats = film, shots, beats; self.frames = []; fps = film.fps; end = 0.; names = set()
        for s in shots:
            if s.name in names: raise ValueError(f"two shots are called {s.name}")
            names.add(s.name); n = max(round(s.seconds * fps), 1); t = s.story if s.story is not None else end; t = beats[t] if isinstance(t, str) else t; s.first, s.count, s.T = len(self.frames), n, []; left = {b: k for b, k in s.stop.items()}; wait = 0
            for b in (*s.stop, *s.flash, *s.shake, *s.ones):
                if b not in beats: raise ValueError(f"shot {s.name}: there is no beat called {b}")
            for f in range(n):
                if wait: wait -= 1; s.T.append(t); continue
                if f: t += (s.speed(f / fps) if callable(s.speed) else s.speed) / fps
                hit = next((b for b in left if s.T and s.T[-1] < beats[b] <= t + 1e-6), None)
                if hit: t = beats[hit]; wait = left.pop(hit)
                s.T.append(t)
            end = s.T[-1] + (s.speed(n / fps) if callable(s.speed) else s.speed) / fps
            self.frames += [(s, f) for f in range(n)]

    def seconds(self): return len(self.frames) / self.film.fps
    def find(self, s, x):
        """Frame inside shot s for seconds in the shot or for a beat name; None when the beat is not in it."""
        if not isinstance(x, str): return min(max(round(x * self.film.fps), 0), s.count - 1)
        return next((f for f, t in enumerate(s.T) if t >= self.beats[x] - 1e-6), None) if s.T[0] <= self.beats[x] <= s.T[-1] + 1 / self.film.fps else None

    def pose_time(self, s, f):
        """The story second whose pose is drawn. On twos every second frame repeats, except around `ones`, and a beat never falls between two drawings."""
        on = s.on or self.film.on; t = s.T[f]
        if on == 1 or any(abs(t - self.beats[b]) < 5 / self.film.fps for b in s.ones) or any(abs(t - self.beats[b]) < 1.5 / self.film.fps for b in (*s.stop, *s.flash)): return t
        return s.T[f - f % on]

    def flash_at(self, s, f):
        for b, n in s.flash.items():
            k = self.find(s, b)
            if k is not None and k <= f < k + n: return 1 + (f - k) % 2
        return 0

    def film_beats(self):
        """Where every beat is seen in the finished film, in seconds: [first time, second time, ...]. The sound uses this."""
        out = {}
        for b in self.beats:
            for s in self.shots:
                k = self.find(s, b)
                if k is not None: out.setdefault(b, []).append((s.first + k) / self.film.fps)
        return out

    def camera(self, s, f, P, clean=False):
        u = f / self.film.fps; c = s.cam(u, P)
        if clean: return c
        yaw = pitch = roll = 0.
        if s.hand: k = math.radians(s.hand); yaw, pitch, roll = k * (noise(u * .8, 1) - .5) * 2, k * (noise(u * .7, 2) - .5) * 2, k * (noise(u * .5, 3) - .5)
        for b, deg in s.shake.items():
            k = self.find(s, b)
            if k is None: continue
            x = u - k / self.film.fps
            if isinstance(deg, (tuple, list)): x -= (P(deg[1]) - c.pos).length / 343; deg = deg[0]
            if x >= 0: a = math.radians(deg) * math.exp(-x * 5); yaw += a * (noise(x * 13, 5) - .5) * 1.4; pitch += a * math.cos(x * 48) * .9; roll += a * (noise(x * 9, 7) - .5)
        if yaw or pitch or roll:
            d = c.look - c.pos; m = c.matrix().to_3x3() @ Matrix.Rotation(yaw, 3, "Y") @ Matrix.Rotation(pitch, 3, "X"); c = Cam(c.pos, c.pos + m @ V((0, 0, -d.length)), c.lens, c.roll + roll)
        return c
