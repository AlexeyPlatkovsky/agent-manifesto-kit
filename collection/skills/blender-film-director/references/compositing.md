# Layers: change a finished shot without a new render

One pass is the rule. Take layers for a shot whose haze, lines or lamps will be argued about, or that needs an edge light, glow or trails.
A camera, a pose, a colour or the direction of the sun still needs a render.

```
$D render FILM --shots 04 --layers line,lantern [--final]     # draws the layers and assembles them; names: line, and any sun or lamp by its name
$D assemble FILM --shots 04 [--final]                          # after every change in layers.json: seconds, no render
```
`--layers base` takes only the helpers that come free. The assembled frames replace the frames of the shot, so `cut` works as before.
Without `layers.json` they are the picture of the one-pass render. The soft look has no `line`.

**Plain `render` ignores `layers.json`.** After a change of the code, and for the final, repeat the `--layers` line for these shots. `cut` names the shots whose
frames do not have the settings of `layers.json`.

## layers.json, in the film folder
`{"all": {"haze_max": 0.8}, "04": {"line": 0.6, "lights": {"lantern": 1.4}, "rim": 0.8, "rim_from": [1, 0.5]}}`

| Setting (neutral value) | Does | Worth it |
|---|---|---|
| `haze_max`, `haze` (as in the look) | strength and colour of the haze by depth | often: separates near from far, hides an empty distance |
| `haze_near` (1) | above 1 the haze begins closer | in depth-poor pictures, up to 3 |
| `line` (1) | strength of the ink, 0 = none | thinner feeling for far shots and backgrounds |
| `lights` (1 each) | strength of a lamp by name | a lamp that is too weak or fights the hero |
| `rim` (0 to 1), `rim_from` (right, up), `rim_width` (6 pixels at 1080p), `rim_color` | edge of light on the figures, also along their inner lines | a dark figure on a dark ground |
| `glow` (0), `glow_size` (.03 of the height) | light around glowing materials | windows, eyes, magic; 1 to 2 |
| `trail` (0 to 1), `trail_frames` (8) | glowing parts of the figures leave a trail | a fast blade, eyes in the dark. A thing of its own needs `obj["hero"] = 1.` |

Not worth it: everything at once, glow on every picture, haze to hide a bad composition. Order of repair: look.md.

## Limits, measured on the starter film with Blender 5.2.1 and 5.3.1
- Neutral settings against one pass: no pixel differs, in `cel` and `soft`. Accept at most 2 of 255; more is a fault.
- A lamp at 0 or lines at 0 against a real render without them: no pixel differs. A lamp between 0 and 1 fades instead of moving the edge of the tone. Two lamps
  on the same spot, both changed: only roughly right, render again.
- Other haze against a real render: 0.1 of 255 on average, up to 40 on single pixels at outlines.
- Impact frames stay as drawn. `Film(blur=)` in the final and the clay look have no layers. A trail stays on the screen, so it bends when the camera moves,
  and on twos it has steps.
- Cost of a 2.4 s shot in 1920x1080 on an M5 Pro: one pass 22 s and 115 MB; `base` 27 s and 160 MB more; `line` and one lamp 61 s and 375 MB more. Every
  further name costs about one more render. `$D clean FILM` deletes the layers of old code.

## Choosing the slow motion of one moment
Only when the film wants slow motion. Weight comes from timing (motion.md), not from slowing down.
`pose(t)` is a pure function of time, so the moment can be drawn at 300 pictures per second and the speed chosen by eye. For a test, in a copy of the film:

```python
SHOTS = [Shot("04s", .4 * 300 / 24, SHOTS[3].cam, story=6.5, speed=24 / 300, on=1)]        # .4 s of the story from second 6.5 = 120 frames
```
`$D render COPY --shots 04s`, then one video per factor, here 4 times slower:
`ffmpeg -framerate 300 -pattern_type glob -i "COPY/out/frames/draft-A/04s/*/[0-9]*.png" -vf "setpts=PTS*4,fps=24" -pix_fmt yuv420p slow4.mp4`

Put the chosen speed into the real shot, `speed=1 / 4` or a function of the seconds for a ramp. It is drawn frame by frame, nothing is interpolated. The camera
runs in seconds of the shot: a slowed shot needs a longer `seconds` and a rail to match.
