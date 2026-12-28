# Without the factory: Stable Audio 3 directly

Checked on 28 December 2026 against [Stability's repository](https://github.com/Stability-AI/stable-audio-3) and model
pages; the commands below were not run. They replace only the generating. Cleaning, looping, the listening board and the
record of licences belong to the factory.

First look for a recording: the `free-sounds` skill. Generate what does not exist.

## Apple silicon

```bash
git clone https://github.com/Stability-AI/stable-audio-3.git
cd stable-audio-3/optimized/mlx && ./install.sh      # needs uv, asks which models to download
./sa3 --prompt "TrackType: SFX, single heavy metal clank, one-shot, close microphone, dry" --dit sm-sfx \
  --decoder same-s --seconds 2 --cfg 3 --negative-prompt "music, repeated hits, ambience" --seed 11 --out /abs/path/clank.wav
```

- `--dit medium --decoder same-l` for tonal sounds and closer following of the prompt.
- Weights come from [stable-audio-3-optimized](https://huggingface.co/stabilityai/stable-audio-3-optimized): about 1.8 GB
  for `sm-sfx`, about 6.7 GB for `medium`, 8.4 GB for all. Tell the user before the download.
- Memory by their table: 1.6 GB for `sm-sfx`, 3.8 GB for `medium`. An M1 with 8 GB is enough.
- The result is 16-bit stereo at 44.1 kHz.

## Other computers

`uv sync` in the repository, then `uv run stable-audio --model small-sfx -p "..." --duration 2 -o out.wav`: the small model
runs on the CPU, `medium` needs CUDA with Flash Attention 2. The weights
([small-sfx](https://huggingface.co/stabilityai/stable-audio-3-small-sfx),
[medium](https://huggingface.co/stabilityai/stable-audio-3-medium)) are gated: the user signs in to Hugging Face and
accepts the terms.

## After generating

- Three wordings and two seeds per slot; [recipes.md](recipes.md) has the wording rules.
- Trim and fade a one-shot: `ffmpeg -i in.wav -af "atrim=0.05:1.2,asetpts=PTS-STARTPTS,afade=t=out:st=0.95:d=0.2" out.wav`.
- Check with the `local-audio-review` skill, then let the user listen to every candidate you want to ship.
- Keep prompt, seed and model beside each file, and the licence line below in the credits of the project.

## Licence

[Stability AI Community License](https://huggingface.co/stabilityai/stable-audio-3-optimized/blob/main/LICENSE.md): free
for research, personal use and commercial use below US$1,000,000 of yearly revenue, above that only with an enterprise
licence. Commercial use needs a registration by the user at <https://stability.ai/community-license>. The user owns the
outputs, but may not use them to build a foundation model. Passing on the model, or a product that contains it, needs the
licence text, the notice and "Powered by Stability AI"; a game that ships only the sounds does not contain the model.
