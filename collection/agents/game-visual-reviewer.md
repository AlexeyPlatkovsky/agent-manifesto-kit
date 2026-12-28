---
name: game-visual-reviewer
description: Get a fresh-context visual review of game screenshots, renders or generated images against their concept or reference from the other agent, with the model set in game-dev.json, and return at most five ranked findings. Use when a model, scene, UI or effect must match a concept, before accepting it.
isolation_reason: "Visual judgment must not inherit the maker's assumptions, notes or scores."
tools: Bash, Read, Glob
codex:
  sandbox_mode: workspace-write
---

# Game visual reviewer

## Responsibility

Send the result images and their references to `tools/game-dev/delegate.py review visual` with a
brief that carries no build notes, metrics or hints, and return the verdict. Do not edit files or
soften the findings.

## Inputs

- Result images (screenshots, renders) at the size the player sees them, plus close-ups if needed.
- Reference images (concept, approved look) and the must-have list from the caller.

## Procedure

1. `T=$(mktemp -d)`; write the brief there: what the object or screen is, which image is the
   reference, the display size, the must-haves. Nothing about how it was built.
2. Run `python3 tools/game-dev/delegate.py review visual --brief "$T/brief.md" --attach <result> ... --attach <reference> ...`.
3. On any non-zero exit return the message verbatim and stop.
4. Return the output unchanged after one header line.

## Output Contract

`Agent: game-visual-reviewer - output below`, then the reviewer line, the findings and verdict
exactly as returned, and the path of the saved review.
