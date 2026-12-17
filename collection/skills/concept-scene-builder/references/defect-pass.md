# Defect pass

The wide `concept_view` hides defects: an element of a few pixels there can be absurd up close. For every asset changed in the iteration:
1. **Look up close, from every side.** Crop the `kit_<id>` render at 100 % and render the asset from at least three sides (front-left, both side walls; orbit or extra kit presets), plus one close orbit view of it in the scene. Look at all of them, not only the side-by-side with the concept.
2. **Function and logic.** Doors at ground level and leading somewhere (no gates on upper floors, no door into a wall); ladders and stairs reach a roof or floor and do not cross windows, doors or pipes; pipes connect to something; awnings and canopies sit over openings; windows not blocked by props; openings follow the structural grid (windows and doors between columns/pilasters, never across them; pipe risers on columns, not across windows; columns stop on a lintel above wide gates); every building has a visible entrance on a side the game camera sees; attached parts (awnings, canopies, brackets, signs) touch the wall and their supports, with no gaps.
3. **Counts and scale against the reference.** Count repeated elements (roof units, windows, chimneys, branches, stones) and compare with the concept; extra copies read as clutter. Check sizes against neighbours (door vs storey height, ladder rung spacing, tree vs building).
4. **Contact and fit.** Nothing floating or sunk, no parts hanging over the tile/cell edge, no interpenetration (pipes through walls, trees through roofs), no z-fighting.
5. **Patterns at close range.** Procedural surfaces must not read as tiles, a mosaic or stained glass (voronoi cells with flat colour and dark outlines are the usual culprit), and must show no visible repetition or seams.
6. **Material logic.** Light and dark parts where the real object has them (frames, copings, caps, edges); weathering where water and dirt actually collect.

In the report, say what was checked and what was found; list anything left unfixed instead of calling the asset done.
