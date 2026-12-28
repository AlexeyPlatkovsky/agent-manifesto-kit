# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["librosa>=0.10.2,<1", "soundfile>=0.13"]
# ///
"""Measure audio files with ffmpeg, and rhythm with librosa when it is installed. One JSON line per file.

uv run --script measure.py a.wav b.mp3 [--pictures DIR] [--window 15]     with rhythm
python3 measure.py a.wav b.mp3 ...                                        without librosa: rhythm is null

lufs, lra, true_peak_db   EBU R128 of the whole file
levels_db                 RMS level of every window of --window seconds: a calm bed stays flat
silences                  parts of 0.5 s and longer below -50 dB
onset_mean, tempo_bpm     librosa onset strength (mean) and beat tracking; the tempo is often half or double
flags                     SILENT, PEAK_ABOVE_0_DBTP, SILENCE_INSIDE"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def tool(*command):
    done = subprocess.run(command, capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise ValueError((done.stderr.strip().splitlines() or ["failed"])[-1])
    return done


def numbers(pattern, text):
    return [None if value in ("nan", "-inf", "inf") else float(value) for value in re.findall(pattern, text)]


def parse_loudness(text):
    """The summary that ebur128 prints at the end."""
    tail = text[text.rfind("Summary:"):]
    found = {key: (numbers(rf"{label}:\s+(-?[\d.]+|-?inf|nan) ", tail) or [None])[0]
             for key, label in (("lufs", "I"), ("lra", "LRA"), ("true_peak_db", "Peak"))}
    return found


def parse_silences(text, seconds):
    starts = numbers(r"silence_start: (-?[\d.]+)", text)
    ends = numbers(r"silence_end: (-?[\d.]+)", text)
    return [[round(max(a, 0), 2), round(b, 2)] for a, b in zip(starts, ends + [seconds])]


def flags(row):
    found = []
    if row["lufs"] is None or row["lufs"] <= -60:
        found.append("SILENT")
    if row["true_peak_db"] is not None and row["true_peak_db"] > 0:
        found.append("PEAK_ABOVE_0_DBTP")
    if any(a > 0.5 and b < row["seconds"] - 0.5 for a, b in row["silences"]):
        found.append("SILENCE_INSIDE")
    return found


def rhythm(path):
    try:
        import librosa
        import numpy
    except ImportError:
        return {"onset_mean": None, "tempo_bpm": None}
    data, rate = librosa.load(path, sr=22050)
    onset = librosa.onset.onset_strength(y=data, sr=rate)
    tempo = librosa.beat.beat_track(onset_envelope=onset, sr=rate)[0]
    return {"onset_mean": round(float(onset.mean()), 2), "tempo_bpm": round(float(numpy.atleast_1d(tempo)[0]), 1)}


def measure(path, window, pictures, number=1):
    probe = json.loads(tool("ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=sample_rate,channels:format=duration", "-of", "json", str(path)).stdout)
    if not probe.get("streams"):
        raise ValueError("no audio in the file")
    stream, seconds = probe["streams"][0], round(float(probe["format"]["duration"]), 2)
    rate = int(stream["sample_rate"])
    chain = (f"silencedetect=n=-50dB:d=0.5,asetnsamples=n={round(rate * window)}:p=0,astats=metadata=1:reset=1,"
             "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-,ebur128=peak=true:framelog=quiet")
    done = tool("ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", chain, "-f", "null", "-")
    row = {"file": str(path), "seconds": seconds, "rate": rate, "channels": stream["channels"], **parse_loudness(done.stderr),
           "levels_db": [None if v is None else round(v, 1) for v in numbers(r"RMS_level=(-?[\d.]+|-?inf|nan)", done.stdout)],
           "silences": parse_silences(done.stderr, seconds), **rhythm(path)}
    row["flags"] = flags(row)
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        picture = pictures / f"{number:02d}_{path.stem}_spectrum.png"
        tool("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-lavfi",
             "showspectrumpic=s=1200x300:legend=0:scale=log", str(picture))
        row["picture"] = str(picture)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--pictures", type=Path, help="folder for spectrogram images")
    parser.add_argument("--window", type=float, default=15, help="seconds per level, default 15")
    a = parser.parse_args()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise SystemExit("ffmpeg and ffprobe are needed: https://ffmpeg.org/download.html (macOS: brew install ffmpeg)")
    failed = 0
    for number, path in enumerate(a.files, 1):
        try:
            print(json.dumps(measure(path, a.window, a.pictures, number), ensure_ascii=False), flush=True)
        except (ValueError, OSError) as error:
            failed = 1
            print(f"{path}: {error}", file=sys.stderr)
    return failed


if __name__ == "__main__":
    sys.exit(main())
