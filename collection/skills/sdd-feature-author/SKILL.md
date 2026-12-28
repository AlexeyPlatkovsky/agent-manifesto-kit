---
name: sdd-feature-author
description: Creates or revises one feature folder of a docs/ SDD tree - requirements, tasks and scenarios together, with stable IDs and links between them. Use when a feature is added or changed; for the other SDD documents use sdd-doc-author.
---

# SDD Feature Author

One folder per run: `features/F<NNN>_<short-name>/` in the docs root (`docs/`), with `requirements.md`, `tasks.md` and `scenarios.md`.
`.claude/conventions/sdd-doc-set.md` defines the schema and IDs; the templates are in
`.claude/sdd/templates/features/F000_template/`.

If one of them is missing, tell the user that `agentkit adopt sdd` (npm package `agent-manifesto-kit`) installs both; `agentkit sync` brings only skills and
agents. When the project already has feature folders, follow the newest complete one instead and say that the convention
was not checked. With neither, stop: IDs and links that do not fit the set are costly to change later.

1. New feature: the next free `F<NNN>`. Revision: keep the folder and every existing ID; mark dropped items as superseded
   instead of renumbering.
2. `requirements.md`: summary, the `idea.md` scope item or `roadmap.md` entry it serves, requirements `F<NNN>-R<n>` with
   acceptance criteria that can be observed, constraints, and what is out of scope.
3. `tasks.md`: tasks `F<NNN>-T<n>`, each linked to its requirements, with status and dependencies.
4. `scenarios.md`: Gherkin scenarios `F<NNN>-S<n>` linked to requirements, and a manual checklist.
5. Every requirement has at least one task and one scenario; report those that do not.

Ask when requirements contradict each other, when the feature serves nothing in `idea.md` or `roadmap.md`, or when its
name collides with another feature. Other documents and `INDEX.md` stay untouched.

## Output

`Skill: sdd-feature-author - output below`, then the folder, new or revised, requirement, task and scenario IDs,
traceability gaps, that `INDEX.md` needs a sync, and any blocker.
