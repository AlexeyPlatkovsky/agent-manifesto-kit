# Look

A look is one dictionary in `FILM.looks`; `mat()`, `ink()`, `sky()`, `lamp()` read it. `$D looks` draws the same moment in all of them.

| Key | Meaning | Good values |
|---|---|---|
| base | cel, soft or clay | |
| line | ink width in pixels at 1080p, 0 = none | 1.8 modern, 2.4 normal, 3.4 old tape |
| line_fade | metres after which lines get thinner | 5 to 10 times the size of the hero |
| crease | degrees from which an inner edge gets a line | 30 to 50 |
| edge, edge_light | how much light makes the lit and the highlight tone | .30, .86 |
| shade_hue, shade_mix, shade_dark | colour of all shadows | hue .68 violet-blue, mix .16 to .5, dark .5 to .7 |
| haze, haze_from, haze_to, haze_max, haze_low | air: colour, metres, strength, height of ground mist (0 = none) | colour of the low sky |
| bounce | how much weak light colours the shadow tone before it reaches the lit tone (neon on a wall), 0 = hard cel, 1 = most. Cel only, `mat(bounce=)` overrides it | 0, night city .5 |
| vignette | darker corners, .3 takes 14 % off them | 0 to .3 |
| grain, halation, bars | film: grain, glow around bright things, picture shape such as 4 / 3 | .014, .18, 0 |
| ambient | sky light, soft look only | .3 to .6 |

## Drawn animation (cel)
- **Two tones, sometimes three.** The shadow has its own colour, never grey-black. Choose `shade=` by hand for skin, for the hero's main colour, for dust. `light=` only for metal, wet things and the hero.
- **One sun, sharp shadow.** Light it so the hero shows both tones in the main shots. Everything in shadow reads as grey soup; everything lit has no volume. The sun disc in `sky()` may stand where it looks good, but on the same side as the light.
- **Few colours:** one family for the place, one opposite for the hero, one bright accent that appears seldom (eyes, a lamp, the weapon).
- **Night** is a palette, not less light: a lit cel tone always shows the full colour. Darken and blue every colour once (one helper around `mat()`, give the real colour as `light=`), then lamps bring it back. Cut dark figures out with a coloured lamp at their side, on the side the camera sees.
- **A light for each fighter:** one key and one rim that touch only that figure (`light.light_linking.receiver_collection` = a collection of its parts), placed anew in every `pose(t)`. The place stays dark and the figure still reads. With `bounce` above 0, a key too weak for the lit tone (below `edge`) only lifts the shadow: good for a dark hero shot.
- **Compare numbers with the concept**, not only the feeling: share of blue, saturation, colour of the sky. The usual fault of a night is one royal blue over everything.
- **A glow in the hand** (magic, lantern) lights only what looks at it, and the camera often stands behind. Put its lamp a few steps towards the camera, and set `lamp.data.use_shadow = False` if it sits inside the thing.
- **Backgrounds are quiet:** thinner lines, more haze, less contrast than figures. Figures always win.
- **Poses on twos** (`on=2`), camera on every frame. Around a hit every frame (`ones=["hit"]`). No motion blur: smears, speed lines and impact frames do that job.
- **Impact frame:** 2 frames, `flash={"hit": 2}, rays="hero.hand.R"`. White figures on black, then the negative. The thing that gets hit needs `obj["hero"] = 1.` too, or the fist meets nothing. Once or twice in a film; with every blow it is noise. Warn the user about flashing pictures if there are many.
- **Dust and explosions** are balls with outlines that burst out, stop and shrink. Never transparent, never fading. Explosions: the same `Dust` with a glowing material first, then a dark one .1 s later and bigger.
- **Eighties and nineties:** 4:3, line 3+, grain .02 to .03, halation .25, strong coloured shadows, painted skies, long holds, few frames with great poses. Do not copy a named show or a living artist; describe the qualities instead.

## Soft 3D
`base="soft"`: no lines, rounded light, `rough` and `metal` of `mat()` count, `Film(blur=4)` for motion blur, `Shot(fstop=2.8)` for a blurred background. Use this blur for small heroes only.

## Figures in the picture
How a model is built belongs to the model skills. The film looks at three things:
- Squint test: three big masses, not thirty equal ones, and a silhouette free of the background.
- Something that glows needs a `lamp()` with it, or the light touches nothing. `bulb=` gives a lamp a visible ball that doesn't block its own light.
- Inner lines too busy: raise `crease` for that object (180 = outline only).

## Order of repair when a picture is weak
composition → size of tones and silhouette → shadow colour → haze between near and far → line width → details → grain. Details never repair a bad composition.
