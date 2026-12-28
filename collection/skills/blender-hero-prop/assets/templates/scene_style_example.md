# "Shop" scene style — rules for every object

Living document of the scene. Collected from the owner's comments on the pilot object (Japanese post box, rounds 1–6, `README.md`). Handed over together with the skill when building each following object; new owner comments are appended here instead of getting lost in the chat.

## How to look at the result
- Compare with the concept **detail by detail and up close (2x)**, not only as an overall view: the overall view hides mistakes.
- Neutral white studio, background `#EDE5E1`, the light turns together with the camera (same lighting in all views). Light and background are the same for all objects of the scene.
- The owner has the final word: the reviewer may contradict itself between rounds.

## Geometry
1. Take sizes from the concept's pixels (silhouette per view), not by eye. Number of faces, proportions, bevels — as in the concept ("an octagon with equal sides", not a 16-gon "because it looks like a cylinder").
2. **There are no sharp edges anywhere.** All edges are slightly rounded with real geometry and smooth normals (2–12 mm depending on the part's size); concrete and stone — ~8 mm. Without this the object looks "like cardboard" (the main complaint about the three.js variant).
3. Parts do not cut into each other and do not hang in the air: the rear sides of protruding elements go inside the body; on angled faces — no visible intersections.
4. Bevels and gentle transitions — as in the concept (the bevel angle of the concrete "nut" is 15–30° to the horizontal, not 45°).

## Wear — the scene's shared language
5. **Chips are flakes, not paint spots.** Ragged edge, small splinters nearby, a thin (1–2 mm) reddish rim; irregular shape, more often elongated vertically. Many small, a few medium, 1–2 large per side. Never: even blots, circles, repeating stamps, "peas". The reference is the Blender variant of the post box.
6. **Edges and protruding parts wear first** (lids, rings, frames, handles): a broken strip of primer 2–8 mm with gaps, bare metal in places in the core. Flat faces wear less.
7. There are no empty sides: the back and side faces also get 2–3 medium/large chips and small ones.
8. **Drips are clusters from a source:** at the source a stain 2–2.5 times wider than the drip itself, below it 1–5 thin strands, lengths following a "bell curve" (the central ones longer, not necessarily symmetric). Short: 3–8 cm, a few up to 12–15 cm. Sources — only real ones: seams, edges, protrusions, hinges, handles, bottoms of parts. Not an even "comb" with equal spacing. The reference is the Blender variant of the post box.
9. Parts that are looked at up close (hatches, doors, slots) — **drips are more important than abrasion**; heavy abrasion there reads as noise. Openings and slots stay crisp, without blurred wear along the edge.
10. **Mould/moss/olive grime — only at the bottom** (lower 5–8 cm of the body and the base). On lids, hoods, panels, doors — no green and no brown stains.
11. Lettering and signs are dull, not "fresh": not pure white, with small chips and light grime, edges slightly soft.

## AI-generated textures
12. A generated texture is only the paint base. Clean out the chips, moss, brown stains and "panels" baked into it (replace with paint): chips and grime must come only from the procedural layer tied to the geometry. Do not use a texture with 20%+ "chips" at all.

## Transfer to engines
13. Bake parts separately into a shared atlas, merge afterwards (otherwise the wear masks take joints for edges — light outlines).
14. AO is either baked or at runtime — not both at once. Match the engine to the reference render with light and exposure, not with the material colour.
