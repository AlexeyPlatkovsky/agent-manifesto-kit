---
name: sfx-creator
description: Create game sound effects with the local sfx-factory - search its licensed library, generate candidates with Stable Audio 3 (MLX, Small-SFX or Medium), clean one-shots, build seamless loops, layer ingredients into composite sounds, check spectrograms, put candidates on a listening board for the user's thumbs and comments, import that feedback, iterate, and export approved WAVs with attribution into a game project. Use whenever a game needs new or better sounds (footsteps, weapons, impacts, explosions, engines, ambience, UI), the user asks to generate or replace SFX, or pastes ratings/comments copied from an sfx board.
---

# SFX creator

The user's ears decide; you prepare candidates, rule out obvious failures by looking, and do the bookkeeping.
Never claim a sound is good. Spectrograms and metrics only show that it is *not obviously broken*.

## Prerequisites

- A local checkout of **sfx-factory** (FACTORY below). It is not shipped with this skill; the user supplies it.
  Resolve its location in this order and use the first that is set:
  1. the `SFX_FACTORY` environment variable;
  2. `paths.sfx_factory` in the project's `game-dev.json` (optional file; `~` expands, a relative path is relative
     to the project root).

  If neither is set, stop and ask the user where the factory lives. Never search the disk for it or guess a path.
- The factory's own runtime in `FACTORY/.venv`. If it is missing: `cd FACTORY && UV_CACHE_DIR=$PWD/.cache/uv uv sync --extra mlx`
  (needs [uv](https://docs.astral.sh/uv/); the MLX generator needs Apple Silicon).
- Verify with `FACTORY/.venv/bin/sfx --home FACTORY --help`: it prints one JSON object with `"ok": true`.

## The factory

It is one CLI with one SQLite library, immutable originals, recorded DSP lineage and licence evidence. Read
`FACTORY/AGENTS.md` once per session: it holds the rules (licences, lineage, what never to do) and every
command's contract. Call it from any project like this:

```sh
SFX="FACTORY/.venv/bin/sfx --home FACTORY"      # every reply is one JSON object on stdout
```

- All writes stay inside FACTORY (`runs/`, `exports/`, `library/`). Destinations for `board`/`export` must be new directories.
- Weights are local and pinned (`docs/data/model_files.json`); there are no implicit downloads.
- Never edit `stability_licence` in `FACTORY/config.toml`. Check its value there; only the user changes it.
- Generation needs `--allow-generator`, and it holds the machine-wide `~/.cache/local-3d/generate.lock`.
- If you change factory code, run `FACTORY/.venv/bin/python -m pytest --basetemp .cache/pytest -q` there.

## Stop conditions

- FACTORY is not configured, or the configured path has no `AGENTS.md` or no `.venv/bin/sfx`: ask the user, stop.
- The generation lock is held by another process: wait or report it; never delete the lock.
- `export` refuses an unverified licence: report the asset; never edit licence evidence to get past it.
- No ratings from the user yet: do not mark anything approved and do not deliver it as final.

## Git

Follow the project's and the factory's own Git rules. This skill creates no commits, tags or branches by itself;
commit in either repository only when the user asks, and only files this run created. Never push.

## Workflow

### 1. Brief per sound slot

Before generating, write a short table, one row per slot: the slot id the game uses (`step.heavy`, `shot.ML`,
`jet.loop`); what it is and where it plays; one-shot or loop; target length; how many variants the game
randomises between. Read the project's audio code to see how it plays sounds: buffers or files, mono or stereo,
positional or not.

### 2. Library first

Run `$SFX find "words" --limit 10`. You can add `--type library`, `--license-status verified` and duration filters.
Licensed CC0 packs (impact, UI, interface) often cover UI and simple foley; generated UI clicks tend to come out
harsh, so prefer the packs for UI. Put matching library sounds on the same board as the generated ones.

### 3. Generate a round (batch → one run)

Write a batch JSON, an array of items, and run `$SFX generate --batch FILE.json --allow-generator`. Each item:

```json
{"prompt": "TrackType: SFX, ...", "duration": 2, "seeds": 2, "seed_start": 0,
 "model": "medium", "cfg": 3, "negative": "music, repeated hits, ambience",
 "group": "Heavy step", "label": "medium p1", "tags": ["step.heavy", "<project>"]}
```

- **Models.** `sm-sfx` is the fast one (well under a second per clip on Apple Silicon): textures, noise beds and
  layer ingredients. `medium` is about 2–3× slower: tonal or sci-fi sounds (lasers, energy), clean single impacts
  and anything that must follow the prompt closely.
- **CFG.** `cfg: 3` with a `negative` prompt follows the description much better than `cfg: 1`, at twice the cost.
  The negative prompt is ignored when cfg is 1.
- **Prompt wording.** Write like Freesound metadata: start with `TrackType: SFX`, name the source object, the action
  and the recording ("single", "one-shot", "close microphone", "dry", "isolated"). Realistic durations:
  1.5–2.5 s for one-shots, 6–8 s of source for a loop.
- **A round:** 3 prompt variants × 2 seeds per slot. Vary the wording, not only the seed; seed-only variants sound alike.
- **Known failures and their fixes:**
  - Giant or mechanical footsteps from one prompt come out as a texture of several hits plus a hum. Generate the
    ingredients instead (deep boom impact, short clank or hydraulic burst) and layer them (step 4).
  - Walking sequences are useless: a game needs one take per foot plant.
  - Heavy-machine steps on soil often land best as an ordinary heavy step: a deep thud, slowed for mass, quiet,
    with no metallic tail. Offer that variant beside any metallic one and let the ratings decide.
  - "Seamless" in a prompt does not make a loop.
- `FACTORY/docs/prompting.md` holds the user-rated prompt notes; read it before a round and add to it after every rated round.

### 4. Process (each step is a recorded run; take the new ids from the results)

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

### 5. Look before the user listens

Run `$SFX check ID... [--loop]`, then open the `inspection.mel_png` and `waveform_png` images.
- Drop anything silent, with several events in a one-shot, in the wrong band entirely, or clipped into a plateau.
- An impact needs a sharp broadband attack, then a decay. A laser shows a falling pitch sweep. A loop's mel image
  should be flat across time.
- Technical flags are advisory. `LOOP_BOUNDARY_JUMP` on broadband noise is usually normal sample-to-sample movement;
  compare it with the signal's median step before calling it a click.

### 6. Board → the user's ears

1. Write a selection manifest `{"results": [{"asset_id", "board_group", "board_label"}, ...]}`. List originals for
   cleaned pairs and the derivatives themselves for loops and mixes (they carry their own group, label and hint).
2. Run `$SFX board MANIFEST.json --out runs/<project>-<round>`.
3. Serve the folder over loopback, because browser panes often show only static snapshots of `file://` pages:
   `python3 -m http.server 8765 --bind 127.0.0.1 --directory FACTORY/runs`. Use a system Python if a version-manager
   shim fails under your tool's server launcher; register the server with that launcher when the tool has one.
4. Open `http://localhost:8765/<board>/listening.html`.

On each card the user plays the sound (↻ loops it), switches original/cleaned, gives a thumb up or down and writes
a comment. The hint line shows the prompt or the mix recipe. The board's copy button for ratings and comments
copies `{schema_version, ratings, comments, labels}`, and the user pastes it into the chat.

### 7. Import and iterate

1. Save the pasted JSON exactly, as `runs/<board>/ratings-<date>.json`, and run `$SFX ratings import FILE`. It records
   approved or rejected status plus comments; a comment without a thumb keeps the status.
2. Read the comments together with `labels`; change prompts, layers, gains or rates for the next round.
3. Record what worked in `docs/prompting.md`. Never re-rate a sound yourself.

### 8. Deliver to the game

1. Run `$SFX export ID... --out exports/<project>-<name> --rate 48000 --pcm16`: stereo PCM16 with sidecars,
   `ATTRIBUTION.txt` and the Stability notices. Export refuses unverified licences.
2. Copy the WAVs into the project's asset folder under game slot names, with `ATTRIBUTION.txt` and the notice files.
3. Convert to mono or another format only in the project, and say so.
4. Wire the files into the project's audio code: keep its spatial mixing and variants, replace only the buffers.
5. Report any sound you ship whose listening status is still `unreviewed`.

## Output Contract

Emit `Skill: sfx-creator - output below`, then state:

- the factory location used and where it came from (`SFX_FACTORY` or `game-dev.json`);
- what was generated, with run ids, models and counts; what you rejected by looking, and why;
- the board URL; after import, how many approved, rejected and commented; what the next round changes;
- after delivery, which files went where, and any shipped sound still `unreviewed`.
