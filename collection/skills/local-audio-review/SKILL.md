---
name: local-audio-review
description: "Check audio without listening, on this computer: loudness, peak, silences, level curve, rhythm, spectrogram, and scores from Meta Audiobox Aesthetics. Use after generating or importing music, sound effects or speech, to catch broken takes and to rank candidates of one brief before the user listens. Not for making audio (local-music-gen, sfx-creator, video-voiceover) or finding it (free-sounds)."
---

# Local Audio Review

The checks make a shortlist; the user's ears decide. Never report that a clip sounds good.

## Prerequisites

- `ffmpeg` and `ffprobe`: <https://ffmpeg.org/download.html>. With them `measure.py` works in any Python 3.9+, without
  rhythm.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for rhythm (librosa) and for the scores (PyTorch).
  `uv run --script` builds a cached environment from the header of each script; no folder has to be set up.
- The first run downloads: about 300 MB for `measure.py`; for `score.py` about 700 MB of packages on a Mac (more on Linux
  with CUDA) and a 416 MB model. Tell the user before the first run of `score.py`. Later runs work from the cache.
- It runs on macOS, Linux and Windows; the scores use CUDA, Apple's GPU or the CPU, whichever is there. We ran it only on
  an M5 Pro. `AUDIOBOX_CHECKPOINT=<checkpoint.pt>` uses a model file that is already on the disk.

`S=<this skill>/scripts`. If uv cannot be installed, use `python3 $S/measure.py` and leave out the scores; say so.

## 1. Measure

```bash
uv run --script $S/measure.py a.wav b.mp3 --pictures checks      # one JSON line per file
```

- `lufs`, `lra`, `true_peak_db`: loudness, its range, and the true peak. Compare with the target of the project; a peak
  above 0 dB gets a flag.
- `levels_db`: RMS level of every 15 s (`--window 0.5` for a short effect). A calm bed stays flat; a jump is a loud section.
- `silences`: parts of 0.5 s or longer below -50 dB. At the end it is a tail to trim; inside a clip it gets a flag.
- `onset_mean`: about 0.5 for a calm bed, 1.4 and more for music with a pulse (librosa, 22 kHz, default settings).
- `tempo_bpm` is often half or double the real tempo, and means nothing for a drone or a single effect.
- `flags`: `SILENT`, `PEAK_ABOVE_0_DBTP`, `SILENCE_INSIDE`. An empty list only means that none of these three was found.

Open the pictures: regular stripes over the full height are drums or a pulse, a wide bright block is a loud section, a
hard upper edge is a lossy source or a low sample rate, a single effect shows one attack and one decay.

## 2. Score

```bash
uv run --script $S/score.py a.wav b.flac c.mp3
```

- `CE` content enjoyment, `CU` content usefulness, `PC` production complexity, `PQ` production quality, about 1-10 each.
- Seven tracks of 120 s took about 10 s on an M5 Pro. wav, flac, ogg and mp3 are read directly; convert m4a with ffmpeg.
- Values seen with generated music: good full-band rock PQ 8.1, CE 7.5; a sparse ambient bed PC 3.6, CE 5.7. Low PC and
  CE belong to a calm bed, so compare only candidates of the same brief.
- PQ below about 6 usually means noise, clipping or a broken take.
- The scores say nothing about the brief: a perfect rock track scores well where a lullaby was asked for.
- The project's own command `audio-aes` reads files through torchaudio, which needs torchcodec; that did not load beside
  Homebrew's ffmpeg. `score.py` reads them with soundfile instead.

## Order

1. Measure everything, look at the pictures, drop broken and wrong-shaped takes.
2. Score the rest within one brief, drop outliers in PQ.
3. Give the user the shortlist with what each check showed.

Whether a sound effect matches its words, and a listening board for ratings: the `sfx-creator` skill, if its factory is
installed.

## Licences

Audiobox Aesthetics, code and weights: [CC BY 4.0](https://github.com/facebookresearch/audiobox-aesthetics/blob/main/LICENSE),
parts of the code MIT ([README](https://github.com/facebookresearch/audiobox-aesthetics#license),
[model card](https://huggingface.co/facebook/audiobox-aesthetics)). Commercial use is allowed. Name Meta and the licence
when you pass on the code, the weights or a tool that contains them; audio that was only scored needs no credit.

## Output

Per file the numbers that decided, what was dropped and why, the order of the shortlist, which checks did not run, and
that nobody has listened yet.
