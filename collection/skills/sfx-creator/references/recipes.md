# Generation and processing recipes

## Generate a round

Write a batch JSON, an array of items, and run `$SFX generate --batch FILE.json --allow-generator`. Each item:

```json
{"prompt": "TrackType: SFX, ...", "duration": 2, "seeds": 2, "seed_start": 0,
 "model": "medium", "cfg": 3, "negative": "music, repeated hits, ambience",
 "group": "Heavy step", "label": "medium p1", "tags": ["step.heavy", "<project>"]}
```

- **Models.** `sm-sfx` is the fast one (0.7 s per clip on an M5 Pro): textures, noise beds and layer ingredients.
  `medium` takes 1.7 s: tonal or sci-fi sounds (lasers, energy), clean single impacts
  and anything that must follow the prompt closely.
- **CFG.** `cfg: 3` with a `negative` prompt follows the description much better than `cfg: 1`, at twice the cost.
  The negative prompt is ignored when cfg is 1.
- **Prompt wording.** Write like Freesound metadata: start with `TrackType: SFX`, name the source object, the action
  and the recording ("single", "one-shot", "close microphone", "dry", "isolated"). Realistic durations:
  1.5–2.5 s for one-shots, 6–8 s of source for a loop.
- **A round:** 3 prompt variants × 2 seeds per slot. Vary the wording, not only the seed; seed-only variants sound alike.
- **Wording that a listener approved:** "Single footstep on hard concrete floor, rubber sole, short soft thud with a
  tiny scrape, close microphone, no echo, isolated sound effect"; "one-shot cinematic impact, deep sub boom hit" as the
  low layer of a heavy step. For creatures vary the action of the voice (raspy growl, snarl, moan, choke), not the seed.
- **Known failures and their fixes:**
  - Giant or mechanical footsteps from one prompt come out as a texture of several hits plus a hum. Generate the
    ingredients instead (deep boom impact, short clank or hydraulic burst) and layer them (Process).
  - Walking sequences are useless: a game needs one take per foot plant.
  - Heavy-machine steps on soil often land best as an ordinary heavy step: a deep thud, slowed for mass, quiet,
    with no metallic tail. Offer that variant beside any metallic one and let the ratings decide.
  - "Seamless" in a prompt does not make a loop.
- `FACTORY/docs/prompting.md` holds the user-rated prompt notes; read it before a round and add to it after every rated round.

## Process

- **One-shot:** `$SFX process ID --clean --first-event` removes hum and pre-clicks, keeps the strongest event and
  fades out. The board pairs the cleaned version with its original automatically.
- **Loop:** `$SFX process ID --make-loop 2.5 --crossfade 0.3 --loop-gain-db -3` takes the steady middle section and
  crossfades the tail into the head (equal power). Raise the gain margin if flagged `PEAK_ABOVE_FULL_SCALE`.
- **Layered composite:** write a spec and run `$SFX mix SPEC.json`. A mix inherits the strictest licence of its layers.

  ```json
  {"layers": [{"asset_id": "<boom clean>", "gain_db": 0, "rate": 0.85},
              {"asset_id": "<clank clean>", "gain_db": -8, "delay_s": 0.005, "rate": 0.8},
              {"asset_id": "<servo clean>", "gain_db": -16, "delay_s": 0.12, "trim": [0, 0.3]}],
   "peak_dbfs": -1, "fade_out_s": 0.06, "group": "...", "label": "mix-A"}
  ```

  - `rate` below 1 is varispeed: lower and heavier, which reads as mass.
  - Level-match the layers first: subtract each layer's own peak (in dB) from the gain you intend.
  - If `FACTORY/docs/` holds a worked round script (clean, loop, mix and board), read it before the first round.
