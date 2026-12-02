# Field lessons (a light scout walker built as solids; then five builders working from its brief)

## Results to calibrate expectations

- The reference build ("canon") took several sessions with the user: seven zones as exact solids, about 23 thousand triangles, 52 poses without collisions, centre of mass over the support with 0.10 m to spare.
- Then five fresh builders (five models from two vendors, different effort levels) each got an isolated copy of the project without the finished solution, the unit brief and this skill, and up to five build → checks → frames → review passes with an independent reviewer that saw only frames and sections of the brief.
- Mechanics: all five passed every check with untouched thresholds — closed bodies, joints through their range, poses, full hull rotation, support margin 0.12–0.25 m. The brief and the checks carry the contract.
- Look: the reviewer accepted none. Whole-machine silhouette match with the canon was 73–93 % depending on the view and builder; three of five came out at half the canon's triangles, with simpler shells and nodes.
- Cost: 20–72 minutes each. The most expensive run cost about ten times the cheapest and was not ten times closer.
- Every run stopped after two or three passes, on the rule "two passes in a row ended on the same remark".

## Why the look did not arrive

- **The reviewer could not see what it was asked to judge.** A 15 mm seam is about 1.5 pixels on a whole-machine frame. Builders also merged several views into one sheet to fit a file limit, which shrank details further.
- **References argued with decisions.** The reviewer asked for the long barrels and fanned toes of the form reference; the user had replaced the weapon, and the joint axes in the spec fix how the toes lie. Nothing in the reviewer's input said so.
- **A visibility problem was reported as a defect.** "The knee fork cannot be traced in the three-quarter view" sent a builder to change geometry that was already correct.
- **The stop rule fired too early**, before a builder had tried a different method.
- **Words do not carry a look.** Ten traits and one layout sheet did not replace showing each zone to the user.

## What changed, and its effect

- The brief lists where the model intentionally differs from the reference; the reviewer is told that such a difference is not a remark.
- Frames: one view per file; at least three close-ups with a field no wider than 1.5 m.
- The reviewer names, under "not visible", the frame it needs; the builder adds the frame and leaves the geometry alone.
- Stop when one remark has survived three passes; after its first repeat change the method; a remark that contradicts the brief becomes a question to the user.
- Re-reviewing the same model with these changes gave two remarks instead of five; the disputed ones were gone and the knee moved to "not visible" with the frame named. One run: reviewer variance was not measured.

## Seams and shells

- The user rejected a shell detailed with overlay plates: the same shell split by grooves, seams and folds looked better and more believable. The rule that followed: a seam is the boundary of a separately made part.
- The first seams were ragged: a groove assembled from one slab per segment, along polyline points that were not real edges. Rims taken off each part by shifting its joint face fixed it.
- A rim "missing" on half of a seam was a zero-thickness skin left by a coplanar cut. No body check saw it; a mesh section did at once.
- The user's markup drawn over a render (part boundaries in a bright colour) was the fastest way to agree on a layout: transfer the lines into the script's numbers and show the result next to the markup from the same camera.
- Seam schemes are cheap to vary once regions and layout are separate functions: four alternative layouts of the same hull were built and compared on one sheet, and the user picked one.

## Comparing builders in isolated copies

- An isolated copy must not contain the finished solution: zone scripts, exports, part breakdowns, renders, reports, the model in the engine folder.
- The assembly script of a unit usually overwrites the model the game loads. Variants go to the unit's `variants/` folder and comparison builds to a separate copy of the project.
- Verify the result yourself with the project's own scripts on the builder's model, check that shared tools and the spec are unchanged, and read the builder's log for anything opened outside its folder. A builder's report is a report, not a measurement.
- A sandbox that blocks the renderer forces a looser mode for that builder; record the inequality next to the results.
