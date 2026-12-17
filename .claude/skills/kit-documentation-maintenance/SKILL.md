---
name: kit-documentation-maintenance
description: Checks whether a completed non-trivial change in this repository needs documentation updates and makes the narrow ones. Use after changes to behavior, commands, structure, workflows or shipped capabilities.
---

# Documentation Maintenance

Start from the actual diff. Documentation roots: `README.md`, `CHANGELOG.md`, `docs/`,
`.claude/docs/project_specification.md`, bundle READMEs and `RECOMMENDS.md`, `collection/NOTICE.md`.

- A changed or removed capability: search all roots for its name, including examples and tables.
- Update only what the change made wrong or incomplete. Docs state facts; behavioral rules stay in `AGENTS.md`,
  skills and conventions.
- If code and docs disagree and the diff does not settle which is right, report the conflict instead of choosing.

## Output

`Skill: kit-documentation-maintenance - output below`, then one status: `documentation updated`,
`documentation checked and no update needed`, or `documentation update needed but blocked`, with the files checked and
changed and, when blocked, the decision needed.
