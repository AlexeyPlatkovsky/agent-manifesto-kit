---
name: sfx-creator
description: "Create game sound effects with the local sfx-factory: search its licensed library, generate with Stable Audio 3, clean, loop and layer, collect the user's ratings on a listening board, export approved WAVs with attribution. Use when a game needs new or better effects (steps, weapons, impacts, engines, ambience, UI) or the user pastes ratings from an sfx board. Not for downloading recordings (free-sounds), music (local-music-gen), speech (video-voiceover) or checks alone (local-audio-review)."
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
  The factory is private to its owner. A user who has none can still generate with Stability's own program and use
  `free-sounds`: read [references/stable-audio.md](references/stable-audio.md) and skip the rest of this file.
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
- Stable Audio 3 is under the Stability AI Community License: free below US$1M of yearly revenue, and commercial use
  needs a registration by the user at <https://stability.ai/community-license>. The outputs belong to the user.
- Never edit `stability_licence` in `FACTORY/config.toml`, the record of that registration. Only the user changes it.
- Generation needs `--allow-generator`, and it holds the machine-wide `~/.cache/local-3d/generate.lock`.
- If you change factory code, run `FACTORY/.venv/bin/python -m pytest --basetemp .cache/pytest -q` there.

## Limits

- FACTORY has no `AGENTS.md` or no `.venv/bin/sfx`: ask the user for the right path.
- The generation lock is held: wait or report it. Deleting it would break the run that holds it.
- `export` refuses an unverified licence: report the asset and leave the licence evidence as it is.
- Without the user's ratings nothing is approved or delivered as final.
- Commit in either repository only when the user asks, and only files this run created.

## Workflow

### 1. Brief per sound slot

Before generating, write a short table, one row per slot: the slot id the game uses (`step.heavy`, `shot.ML`,
`jet.loop`); what it is and where it plays; one-shot or loop; target length; how many variants the game
randomises between. Read the project's audio code to see how it plays sounds: buffers or files, mono or stereo,
positional or not.

### 2. Library first

Run `$SFX find "words" --limit 10`. You can add `--type library`, `--license-status verified` and duration filters.
Licensed CC0 packs (Kenney's impact, UI and interface sounds) often cover UI and simple foley; generated UI clicks tend to come out
harsh, so prefer the packs for UI. Nothing suitable in the library: `free-sounds` finds recordings, and
`$SFX index PATH --source SOURCE.json` imports them with their licence evidence. Put matching library sounds on the same board as the generated ones.

### 3. Generate and process

Read [references/recipes.md](references/recipes.md) first: the batch format, which model and CFG to use, prompt
wording, known failures, and the mix spec.

- `$SFX generate --batch FILE.json --allow-generator`: per slot 3 prompt wordings × 2 seeds; seed-only variants sound alike.
- One-shot: `$SFX process ID --clean --first-event`. Loop: `$SFX process ID --make-loop 2.5 --crossfade 0.3 --loop-gain-db -3`.
- Layers: `$SFX mix SPEC.json`; a mix inherits the strictest licence of its layers.

### 4. Look before the user listens

Run `$SFX check ID... [--loop]`, then open the `inspection.mel_png` and `waveform_png` images.
- Drop anything silent, with several events in a one-shot, in the wrong band entirely, or clipped into a plateau.
- An impact needs a sharp broadband attack, then a decay. A laser shows a falling pitch sweep. A loop's mel image
  should be flat across time.
- Technical flags are advisory. `LOOP_BOUNDARY_JUMP` on broadband noise is usually normal sample-to-sample movement;
  compare it with the signal's median step before calling it a click.

### 5. Board → the user's ears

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

### 6. Import and iterate

1. Save the pasted JSON exactly, as `runs/<board>/ratings-<date>.json`, and run `$SFX ratings import FILE`. It records
   approved or rejected status plus comments; a comment without a thumb keeps the status.
2. Read the comments together with `labels`; change prompts, layers, gains or rates for the next round.
3. Record what worked in `docs/prompting.md`. Never re-rate a sound yourself.
4. `$SFX delete ID... --reason TEXT` removes sounds for good. Use it only for sounds the user told you to discard.

### 7. Deliver to the game

1. Run `$SFX export ID... --out exports/<project>-<name> --rate 48000 --pcm16`: stereo PCM16 with sidecars,
   `ATTRIBUTION.txt` and the Stability notices. Export refuses unverified licences.
2. Copy the WAVs into the project's asset folder under game slot names, with `ATTRIBUTION.txt` and the notice files.
3. Convert to mono or another format only in the project, and say so.
4. Wire the files into the project's audio code: keep its spatial mixing and variants, replace only the buffers.
5. Report any sound you ship whose listening status is still `unreviewed`.

## Output

- the factory location and where it came from (`SFX_FACTORY` or `game-dev.json`);
- what was generated, with run ids, models and counts; what you rejected by looking, and why;
- the board URL; after import, how many were approved, rejected and commented, and what the next round changes;
- after delivery, which files went where, and any shipped sound still `unreviewed`.
