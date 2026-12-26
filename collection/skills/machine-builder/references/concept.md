# Concept phase

Engineering review, the three concept modes, the approval gate and image prompts.

Concepts serve the design; they are never the final word on mechanics.

**Engineering review** (all modes) — annotate the concept with keep / remove / change:
- every visible part must have a function: armour, actuator, weapon, sensor, cooling, ammo, power, access;
- every joint must be able to move through the range its motions need and have something that drives it;
- armour must not block joints at the extremes;
- contact parts (feet, wheels, tracks, gear) must plausibly carry the mass;
- remove decorative gears, impossible joints, floating parts, details that change between views.

**How real it has to be** is the user's choice, because a game machine is not a working one. Access for the crew (hatch, seat, a way up), room for a reactor, ammunition or instruments, and service details are artistic licence unless the user asked for them. When the design leaves one open, offer it once at the approval gate as an option: what it adds, what it costs, and your recommendation. For example: "the roof hatch is 4.4 m up when the machine kneels; add a folding hoist, rungs, or leave it as a convention?" Unanswered, unattended or declined means a convention: list it in section 2 of the unit brief among the intentional differences, where the reviewer reads it, and go on. It is not an open question of section 9 and blocks no zone. Offer it now, not later: a hoist added after detailing meant a new unwrap, new bakes and new LODs. What the user asked for is a requirement and gets a check (a 1.8 m figure in the seat, the clear width of the hatch).

**provided** — run the review, write the result to `assets/units/<id>/concept-review.md`, go to the approval gate.

**refine** — run the review, then use image generation (edit mode) to redraw the concept in the project's design language with the user's changes and the review's fixes applied, plus a turnaround. Keep the user's design intent; change only what the user asked for and what the review flagged. Where a change leaves a real choice (where the new module sits, how it is mounted), make 2–4 variants in one go that differ in that one named thing.

**generate** — from the brief:
1. 6–9 silhouette thumbnails (solid black on white, same scale, side and three-quarter views).
2. Checkpoint: the user picks 1–2 (with `concept_gate: off`, pick by silhouette distinctiveness against existing units in `units.md` and note why).
3. Design sheet of the pick in colour; 2–4 variants when the brief leaves a real choice.
4. Turnaround.

**Approval gate** (all modes) — The phase ends only with a concept the user approved in this conversation. Show the concept images (all variants side by side, each with one line on how it differs), the keep / remove / change list and anything that departs from the user's reference, then stop and wait. Until the user approves, write no spec and build no blockout, kit part or geometry; work the concept does not depend on (a rename, shared foundations) may go on. A requested change means a new concept round and the gate again. Once the concept is approved, start the unit brief (`brief.md`): its sections 1–4 and 9. An image the user attached to the request is a reference, not an approved concept. With `concept_gate: off`, pick yourself, note why in `units.md` and continue.

Image generation: use whatever is available (the tool's built-in image generation, an image MCP, another tool). If nothing is available, write the prompts to `assets/units/<id>/concept-prompts.md`, ask the user to run them and wait at the gate. With `concept_gate: off`, mark the concept as pending in `units.md` and continue from the `brief` argument: the spec stays the source of truth, silhouettes are checked against that text and existing units, and the reviewer gets that text instead of a concept.

Prompt templates (adapt; keep "no text" — generated lettering is noise):

```text
THUMBNAILS: Sheet of 8 distinct silhouette thumbnails of a {class} {profile} combat machine, {role}.
Solid black silhouettes on white, same scale, side view and three-quarter view, grounded stance,
functional engineering: every joint can move, no decorative gears. Style: {design language summary}. No text.

DESIGN SHEET: Industrial concept of the {class} {profile} machine from the chosen silhouette, three-quarter view,
neutral grey studio background, soft light. Painted armour plates with chamfered edges, visible actuators at joints,
{weapons}. Plausible mechanics only. Matches: {design language summary}. No text, no logos.

TURNAROUND: Orthographic turnaround of the same machine: front, side, back, top. Identical scale and design in all
views, aligned on one ground line, neutral background, flat even light, no perspective, no text.
```
