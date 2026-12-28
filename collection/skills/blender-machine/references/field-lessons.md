# Field lessons (a light scout walker built as solids; five builders working from its brief; a humanoid light mech on an approved generated mesh; a 6 m biped taken to walk, run and boarding in an engine)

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

## A second machine: an approved generated mesh (`solids+generated_mesh`)

- The user approved an image-to-3D mesh as the form reference. For four passes the torso and the head were then built as solids "after the mesh". An independent review returned small remarks each time (seams, shields) and never said that the form had left. The user rejected all of it at once: the geometry of an approved mesh must not change; removing what is superfluous and closing gaps is allowed.
- Taking the pieces as they are was accepted at the first showing: assign each to a node and a material, cut what crosses into another zone or is hidden inside neighbours, cap the open edges, check by number that the source vertices are in place.
- Before the remaining zones were converted, a "mesh | model" sheet per zone from one camera let the user decide in one answer.
- Body checks cannot pass on raw pieces: a generator seats them into each other. The user's decision: the look matters more. Such nodes are recorded as check debt and their geometry is not changed for the check; poses and rotation are still checked on the assembled model.
- Seams on the kept pieces took four rounds of sketches — cutting planes; lines along mesh edges; a layout into named parts with armour-coloured grooves; straightening and mirroring — until the user stopped the work. Edge highlights were accepted at the first showing: the distance to the convex edges of each face baked into the model, a light band drawn along them by the material.
- Small errors that cost a round each: a part squeezed along a neighbour's axis instead of its own normal came out skewed; the generator returned the leg as a straight line leaning back, and the rest stance had to be set by the assembly; the user's marked-up attachments were not saved into the project when they arrived.
- Fixes by the user's direct remarks were not counted as passes, and that read as licence to keep trying. A rejection by the user is now counted: two in a row on one element, whatever changed between the attempts, and the builder stops and proposes another approach.

## A third machine: from one drawing to clips in the engine

- Walk and run were keyed on the blockout, before any detail existed, and showed the knee range and the leg reach that static poses had not asked for.
- `validate.py` of that time skipped parts on neighbouring bones: a hatch turned 40° into the hull passed. A rig limit that held a posed bone back passed too, since the broken pose never happened. Both are failures now.
- Boarding was thought of last. The folding hoist was the builder's idea, added after texturing: unwrap, bakes, LODs and collision bodies were made again. The user called it artistic licence, to be offered and not required (`concept.md`).
- The extreme poses of the hoist were clean while its stirrup brushed a side plate halfway through the swing. Only the frames between the poses showed it.

## Comparing builders in isolated copies

- An isolated copy must not contain the finished solution: zone scripts, exports, part breakdowns, renders, reports, the model in the engine folder.
- The assembly script of a unit usually overwrites the model the game loads. Variants go to the unit's `variants/` folder and comparison builds to a separate copy of the project.
- Verify the result yourself with the project's own scripts on the builder's model, check that shared tools and the spec are unchanged, and read the builder's log for anything opened outside its folder. A builder's report is a report, not a measurement.
- A sandbox that blocks the renderer forces a looser mode for that builder; record the inequality next to the results.
