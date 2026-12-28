# Camera and cuts

## Kinds of shots and their limits
| kind | Use | Turns up to | Jump per frame |
|---|---|---|---|
| hold | the figure moves, the camera watches. The best choice for weight and for blows | 3 deg/s | 1.5 |
| move | slow push, crane, slide | 14 | 3 |
| follow | goes with a running or flying figure | 45 | 9 |
| orbit | planned circle | 35 | 4 |
| whip, free | on purpose too fast | no limit | no limit |

`check` measures the clean path, without shake and hand-held drift. Don't call a shot `free` to silence a FAIL; say why it has to be fast, or fix the rail.

- **Every move follows something:** a step, a look, a falling stone. If nothing pulls the camera, it stands still.
- `rail([(second, position, look at, lens), ...])`. Points can be names: `"hero.head"`, `("hero.pelvis", (6, -9, 2))`. Two or three rows are enough for most shots.
- Lens in mm: 20 to 28 near and heroic, 35 to 50 normal, 85 to 135 from far away, compresses, makes a crowd of houses and a giant behind it.
- `hand=.15` to `.4` is a living camera. `shake={"hit": (.8, "hero.hand.R")}` comes late by the distance of the sound. Use shake once or twice in a film, not for each step.

## What makes something look huge
1. **Camera at the height of a person,** 1.2 to 2 m, tilted up. Film crews place it as if on a boat or a street and let the giant tower over it ([CGW, 2013](https://www.cgw.com/Publications/CGW/2013/Volume-36-Issue-5-July-August-2013-/Go-Large.aspx)).
2. **Something everybody knows** in the same picture and near the giant: door, window rows, car, lamp post, person. The kit's props are marked for the check.
3. **Something close to the lens:** roof edge, wires, a back, a railing. Without it the picture is a model on a table.
4. **He doesn't fit:** cut off head or feet in one shot, show the whole figure far away in haze in another. Whole figure, side view, from middle distance, empty foreground: this is the shot that makes a giant look like a man in a suit.
5. **Air:** haze between near and far, `haze_low` around the feet.
6. **No blurred background.** A shallow focus turns any giant into a toy. Leave `fstop` out.
7. **Speed** fits the size: references/motion.md.

## Cuts
- **The line:** draw it through the two opponents and stay on one side, then left stays left. `FILM.line` names the two points and `check` finds a swap. To change sides: move across the line inside a shot, or cut to a picture exactly on the line. `cross=True` only when confusion is the idea.
- **Change size and angle** clearly from cut to cut, at least 30 degrees or a clearly different size. Almost the same picture looks like a mistake.
- **Cut on movement:** start the next shot a few frames before the action goes on, with an overlap: `story=6.3` while the last shot ended at 6.5. For a big hit repeat up to 0.25 s; the viewer doesn't count, but feels it.
- **One idea per shot.** Say it in `note`. If the note needs "and", it is two shots.
- **Wide first when the place is new,** then closer. Before the big blow: close on the wind-up. The blow itself from the side, contact in the middle. After it: wide and quiet.
- **Slow motion:** `speed=.4`, or a function for a ramp. Rare, and only for the moment the whole film was waiting for.

## Questions for every storyboard picture
Where does the eye go first? Is this the thing the note talks about? Is the silhouette free of the background? Does something cover the face or the contact? Would I know the size without the other pictures? What is different from the picture before?
