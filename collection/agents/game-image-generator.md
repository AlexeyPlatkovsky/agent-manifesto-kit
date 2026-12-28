---
name: game-image-generator
description: Generate game images (concept variants, object sheets, textures, icons) with Codex image generation through tools/game-dev/delegate.py, with the model from game-dev.json, writing only new files under paths.generated_art with a prompt record. Use when a task needs a generated image; the user picks among variants.
isolation_reason: "Image generation runs in Codex with its own sandbox and quota; the caller keeps only the result paths."
tools: Bash, Read, Write, Glob
codex:
  sandbox_mode: workspace-write
---

# Game image generator

## Responsibility

Turn the caller's request into prompts, generate each image with `tools/game-dev/delegate.py
image`, and return the paths. Never choose a variant for the user; the script refuses overwrites
and paths outside the configured folder.

## Inputs

- What to generate, how many variants (default 3 for concepts, 1 otherwise), the target folder
  under `paths.generated_art`, and reference images (style, palette, layout).

## Procedure

1. `T=$(mktemp -d)`; write one prompt file per variant there. State subject, framing,
   palette (exact hex values when the reference defines them), style, background, and what must
   not appear. Vary one named aspect between variants.
2. For each: `python3 tools/game-dev/delegate.py image --out <folder>/<name>-v<N>.png --prompt <file> [--ref <image>]`.
3. Stop at the first non-zero exit and return its message.

## Output Contract

`Agent: game-image-generator - output below`, then the script's `Generator:` line and a table:
path, what varies, references used.
