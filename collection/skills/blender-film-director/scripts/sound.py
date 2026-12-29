"""sound.json -> out/mix.wav. Every sound sits on a beat of the story, so when a cut or a beat moves, the sound moves with it.
{"loudness": -16, "beds": [{"synth": "wind", "gain": -24, "from": 0, "to": 9}],
 "cues": [{"beat": "hit", "file": "assets/sfx/stone.wav", "gain": -3, "rate": 0.6, "offset": -0.02}, {"at": 2.5, "synth": "boom", "gain": -2, "low": 48}]}
every sound also takes: "pan" -1 left .. 1 right, "far" = a lowpass in Hz (far away, behind walls; lower = farther), "start" = skip the first seconds of the file, counted after rate. Cues also take "in" = seconds of fade-in and "cut" = length in seconds. A bed has "fade" instead, seconds in and out (.6); a file shorter than its bed repeats, each time from "start".
"hush": [{"from": 6.3, "to": 6.45, "gain": -16, "fade": 0.1, "back": 0.05, "all": true}] lowers the beds between two film seconds (they do not move with a cut): the short silence before a blow makes it sound twice as big.
It sinks in the fade seconds before "from" (.12) and comes back in the back seconds after "to" (= fade). all = every cue in that time too, also the blow itself: end to + back before it.
rate below 1 = slower and deeper: the quickest way to make a small sound big. all = true in a cue: at every place where the beat is seen again.
synth: boom (low push of air), thud (step), crack (stone, wood), rubble (falling pieces), whoosh, bell, wind, rumble. voice.wav in the film folder lowers everything under the words."""
import json, math, subprocess
from pathlib import Path
import numpy as np
SR = 48000


def _band(x, lo, hi):
    f = np.fft.rfft(x); k = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(f * (1 / (1 + (lo / np.maximum(k, 1e-3)) ** 4)) * (1 / (1 + (k / hi) ** 4)), len(x))


def synth(kind, q, seed):
    r = np.random.default_rng(seed); n = int(q.get("len", {"boom": 2.2, "thud": .9, "crack": .7, "rubble": 2.5, "whoosh": .7, "bell": 5., "wind": 10., "rumble": 4.}.get(kind, 1.)) * SR); t = np.arange(n) / SR; low = q.get("low", 46.); w = r.normal(0, 1, n); T = n / SR
    if kind == "boom": x = np.sin(2 * np.pi * (low * t + low * .6 * .07 * (1 - np.exp(-t / .07)))) * np.exp(-t * 2.6) + _band(w, 30, 160) * np.exp(-t * 5) * 2.2 + _band(w, 200, 1800) * np.exp(-t * 26) * .7
    elif kind == "thud": x = np.sin(2 * np.pi * low * t) * np.exp(-t * 9) + _band(w, 40, 260) * np.exp(-t * 13) * 2.4 + _band(w, 700, 3000) * np.exp(-t * 60) * .3
    elif kind in ("crack", "rubble"):
        x = np.zeros(n); many = q.get("n", 60 if kind == "rubble" else 14)
        for _ in range(many): a = int(min(r.exponential(T * (.28 if kind == "rubble" else .08)), T * .95) * SR); m = min(int(r.uniform(.02, .12) * SR), n - a); f = r.uniform(120, 1500); x[a:a + m] += _band(r.normal(0, 1, m), f * .6, f * 1.7) * np.exp(-np.arange(m) / m * 6) * r.uniform(.2, 1) if m > 64 else 0
    elif kind == "whoosh": e = np.sin(np.pi * np.clip(t / T, 0, 1) ** 1.6) ** 2; a, b = _band(w, 90, 420), _band(w, 500, 2200); x = (a * 1.5 * (1 - t / T) + b * .8 * t / T) * e
    elif kind == "bell": x = sum(a * np.sin(2 * np.pi * low * 2 * k * t + p) * np.exp(-t * d) for k, a, d, p in ((.5, .8, .35, 0), (1, 1, .5, 1), (1.19, .7, .7, 2), (1.5, .45, .9, .4), (2, .6, 1.1, 3), (2.52, .3, 1.7, 1), (3.01, .25, 2.4, 2))) + _band(w, 900, 5000) * np.exp(-t * 45) * .5
    elif kind == "wind": x = _band(w, 90, 520) * (.6 + .4 * np.sin(2 * np.pi * t / 6.3 + 1) * np.sin(2 * np.pi * t / 2.9))
    elif kind == "rumble": x = _band(w, 24, 95) * np.minimum(t / .5, 1) * np.minimum((T - t) / .8, 1)
    else: raise SystemExit(f"sound.json: there is no synth called {kind}")
    x = x / (np.abs(x).max() + 1e-9); k = min(240, n // 4); x[:k // 8] *= np.linspace(0, 1, k // 8); x[-k:] *= np.linspace(1, 0, k); return np.stack([x, np.roll(x, int(q.get("wide", .0) * SR))], 1)


def read(path, rate=1.):
    """Any sound file as stereo at 48 kHz. rate .5 = half as fast and an octave lower."""
    slow = f"aresample={SR},asetrate={int(SR * rate)},aresample={SR}"
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", slow, "-ac", "2", "-f", "f32le", "-"], capture_output=True)
    if b.returncode: raise SystemExit(f"cannot read {path}: {b.stderr.decode()[:200]}")
    return np.frombuffer(b.stdout, "<f4").reshape(-1, 2).astype("f8")


def place(x, c):
    """Where a sound stands: left or right, near or far, how it comes in."""
    x = x[int(c.get("start", 0) * SR):].copy()
    if not len(x): raise SystemExit(f"sound.json: there is nothing in {c.get('file') or c.get('synth')} after {c.get('start', 0)} s")
    if c.get("far"): x = np.stack([_band(x[:, i], 1., c["far"])[:len(x)] for i in (0, 1)], 1)
    if c.get("pan"): p = (c["pan"] + 1) * math.pi / 4; m = x.mean(1) * abs(c["pan"]); x = x * (1 - abs(c["pan"])) + np.stack([m * math.cos(p), m * math.sin(p)], 1) * 1.414
    if c.get("in"): k = min(int(c["in"] * SR), len(x)); x[:k] *= np.linspace(0, 1, k)[:, None]
    return x


def make(film, I):
    film = Path(film); q = json.loads((film / "sound.json").read_text(encoding="utf-8")); n = int(I["seconds"] * SR); cues, beds = np.zeros((n, 2)), np.zeros((n, 2)); seed = 0

    def add(mix, x, at, gain):
        a = int(round(at * SR)); x = x[max(-a, 0):]; a = max(a, 0); m = min(len(x), n - a)
        if m > 0: mix[a:a + m] += x[:m] * 10 ** (gain / 20)
    for c in q.get("cues", []):
        seed += 1; x = read(film / c["file"], c.get("rate", 1.)) if "file" in c else synth(c["synth"], c, seed)
        x = place(x, c)
        if "cut" in c: x = x[:int(c["cut"] * SR)].copy(); k = min(int(.15 * SR), len(x)); x[-k:] *= np.linspace(1, 0, k)[:, None]
        if "beat" in c and c["beat"] not in I["beats"]: raise SystemExit(f"sound.json: the beat {c['beat']} is never seen. Beats: {', '.join(I['beats'])}")
        for at in ([c["at"]] if "at" in c else I["beats"][c["beat"]] if c.get("all") else I["beats"][c["beat"]][:1]): add(cues, x, at + c.get("offset", 0.), c.get("gain", 0.))
    for b in q.get("beds", []):
        seed += 1; a, z = b.get("from", 0.), b.get("to") or I["seconds"]; m = int((z - a) * SR); x = read(film / b["file"], b.get("rate", 1.)) if "file" in b else synth(b["synth"], {**b, "len": z - a}, seed); x = place(x, {**b, "in": 0})          # `in` would come back at every repeat
        x = np.tile(x, (math.ceil(m / len(x)), 1))[:m].copy(); k = max(min(int(b.get("fade", .6) * SR), m // 2), 1); x[:k] *= np.linspace(0, 1, k)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]; add(beds, x, a, b.get("gain", -20.))
    for h in q.get("hush", []):
        if h["to"] <= h["from"]: raise SystemExit(f"sound.json: a hush must end after it begins, not from {h['from']} to {h['to']}")
        k, back = (max(int(s * SR), 1) for s in (h.get("fade", .12), h.get("back", h.get("fade", .12)))); a, z = int(h["from"] * SR), int(h["to"] * SR); e = np.interp(np.arange(n), [a - k, a, z, z + back], [0, 1, 1, 0]); g = 10 ** (h["gain"] * e / 20); beds *= g[:, None]
        if h.get("all"): cues *= g[:, None]
    mix = cues + beds
    voice = film / "voice.wav"
    if voice.exists():
        v = read(voice)[:n]; e = np.zeros(n); e[:len(v)] = np.abs(v).max(1) > .02; k = int(.25 * SR); c = np.cumsum(np.pad(e, (k // 2 + 1, k - k // 2 - 1))); c = np.append(c, c[-1]); e = (c[k:k + n] - c[:n]) / k; mix *= (1 - .68 * np.clip(e * 3, 0, 1))[:, None]; mix[:len(v)] += v
    mix /= max(np.abs(mix).max(), 1e-9) * 1.05; out = film / "out" / "mix.wav"; out.parent.mkdir(exist_ok=True); src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"]
    # one gain for the whole film, then a limiter. An automatic leveller would lift quiet steps to the level of the big hit
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *src, "-af", "loudnorm=print_format=json", "-f", "null", "-"], input=mix.astype("<f4").tobytes(), capture_output=True); t = p.stderr.decode()
    if p.returncode: raise SystemExit("ffmpeg could not measure the loudness: " + t[-300:])
    now = float(json.loads(t[t.rindex("{"):t.rindex("}") + 1])["input_i"]); gain = q.get("loudness", -16) - now if math.isfinite(now) else 0.
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", *src, "-af", f"volume={min(gain, 14.):.2f}dB,alimiter=limit=0.84:level=false:attack=3:release=120", "-t", str(I["seconds"]), str(out)], input=mix.astype("<f4").tobytes(), capture_output=True)
    if p.returncode: raise SystemExit("ffmpeg could not mix: " + p.stderr.decode()[:300])
    return out
