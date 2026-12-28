# Setup, other platforms and licences

Checked on 28 December 2026 against the upstream repositories and an installation on an M5 Pro (48 GB, macOS 27).

## What is needed

| | Needed | Why |
| --- | --- | --- |
| Chip | Apple silicon | the planner and the diffusion model run on MLX |
| macOS | 14 or newer | the oldest system with a wheel of the pinned `mlx` 0.30.6 |
| Memory | 24 GB or more | peak of 15 GB with the 1.7B planner, for clips of 15 s and for two tracks of 120 s |
| Disk | 12 GB | weights 9.4 GB, Python environment 1.2 GB |
| Tools | `git`, [uv](https://docs.astral.sh/uv/getting-started/installation/), [ffmpeg](https://ffmpeg.org/download.html) | uv brings Python 3.11 or 3.12 by itself |

With 16 GB use the small planner, which the project's own macOS launcher also takes:
`uv run acestep-download --model acestep-5Hz-lm-0.6B --skip-main`, then `--lm acestep-5Hz-lm-0.6B`. We did not measure its
peak. Close other heavy programs; Blender or an image model beside it can push the Mac into swap.

## Install

```bash
git clone https://github.com/ACE-Music/ACE-Step-1.5.git && cd ACE-Step-1.5
uv sync
uv run acestep-download          # main set: turbo model, 1.7B planner, VAE, text encoder
export ACESTEP_HOME="$PWD"       # keep it in the shell profile or the project's environment
python3 <this skill>/scripts/generate.py --check
```

The commit we ran is `ca1e85fe9430` (29 August 2026); until 28 December only the README changed after it. The older
addresses `github.com/ACE-Step/...` and `huggingface.co/ACE-Step/...` redirect to `ACE-Music`.

| Setting | Meaning |
| --- | --- |
| `ACESTEP_HOME` or `--home` | the checkout, with its `.venv` |
| `ACESTEP_CHECKPOINTS_DIR` | weights in another folder, for example shared by two checkouts; default `<checkout>/checkpoints` |
| `ACESTEP_LM_MODEL_PATH` or `--lm` | planner, default `acestep-5Hz-lm-1.7B` |
| `ACESTEP_CONFIG_PATH` or `--dit` | model, default `acestep-v15-turbo`; the script takes only turbo models |
| `ACESTEP_LM_BACKEND` | `mlx` on Apple silicon, otherwise `pt` |

`generate.py` refuses to start without weights, because ACE-Step itself would begin the download silently.

`acestep-v15-xl-turbo` is a larger model (about 9 GB more on disk and in memory, the project asks for 20 GB of video
memory without offloading). We did not test it on a Mac.

Without scripts: `./start_gradio_ui_macos.sh` in the checkout opens a web page at `localhost:7860`.

## Windows, Linux, Intel Mac

ACE-Step 1.5 supports CUDA, ROCm, Intel XPU and CPU, with other launch scripts and models chosen by video memory (from
4 GB): see its [INSTALL.md](https://github.com/ACE-Music/ACE-Step-1.5/blob/main/docs/en/INSTALL.md). `generate.py` has the
code path (`ACESTEP_LM_BACKEND=pt` or `vllm`), but it was run only on Apple silicon: start with a 15 s clip. An
Intel Mac has no MLX, and ACE-Step's dependency list leaves PyTorch out there; use another machine or a hosted service the
user agrees to.

## A newer model of the same team

[ACE Music V1 Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) (weights of 12 December 2026, program 0.4.2 of
27 December) runs on macOS, Windows and Linux, installs its own `acemusic` command and brings its own agent skill. It aims
at whole songs. Differences that matter here:

- Only the length is a setting; tempo and key go into the text, and a song may end a little earlier than asked.
- About 13 GB of disk. Its guide gives 7.9 GB for the language model and 17 GB for the rest on an M5 Max.
- The code is Apache-2.0, but the weights have
  [their own licence](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE): commercial use is free up to
  USD 500,000 of yearly revenue, a product that runs the model must show a link to ACE Music, and the outputs may not
  train other models. The team claims no rights in the outputs.

We did not run it. Offer it when the user needs vocals first of all, or has no Apple-silicon Mac.

## Licences

| Part | Licence | Source |
| --- | --- | --- |
| ACE-Step 1.5 code | MIT | [LICENSE](https://github.com/ACE-Music/ACE-Step-1.5/blob/main/LICENSE) |
| Weights: turbo model, 1.7B planner, VAE | MIT | [model card](https://huggingface.co/ACE-Music/Ace-Step1.5) |
| Text encoder Qwen3-Embedding-0.6B | Apache-2.0 | [model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) |

- Generated music may be used in a commercial product: the model card says so. No credit is required; MIT and Apache-2.0
  ask for their notices only when the code or the weights are passed on.
- The card describes the training data as licensed, royalty-free and synthetic. That is the authors' statement.
- The [README](https://github.com/ACE-Music/ACE-Step-1.5#-license--disclaimer) asks users to check that a work is original,
  to disclose AI, and to get permission for protected styles and material. Whether a generated track can be protected by
  copyright depends on the country; some shops and platforms ask for an AI label.
