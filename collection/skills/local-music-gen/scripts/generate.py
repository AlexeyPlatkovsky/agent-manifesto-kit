#!/usr/bin/env python3
"""Generate music with ACE-Step 1.5 (turbo) from a JSON job file.

generate.py JOBS.json --out DIR     one model load serves every job in the file
generate.py JOBS.json --check       only check the job file and the installation, load nothing
generate.py --check                 only check the installation

Start it with any Python 3.9+: it runs itself again with the Python of the ACE-Step checkout.
Settings: ACESTEP_HOME (the checkout, or --home), ACESTEP_CHECKPOINTS_DIR (weights, default <checkout>/checkpoints),
ACESTEP_LM_MODEL_PATH and ACESTEP_CONFIG_PATH (model names), ACESTEP_LM_BACKEND (mlx on Apple silicon, else pt)."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SOURCE = "https://github.com/ACE-Music/ACE-Step-1.5"
SHARED = ("vae", "Qwen3-Embedding-0.6B")
TASKS = ("text2music", "repaint", "cover")
FIELDS = {"name", "caption", "duration", "bpm", "keyscale", "timesignature", "instrumental", "lyrics", "language",
          "negative", "cot_caption", "variants", "seed", "task", "source", "start", "end", "strength"}
APPLE = sys.platform == "darwin" and platform.machine() == "arm64"


def number(job, key, low, high, whole=False):
    if key not in job:      # null is not "left out": the defaults apply only to a missing field
        return []
    value = job[key]
    kinds = int if whole else (int, float)
    if isinstance(value, bool) or not isinstance(value, kinds) or not low <= value <= high:
        return [f"{key}: {'a whole number' if whole else 'a number'} from {low} to {high}"]
    return []


def job_problems(job, folder, out=None):
    """What is wrong with one job, before minutes are spent on loading models."""
    if not isinstance(job, dict):
        return ["a job is a JSON object"]
    bad = [f"unknown field {key}" for key in sorted(set(job) - FIELDS)]
    name, caption, task = job.get("name"), job.get("caption"), job.get("task", "text2music")
    if not isinstance(name, str) or not re.fullmatch(r"[\w-][\w.-]*", name):
        bad.append("name: letters, digits, dot, dash and underscore; it becomes a folder")
    if not isinstance(caption, str) or not 0 < len(caption) <= 512:
        bad.append("caption: 1 to 512 characters")
    for key in ("lyrics", "negative", "keyscale", "language"):
        if not isinstance(job.get(key, ""), str):
            bad.append(f"{key}: a text")
    if len(str(job.get("lyrics", ""))) > 4096:
        bad.append("lyrics: at most 4096 characters")
    for key in ("instrumental", "cot_caption"):
        if not isinstance(job.get(key, True), bool):
            bad.append(f"{key}: true or false")
    if job.get("instrumental", True) is True and job.get("lyrics"):
        bad.append('lyrics need "instrumental": false')
    if str(job.get("timesignature", "")) not in ("", "2", "3", "4", "6"):
        bad.append('timesignature: "2", "3", "4" or "6"')
    bad += number(job, "bpm", 30, 300, whole=True) + number(job, "duration", 10, 600)
    bad += number(job, "variants", 1, 8, whole=True) + number(job, "seed", 0, 2**31, whole=True)
    if task not in TASKS:
        bad.append(f"task: one of {', '.join(TASKS)}")
    elif task == "text2music":
        bad += [f"{key} belongs to repaint or cover" for key in ("source", "start", "end", "strength") if key in job]
    else:
        source = job.get("source")
        if not isinstance(source, str) or not (folder / source).expanduser().is_file():
            bad.append(f"source: the track to {task}; not found: {source}")
        bad += number(job, "strength", 0, 1) + number(job, "start", 0, 600) + number(job, "end", 0, 600)
        if task == "repaint" and not bad and not job.get("start", 0) < job.get("end", 601):
            bad.append("end must be after start")
    if out and not bad:
        bad += [f"{path} exists; change name or seed" for path in targets(job, out) if path.exists()]
    return bad


def targets(job, out):
    first = job.get("seed", 1)
    return [out / job["name"] / f"{job['name']}_v{i + 1}_seed{first + i}.wav" for i in range(job.get("variants", 2))]


def read_jobs(path, out):
    try:
        jobs = json.loads(path.read_text(encoding="utf-8"))["jobs"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'{path}: not a job file {{"jobs": [...]}}: {error!r}')
    if not isinstance(jobs, list) or not jobs:
        raise SystemExit(f"{path}: no jobs")
    bad = [f"job {i + 1}: {text}" for i, job in enumerate(jobs) for text in job_problems(job, path.parent, out)]
    names = [job.get("name") for job in jobs if isinstance(job, dict)]
    bad += [f"two jobs are named {name}" for name in sorted({str(n) for n in names if names.count(n) > 1})]
    if bad:
        raise SystemExit("\n".join(bad))
    return jobs


def has_weights(folder):
    return any(folder.glob("*.safetensors")) or any(folder.glob("*.bin"))


def installation(home, dit, lm):
    """Folder of the weights and what is missing. Without this ACE-Step would start a 10 GB download by itself."""
    bad = []
    if home is None:
        return None, [f"ACESTEP_HOME is not set and there is no --home: the folder of your checkout of {SOURCE}"]
    if not (home / "acestep/inference.py").is_file():
        return None, [f"{home} is not a checkout of {SOURCE}"]
    if not python_of(home).exists():
        bad.append(f"no Python environment: run `uv sync` in {home}")
    if "turbo" not in dit:
        bad.append(f"{dit}: the steps and shift of this script are for turbo models")
    custom = os.environ.get("ACESTEP_CHECKPOINTS_DIR")
    weights = Path(custom).expanduser().resolve() if custom else home / "checkpoints"
    missing = [name for name in (*SHARED, dit, lm) if not has_weights(weights / name)]
    if missing:
        bad.append(f"no weights for {', '.join(missing)} in {weights}: run `uv run acestep-download` in {home} "
                   "(add `--model NAME` for a model outside the main set)")
    return weights, bad


def python_of(home):
    return home / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def machine():
    memory = None
    try:
        memory = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30)
    except (AttributeError, ValueError, OSError):
        pass
    system = f"macOS {platform.mac_ver()[0]}" if sys.platform == "darwin" else platform.platform(terse=True)
    notes = []
    if not APPLE:
        notes.append("not Apple silicon: this script was tested only there, see references/setup.md")
    if memory and memory < 24:
        notes.append("less than 24 GB: the 1.7B planner peaked at 15 GB, use --lm acestep-5Hz-lm-0.6B")
    return {"system": system, "chip": platform.machine(), "memory_gb": memory, "notes": notes}


def parameters(job, folder):
    """The job in the words of acestep.inference.GenerationParams."""
    task = job.get("task", "text2music")
    values = dict(task_type=task, caption=job["caption"], instrumental=job.get("instrumental", True),
                  lyrics=job.get("lyrics") or "[Instrumental]", duration=job.get("duration", -1.0), bpm=job.get("bpm"),
                  keyscale=job.get("keyscale", ""), timesignature=str(job.get("timesignature", "")),
                  vocal_language=job.get("language", "unknown"), inference_steps=8, shift=3.0, thinking=True,
                  lm_negative_prompt=job.get("negative") or "NO USER INPUT", use_cot_caption=job.get("cot_caption", True))
    if task != "text2music":
        values["src_audio"] = str((folder / job["source"]).expanduser().resolve())
    if task == "repaint":
        values.update(repainting_start=job.get("start", 0.0), repainting_end=job.get("end", -1), chunk_mask_mode="explicit")
    if task == "cover":
        values["audio_cover_strength"] = job.get("strength", 1.0)
    return values


def generate(jobs, folder, home, weights, out, dit, lm):
    sys.path.insert(0, str(home))
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music
    from acestep.llm_inference import LLMHandler
    began = time.time()
    model, planner = AceStepHandler(), LLMHandler()
    status, ok = model.initialize_service(project_root=str(home), config_path=dit, device="auto")
    if ok:
        backend = os.environ.get("ACESTEP_LM_BACKEND") or ("mlx" if APPLE else "pt")
        status, ok = planner.initialize(checkpoint_dir=str(weights), lm_model_path=lm, backend=backend, device="auto")
    if not ok:
        raise SystemExit(f"the models did not load: {status}")
    print(f"models loaded in {time.time() - began:.0f} s", flush=True)
    failed = 0
    for job in jobs:
        files, began = targets(job, out), time.time()
        files[0].parent.mkdir(parents=True, exist_ok=True)
        config = GenerationConfig(batch_size=len(files), use_random_seed=False, audio_format="wav",
                                  seeds=[job.get("seed", 1) + i for i in range(len(files))])
        result = generate_music(model, planner, GenerationParams(**parameters(job, folder)), config,
                                save_dir=str(files[0].parent))
        paths = [audio["path"] for audio in result.audios] if result.success else []
        if len(paths) != len(files) or not all(paths):
            failed += 1
            print(f"FAILED {job['name']}: {result.error or 'files are missing'}", flush=True)
            continue
        for saved, path in zip(paths, files):
            os.replace(saved, path)     # ACE-Step names files by a hash
        seconds = round(time.time() - began, 1)
        note = {"job": job, "dit": dit, "lm": lm, "seconds": seconds, "files": [path.name for path in files]}
        (files[0].parent / "job.json").write_text(json.dumps(note, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{job['name']}: {seconds} s\n" + "\n".join(f"  {path}" for path in files), flush=True)
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("jobs", nargs="?", type=Path)
    parser.add_argument("--out", type=Path, help="folder for the tracks, one subfolder per job")
    parser.add_argument("--check", action="store_true", help="check, load no model")
    parser.add_argument("--home", type=Path, default=os.environ.get("ACESTEP_HOME") or None)
    parser.add_argument("--lm", default=os.environ.get("ACESTEP_LM_MODEL_PATH") or "acestep-5Hz-lm-1.7B")
    parser.add_argument("--dit", default=os.environ.get("ACESTEP_CONFIG_PATH") or "acestep-v15-turbo")
    a = parser.parse_args()
    if not a.check and not (a.jobs and a.out):
        parser.error("JOBS.json and --out DIR, or --check")
    out = a.out.expanduser().resolve() if a.out else None
    jobs = read_jobs(a.jobs.resolve(), out) if a.jobs else []
    home = Path(a.home).expanduser().resolve() if a.home else None
    weights, bad = installation(home, a.dit, a.lm)
    if a.check:
        free = round(shutil.disk_usage(home if home and home.exists() else Path.cwd()).free / 1e9)
        print(json.dumps({"ok": not bad, "problems": bad, "home": str(home), "weights": str(weights), "dit": a.dit,
                          "lm": a.lm, "jobs": len(jobs), "free_disk_gb": free, **machine()}, indent=2))
        return 1 if bad else 0
    if bad:
        raise SystemExit("\n".join(bad))
    if os.environ.get("ACESTEP_RUNNER") != str(home):
        env = {**os.environ, "ACESTEP_RUNNER": str(home), "TOKENIZERS_PARALLELISM": "false"}
        env.setdefault("HF_HUB_OFFLINE", "1")     # everything needed is on the disk by now
        return subprocess.call([str(python_of(home)), str(Path(__file__).resolve()), *sys.argv[1:]], env=env)
    return generate(jobs, a.jobs.resolve().parent, home, weights, out, a.dit, a.lm)


if __name__ == "__main__":
    sys.exit(main())
