# Movement and weight

## Order of work
1. **Feet.** `stride()` or your own list of steps: which foot, lifts, lands, where. No two steps equal. A planted foot never moves.
2. **Hips** follow the feet: `Walk.pelvis(t)`. Lowest shortly after a landing, over the standing foot in between.
3. **Chest, head, arms** come later, each with `late(move, delay, soft)`. For a person: head .1 s, chest .06, free hand .15. Eyes and head may lead when somebody notices something.
4. **What hangs or wobbles:** `swing()` for scarves, lanterns, antennas; `Chain` for tails and necks.
5. **Then the problem:** wind, a slippery spot, a glance back. A walk without a reason looks like a test.

## Size decides speed
A body moves slower by the square root of its size: `giant(h) = sqrt(h / 1.75)`. 12 m: 2.6 times, 30 m: 4.1, 60 m: 5.9. Film crews came to the same numbers for giants of about 80 m (six to seven times slower), and both teams who told about it found the exact value dull on screen: they hid the slow parts with cuts and camera angles and went straight to the impact ([Cartoon Brew, 2018](https://cartoonbrew.com/feature-film/pacific-rim-uprising-toys-motion-capture-helped-bring-giant-robots-life-157425.html), [CGW, 2013](https://www.cgw.com/Publications/CGW/2013/Volume-36-Issue-5-July-August-2013-/Go-Large.aspx)).

| Where the camera is | How much of the slowing |
|---|---|
| on the ground, looking up | 60 to 100 % |
| at the height of the giant, or high and wide | 30 to 50 % ([Art of VFX, 2014](https://www.artofvfx.com/?p=8127)) |
| the last part of a blow | nearly none: the fist may be really fast |

The percentages are a rule of thumb, the direction is what the film crews describe. Debris never cheats: `Pieces` uses real gravity and real metres. A stone from 40 m needs 2.9 s to the ground, and this is what the eye believes.

## Weight, in the order you notice it
- **Slow start.** A heavy thing first leans, then moves. Two thirds of a blow is wind-up: `strike()`.
- **The body pushes the hand:** hips, chest, shoulder, fist, each a little later. If only the arm moves it is a toy.
- **It doesn't stop with the contact.** Hold (`stop={"hit": 3}` or 4 frames), then sink further, then recover slowly. The one who is hit answers in the same order: head, chest, hips, feet, and then a step to catch himself.
- **The foot** travels slowly up and comes down fast; the body sinks after it, the dust comes 1 to 3 frames later.
- **Big parts smooth, small parts nervous.** Armour plates, cables, water, birds and cars react quickly while the giant is slow. That contrast shows the size ([Stewart, 2018](https://www.linkedin.com/pulse/big-heavy-animation-jeremy-stewart/)).
- **Balance:** the weight stands over the feet, or the figure is falling. `check` measures it.
- **The surroundings answer.** A blow or a landing looks as heavy as what happens around it: people duck, cars jump on their springs, glass breaks, dust and debris fly, wires swing. Give every heavy contact two or three such reactions, each a little later the farther away it is.
- **Pushing** is slow: press, get pressed back, lean in more. Start from the hips.

## Blows that land
Put a `Contact(beat, point, target, gap)` on every one. gap = distance from the tracked point (usually the wrist) to the front of the fist. Then:
`wound` = wind-up as 0..1, `go = rush(t, top, hit, 2.4)`, `hands=(…, (local.lerp(back, wound), world_target, go))`. Let go again with a common factor, so that the hand leaves the way it came.
Move the target by its own function of `t - hit`: a pendulum, a step back, a fall. Give it the same direction as the blow.

## Two figures fighting
- Give each one its own `Walk` with real steps; every exchange moves the pair through the place. Two figures who stand and hit look like a machine.
- Write the exchange as a small table first: second, who acts, with what, where it lands, what the other one does, which foot steps.
- The next action begins before the last one is completely over, otherwise the fight waits for its turn.
- Look at `strip --every 1` from .3 s before to .3 s after each contact.

## Reading the numbers
A FAIL in feet, jump, contact and line is a real mistake. `weight` warns when steps are quicker than half of the natural speed. `reach` says that an arm or leg is too short for its goal: move the body closer, don't stretch. Numbers don't see beauty; the strip does.
