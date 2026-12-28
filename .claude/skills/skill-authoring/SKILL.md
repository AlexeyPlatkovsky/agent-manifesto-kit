---
name: skill-authoring
description: Writes a new SKILL.md or revises an existing one against the kit's skill template and limits. Use when a skill under collection/ or .claude/ is created, merged, split or materially changed; not for agents, pipelines or wording-only fixes.
---

# Skill Authoring

The template, limits and the lists of what to write and what to leave out are in `.claude/docs/skill-template.md`.
Read it first. `.claude/pipelines/skill-authoring.md` owns the review, validation and closure stages.

## Procedure

1. Settle the name, location (`.claude/skills/` for the workshop, `collection/` for the product) and whether this is a
   new skill or a revision. Check the catalog (`agentkit list`) for a skill that already covers the job: extend or
   merge it instead of adding a neighbour.
2. Collect the material: what went wrong without the skill, real commands, numbers, owner decisions. A skill with
   nothing beyond general good practice is not worth shipping; say so.
3. Write `SKILL.md`. For a revision, keep facts, thresholds and owner decisions, and cut what the template says to
   leave out. Move detail to `references/` rather than deleting it when a run can need it.
4. For product skills apply `.claude/conventions/capability-portability.md`: no project paths, names or local
   workflow. Refer to another skill only as optional, with what to do when it is absent.
5. When a skill is removed, renamed or merged, update `README.md`, bundle READMEs, `RECOMMENDS.md`, `NOTICE.md`, tests
   and scripts that name it, and write the migration into `CHANGELOG.md`. Add the former name to
   `collection/renames.json` (the new name, or null with a reason), so that `agentkit sync` migrates old lock files.
   A new skill joins every bundle it serves through `includes` in the `bundle.json`; the skills it names must be there
   too, or in the bundle's `RECOMMENDS.md` as optional.
6. Run `npm test`.

Ask the user when the location is ambiguous, when the request conflicts with `.manifesto/`, or when a name is already
taken and it is unclear whether to revise or rename.

## Output

`Skill: skill-authoring - output below`, then the files changed, new or revised, size in bytes, and what was cut or moved.
