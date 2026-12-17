---
name: sdd-feature-author
description: Creates or revises one Taskpilot feature item in project amk after discovery, with separate DoR and DoD fields and a child task per implementation task. Use when an agreed feature needs its record.
---

# SDD Feature Author

Taskpilot is the only home of feature records; nothing goes under `docs/features/`. Field ownership, IDs and
traceability are in `.claude/conventions/sdd-doc-set.md`, the planning gate in `AGENTS.md`, commands in the
`taskpilot` skill.

## Before Writing

- Look for an existing item that covers the feature, and for the `docs/idea.md` scope item or `docs/roadmap.md` entry
  it serves.
- Build a gap matrix from code, docs and items: intent, scope, requirements, non-goals, dependencies, edge, error, data
  and permission cases, DoR, DoD, validation. Material gaps go through `kit-brainstorm`; write the record after the
  user has confirmed the decision summary. A broad request for the feature is not that confirmation.
- Creating a new item needs the user's approval.

## The Record

1. One item with `type: feature`. The description is short: problem and value, scope, non-goals, links.
2. `dor` and `dod` as separate, non-empty lists. Acceptance, tests and verification belong in `dod`.
3. One child `task` per implementation task: `F<NNN>-T<n>` in the title, its own scope, `parent_id` set to the feature.
   A task list in prose does not replace them.
4. Every requirement has at least one task and one scenario. In `revise` mode keep existing IDs.
5. Validate, then read the saved YAML to confirm the fields and parents.

## Output

`Skill: sdd-feature-author - output below`, then item ID and title, feature ID, requirement and scenario IDs, DoR and DoD
counts, child task IDs, traceability gaps, the validation result, and any blocker.
