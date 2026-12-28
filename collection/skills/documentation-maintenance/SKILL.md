---
name: documentation-maintenance
description: Finds documentation that a completed change made wrong or incomplete and updates only that. Use after changes to behavior, public interfaces, commands, architecture or project structure. For new documentation, a reorganization or a review of many documents use the docs-manager agent, for changelog entries prepare-release-notes.
---

# Documentation Maintenance

1. Take the change from the diff, not from memory. Search the project's documentation roots (README, `docs/`, guides,
   the root instruction file) for the names, commands, paths and behaviors it touched.
2. Correct what is now wrong or incomplete, in place. Add a section only for a concept that has no home yet.
3. Check that changed commands run, paths exist, and links, anchors and indexes still resolve.

- Documentation states facts. Rules for agents belong in the project's instructions, skills or conventions.
- When code and documentation disagree and it is not clear which is right, report the conflict; do not rewrite the
  document to match.
- Creating, moving or reorganizing documentation folders needs the user's request.

## Output

One status: `documentation updated`, `documentation checked and no update needed`, or `documentation update needed but
blocked`, with the files checked and changed and, when blocked, the decision needed. When a pipeline waits for the
result, start with `Skill: documentation-maintenance - output below`.
