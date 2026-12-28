# Setup of kimodo.cpp

Read before the first generation on a machine, or when `kmd-generate` or a model file is missing.
Checked on 2026-12-28: the build below on macOS (Apple silicon, CPU only), the model files by their published manifest.

## Build

[kimodo.cpp](https://github.com/localai-org/kimodo.cpp) (Apache-2.0) at `ed8a931` with this skill's patch. The patch
also applies to `75ed52d` (October 2026), whose changes are Docker files and download scripts only. Needs git, CMake
3.25+ and a C++23 compiler.

```sh
git clone https://github.com/localai-org/kimodo.cpp && cd kimodo.cpp && git checkout ed8a931
git submodule update --init --recursive          # GGML; without it there is no target kmd-generate
git apply <skill>/patches/kimodo-cpp-keyposes.patch
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DKIMODO_ENABLE_VULKAN=OFF -DKIMODO_BUILD_TESTS=OFF
cmake --build build --target kmd-generate -j 8
build/kmd-generate                               # prints a usage line with --constraints
```

Linux with a GPU: leave Vulkan on (needs the Vulkan loader and headers). The patch adds `--constraints FILE`, which reads
upstream Kimodo's constraints JSON (`fullbody`, `end-effector`, `left/right-hand/foot`).

## Models

About 9.3 GB: motion model 1.1 GB, text encoder Q8_0 8.1 GB. Ask the user before downloading that much.

```sh
python3 -m pip install huggingface_hub
python3 scripts/download_gguf_weights.py --output "$PWD" --model soma-rp-v1.1
```

- The shell version of that script needs bash 4 (`mapfile`); macOS ships bash 3.2, so use the Python one there.
- Result in the checkout: `models/kimodo-soma-rp-v1.1-f32.gguf`, and `Llama-3-Kimodo-Q8_0.gguf` with `tokenizer.gguf`
  beside it in the root. The text file and `tokenizer.gguf` have to stay in one folder.
- Less memory: `--text-quantization q4_k_m` (5.1 GB) and `KIMODO_TEXT_GGUF=Llama-3-Kimodo-Q4_K_M.gguf`.
- NVIDIA released Kimodo-SOMA-RP-v1.2 in October 2026 (less foot skating, slightly lower text scores). There is no GGUF
  of it and the numbers in this skill were measured on v1.1.

## Licences

- SOMA models: [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/):
  commercial use allowed, NVIDIA claims no rights in the output. The SMPL-X model is for internal research only; do not use it.
- Text encoder: Meta Llama 3 Community License. Keep both notices when the model files are passed on.

## Environment

| Variable | Meaning | Default |
| --- | --- | --- |
| `KIMODO_ROOT` | the checkout | none, required |
| `KIMODO_GENERATE` | the program | `build/kmd-generate` |
| `KIMODO_MOTION_GGUF` | motion model | `models/kimodo-soma-rp-v1.1-f32.gguf` |
| `KIMODO_TEXT_GGUF` | text encoder | `Llama-3-Kimodo-Q8_0.gguf` |
| `KIMODO_EXPORT_GLB` | optional: the checkout's `scripts/export_glb.py`, writes a skeleton GLB per take | none |
| `BLENDER` | Blender 4.x or 5.x executable, for `keypose` and the bake only | `blender` |

The three files are relative to `KIMODO_ROOT` (its `models/` folder is tried too) or absolute.
Test: `python3 -m unittest discover -s <skill>/tests -v`; the Blender round trip runs when `BLENDER` is found and was
checked with 5.2 and 5.3.
