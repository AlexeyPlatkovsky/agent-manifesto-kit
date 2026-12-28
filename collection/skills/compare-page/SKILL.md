---
name: compare-page
description: "Build a local HTML page that compares variants of 3D models (GLB), images, screenshots or videos: side by side, with a before/after slider, or both, plus measured numbers and a verdict. Use when the user compares or chooses between visual results, asks for a preview page, HTML report or slider (\"было / стало\", \"шторка\"), or project rules ask for results on a web page. Not for charts, rating sounds (sfx-creator) or changing the look of a game (art-direction-pass)."
---

# Compare page

A script builds the page from a short JSON spec. Do not write page code by hand: extend the template in
this skill when something reusable is missing.

## Prerequisites

- Python 3. Optional: Pillow (image and texture sizes), `ffprobe` (video facts). Missing ones only leave facts out.
- GLB models must be self-contained, without Draco, Meshopt or KTX2 compression; the script stops and says so.

## Procedure

1. Pick the page folder. The project's own rule wins; otherwise `local/preview/<topic>/`. Check that Git ignores it
   (`git check-ignore`); if not, ask before changing `.gitignore`.
2. Write `spec.json` in a scratch folder. Paths in it are relative to the spec file.
3. Run `python3 .claude/skills/compare-page/scripts/make_page.py spec.json <page folder>`. It copies the media, the 3D viewer goes to
   `compare-page-lib` beside the page folder, and the measured facts are printed. Rerunning overwrites the page.
4. Read the printed facts, then write notes and verdict from them and rerun.
5. Serve the folder above the page over HTTP; `file://` does not work. In the Claude app use `preview_start` with a
   `launch.json` entry that runs the program itself (`/usr/bin/python3`, not a pyenv shim, which macOS blocks in
   Documents): `-m http.server 4190 --bind 127.0.0.1 --directory local/preview`. Elsewhere run the same command.
6. Open the page and look: no red error line, every item visible, slider moves. Then give the user the link.
7. After the user approves a result, delete the page folder, its spec, and the rejected variants this work created.
   Ask first about anything you did not create. Remove `compare-page-lib` when no page is left.

## Which view

| Situation | `modes` |
| --- | --- |
| Same framing, small difference (before / after, a retouch, a shader) | `["slider"]` |
| Different shapes, or three and more variants | `["cards"]` |
| Several variants and two close favourites | `["cards", "slider"]` (default for two or more items) |

The slider needs the same framing: capture both images or videos from one camera at one size. The script warns
when sizes differ.

## Spec

```json
{
  "title": "Zombie: before and after",
  "lang": "ru",
  "intro": "One sentence on what is compared and under which conditions.",
  "check": ["What the user should look at first", "..."],
  "groups": [
    {
      "title": "Models",
      "type": "model",
      "modes": ["cards", "slider"],
      "pair": [0, 1],
      "height": 1.78,
      "views": {"Head": {"az": 30, "el": 5, "zoom": 4, "y": 0.9}},
      "items": [
        {"name": "Before", "sub": "Opus", "file": "a.glb", "note": "...", "facts": {"GPU time": "5.3 ms"}},
        {"name": "After", "sub": "Tripo", "file": "b.glb", "note": "..."}
      ]
    }
  ],
  "verdict": ["Best one and why", "What is wrong with it", "What you propose"]
}
```

- `type`: `model`, `image` or `video`. A page may hold several groups.
- `lang`: `ru` or `en`, the language of the buttons. Write all texts in the user's language.
- `pair`: indexes of the two items the slider opens with; the user can pick others.
- Models: `height` scales every model to one height in metres; leave it out when real size matters. `views` adds
  buttons: `az`/`el` in degrees (0 = front, +Z), `zoom` relative to the full view, `y` as a fraction of the height.
- Images: `"pixelated": true` in the group for pixel art. Videos are muted and play in sync;
  `"sound": true` in the group gives every clip its own controls and its sound instead.
- `facts` adds table rows. State only measured values and say how they were measured; write "not measured" otherwise.

## Honest comparison

Same light, scale, camera and background for every variant. Compare with the concept or the goal, not only the
variants with each other: put the reference in as an item or as its own group. Name flaws of the favourite too.
