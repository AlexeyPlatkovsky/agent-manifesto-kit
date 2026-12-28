# Blueprint route (`geometry: blueprint`)

When the concept is clean line art with orthographic views, trace it instead of guessing:
- split each view's silhouette into regions with no gaps: every pixel inside the silhouette belongs to exactly one region (line pixels go to the nearest region, solid black fills become their own "dark" regions for niches and vents). Gaps in the tracing come back as invented filler in the model;
- convert regions to metres (ground at zero, a named joint as the horizontal origin) and group them into parts in a data file;
- build a part by extruding its outline from one view to the width read from another view, and use the traced regions as the layout of the shell into parts (`detailing.md`), not as plates laid on top. Round and small things (joint discs, barrels, lenses, vents) stay kit primitives;
- a top view is required. Without it the plan shape of the hull and the roof layout are guesses: generate it as an addition to the sheet and have it approved.
