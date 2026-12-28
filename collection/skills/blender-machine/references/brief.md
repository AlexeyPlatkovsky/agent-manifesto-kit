# Unit brief

The unit brief is one file, `assets/units/<id>/BRIEF.md`: what must not be lost, what the machine consists of, the order to build it in and what it will be accepted by. Whoever builds or reviews the machine without having seen the discussion works from it. Start it in the concept phase from the user's request and the references (sections 1–4 and 9), complete it with the spec (sections 5–8), and extend it after every user decision. The user reads and corrects it before anything is built.

Why a separate file: decisions live in `docs/art/units.md`, numbers in the spec, parts in the part breakdown. A builder and a reviewer need one entry point that links to those and retells none of them.

## Sections

| # | Section | Holds |
|---|---|---|
| 1 | Role and look | One or two sentences: what the machine is in the game and what makes it recognisable |
| 2 | What to keep | 5–10 traits without which it is a different machine (silhouette, proportions, signature nodes), each checkable on a frame. Then the list "where the model intentionally differs from the reference" |
| 3 | What not to do | The user's prohibitions for this machine, and the general ones repeated here because the reviewer sees only sections 2, 3 and 7: overlay plates that are not real applique armour, seams drawn for the look, invented parts; on a generated-mesh model: kept pieces are not reshaped and get no new seams |
| 4 | References | Files and the role of each: form reference, style reference, part-layout reference. Where they disagree, which one wins |
| 5 | Contract | Scale, axes, envelope, nodes and joints with their ranges, interface points between zones, weapons and systems — as links to the spec and, where the project has them, its export conventions |
| 6 | Zones and order | Large to small: silhouette and load path → joints → shell and its layout into parts → medium details → fasteners. Per zone: its part breakdown (`parts/<zone>.md`), its script on the solids route, the main risk |
| 7 | Detail levels | What must read at gameplay distance, with one node in frame, and up close (0.5–1 m); triangle budget |
| 8 | Checks and acceptance | Scripts and thresholds, comparison cameras, who accepts; what counts as a failure |
| 9 | Questions to the user | One picture per question; a zone does not start while its question is open (unattended or with `concept_gate: off`: take the default and record the question as a proposal) |

## How to write it

- **Every "must" comes with its check.** "Plausible mechanics" does not hold as words: next to it stands the script, threshold or frame that will verify it. A requirement without a check is a wish; mark it as a proposal.
- **List the intentional differences in section 2.** A reviewer sees the reference frames and does not know the user's decisions, so without the list it asks to restore what the user replaced (the long barrels of the reference instead of the weapon the project uses). Everything visible on a frame that is deliberately not like the reference goes in: replacements, changed dimensions, consequences of the contract such as a joint axis that fixes how a part can lie.
- **Link, do not retell.** Style, form rules and the working order live in their own documents. The brief holds only what is specific to this machine.
- **Numbers come from their source.** Copy a dimension into the brief only as orientation, with the file it comes from.
- **Mark the status of every statement**: decided by the user, proposal, open question. Your own reading of a reference is a proposal until the user confirms it.
- **Save the user's marked-up images when they arrive.** An attachment with markup goes into the unit's folder at once and is linked from section 4: a picture left in the conversation is gone in the next session.
- **No presentation direction.** Lighting setups and showreels do not belong here: the model goes into a game.
- Keep it to one or two screens. When it outgrows that, zone details move to the part breakdown and the brief keeps the index.

## Who gets what

- **Builder** (you, or an agent a zone is delegated to): the whole brief, this skill and the files of its zone. A delegation message points at the brief instead of repeating it.
- **Reviewer**: sections 2, 3 and 7 plus frames at the three detail levels; on a generated-mesh model also frames of the source mesh and the fidelity lines. It judges frames against them, not against a general impression.
- **User**: the whole brief before the build, section 9 after every zone.

## What a brief does not replace

Showing each zone to the user. The evidence is in `field-lessons.md`: builders working from the same brief all produced mechanically sound machines, and none reached the look of the model iterated with the user.
