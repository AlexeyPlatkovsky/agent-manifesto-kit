---
name: blender-asset
description: Entry point for building or revising one 3D asset in Blender. Writes a measured contract, picks quick, standard or production effort and the right builder skill (sheet with views, photo, hero prop, mech or vehicle, voxel character), and builds simple props, prototypes and focused fixes itself. Use for any Blender model or repair when no narrower skill is named. Not for whole environments (concept-scene-builder), films (blender-film-director) or library clips on a rig (blender-mocap-retarget).
---

# Blender Asset

## Scope

Produce one reproducible asset build or a targeted revision from a task contract: a written
brief, an existing asset or a measured reference. Profiles, stages, reviews and repair limits are
in [`workflows/asset.yml`](workflows/asset.yml); read it first. It is an instruction for the
calling agent, not an executable runner. Invoked directly by a user, act as that coordinator:
write the contract from the brief and recorded defaults, choose profile and builder, then build.

## Choose the Builder

The first row that fits decides; the subject counts before the kind of input.

| Task | Skill |
| --- | --- |
| Hand-keyed motion of a finished model for a game (door, turret, walker) | this skill |
| Voxel-styled character or its gear | blender-voxel-character |
| Mech, vehicle, aircraft, turret, not a photoreal copy | blender-machine |
| Photo as reference, or a photoreal result, a vehicle too | blender-realistic-model |
| Sheet whose views must match by outline: object, character, creature | blender-model-from-sheet |
| Character or creature without a sheet: first get front, side and back views, supplied or drawn, and approved | blender-model-from-sheet |
| One hero prop or building part from concept art or its asset sheet, highest surface fidelity | blender-hero-prop |
| Simple prop, prototype, edit or repair | this skill |

A revision stays with the skill whose builder script made the asset. If the skill is not
installed, tell the user `agentkit sync <skill>` (CLI of the npm package `agent-manifesto-kit`)
and go on only with work that does not need it (contract, measurements, licences); do not
imitate it or report its checks as passed.

A clean orthographic sheet is accepted at 95 % outline overlap or more in every view, measured
by blender-model-from-sheet, never judged by eye.

## Prerequisites

- `agentkit sync blender-3d` installs this skill with its companions and the `visual-reviewer` agent.
- Install [Blender](https://www.blender.org/download/); verify `blender --version`.
  Store its executable path in consumer-project configuration if it is not on `PATH`.
- Install [Python 3](https://www.python.org/downloads/); verify `python3 --version`.
  The state and usage helpers use only the standard library.
- Reference-image tools additionally need Pillow and numpy; see blender-model-from-sheet.

## Inputs

A task contract supplies the brief, chosen profile, authoritative input paths, output paths,
acceptance criteria, required views/checks and applicable tolerances. Include units, axes,
origin, dimensions, polygon/material constraints and target engine only when relevant.
Identify editable source versus derived outputs. A revision also names the changed region,
existing failures, allowed changes and previous evidence to reuse.

Every profile, however small the asset, starts from a measured spec sized to the task (for a
revision, the changed region): relevant dimensions, colours per region, a feature checklist with
regions, and tolerances. Without a reference, the brief's numbers and recorded defaults are the
spec. Acceptance compares them in the contract's required views; "looks similar" is not a criterion.

## Procedure

Apply Stop Conditions immediately during every step; return the blocked work and evidence gaps.

1. Inspect the named inputs and existing scene before writing. Use existing project conventions;
   otherwise record reasonable units, axes and origin defaults in the task contract. Do not
   impose character conventions on props or architectural assets.
2. Make the smallest persisted Blender Python builder or edit script that produces the requested
   change. Preserve user-authored geometry, materials and names outside that change. Save to
   the agreed output; never overwrite an authoritative hand-edited `.blend` by rebuilding it.
   Build into a new file and reconcile when script and scene disagree. Expose tunable values as
   command-line overrides (`blender -b --python build.py -- --set NAME=VALUE`); a parameter
   search passes values that way and never rewrites the builder's source with sed or shell loops.
   Wait for background builds and renders on the job's own completion signal (harness job
   tools or its process ID); a process-name polling loop can match itself and never end.
3. For a new asset, establish scale and primary forms before details. For a narrow repair,
   edit the affected region; do not restart the whole asset or regenerate unchanged views.
4. Run the contract's relevant technical checks and render the affected views at the intended
   presentation or gameplay size. Record checks as `pass`, `fail` or `not_tested`, with scope,
   sample coverage and artifact paths. Missing tools or evidence cannot count as a pass.
5. Save the editable `.blend`, its builder/edit script and requested exports. Return the
   artifact paths, evidence, remaining defects and actual changes for the coordinator's next
   gate. Called by a separate coordinator, stop after this one stage; invoked directly, go on with
   the next stage of the profile.

## Generated and Imported Meshes

Image-to-3D output, scans and downloaded models enter as inputs, not as finished assets.
Record provenance per run (source or generator and version, licence, input image, seed,
settings) next to the asset. Check the licence of every model in the chain, including
preprocessing such as background removal, whose weights may forbid commercial use. Verify
up-axis, facing and scale after import (some generators export lying along Y), cull hidden
inner shells before decimating, and render the back and a posed view before skinning: a
single-view generator invents the far side. Accepted results are frozen by the workflow's
completion rules; re-verify a frozen manifest before shipping a rebuild of its files.

## State and Usage Helpers

Resolve scripts relative to this skill directory, not the shell working directory.
`python3 scripts/task_state.py --help` describes compact task state, file-dependent evidence
and bounded repair reservations. `python3 scripts/record_run.py --help` describes per-phase
usage records. Store their output in a consumer task directory outside synced skill files.
They do not launch agents, render, collect billing automatically or enforce a live money cap.

## Stop Conditions

- An essential reference/input is missing, acceptance criteria conflict, or an edit would
  overwrite authoritative work: return the concrete blocker without changing that work.
- A required check cannot run: record `not_tested` and return the missing capability.
- The coordinator has not reserved a permitted repair round: do not start another repair.
- A model or asset in the input chain has an unknown licence, or one that forbids the intended
  use: do not ingest it; return the licence gap.

## Output Contract

`Skill: blender-asset - output below`

Report: profile and stage; changed artifacts; checks with status and scope; evidence paths;
known defects or blockers; usage-record path (or unavailable metrics). The asset files and
persisted script are the primary output. Never claim overall acceptance before the profile's review and
delivery stages are done.
