# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["audiobox_aesthetics==0.0.4", "soundfile>=0.13", "torch>=2.6", "torchaudio>=2.6"]
# ///
"""Score audio files with Meta Audiobox Aesthetics, one JSON line per file.

uv run --script score.py a.wav b.flac c.mp3 ...

CE content enjoyment, CU content usefulness, PC production complexity, PQ production quality, each about 1 to 10.
The first run downloads the model (416 MB) into the Hugging Face cache. AUDIOBOX_CHECKPOINT=<checkpoint.pt> uses a local
file instead."""
import argparse
import json
import os
import sys

REPO, REVISION = "facebook/audiobox-aesthetics", "9b1dd8e5df9af7216e836a98974fe3b82c56ded6"


def checkpoint():
    local = os.environ.get("AUDIOBOX_CHECKPOINT")
    if local:
        local = os.path.expanduser(local)
        if not os.path.isfile(local):
            raise SystemExit(f"AUDIOBOX_CHECKPOINT: no such file: {local}")
        return local
    from huggingface_hub import hf_hub_download
    return hf_hub_download(REPO, "checkpoint.pt", revision=REVISION)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    files = parser.parse_args().files
    try:
        import soundfile
        import torch
        from audiobox_aesthetics.infer import initialize_predictor
    except ImportError as error:
        raise SystemExit(f"{error}\nStart it with `uv run --script`: it installs what the script needs (https://docs.astral.sh/uv/)")
    predictor, failed = initialize_predictor(checkpoint()), 0
    for path in files:
        try:
            # soundfile, not torchaudio.load: that needs torchcodec, which did not load beside Homebrew's ffmpeg
            data, rate = soundfile.read(path, dtype="float32", always_2d=True)
        except (OSError, RuntimeError) as error:
            failed = 1
            print(f"{path}: {error}", file=sys.stderr)
            continue
        wave = torch.from_numpy(data.T.copy())     # channels first
        scores = predictor.forward([{"path": wave, "sample_rate": rate}])[0]
        print(json.dumps({"file": path, **{key: round(float(value), 2) for key, value in scores.items()}}, ensure_ascii=False), flush=True)
    return failed


if __name__ == "__main__":
    sys.exit(main())
