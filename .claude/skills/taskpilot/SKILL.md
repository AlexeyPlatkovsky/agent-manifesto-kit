---
name: taskpilot
description: Reads and changes this repository's local Taskpilot items (project amk) - find, create, update, link, comment, soft-delete - and derives the branch segment from an item. Use when work needs a tracked item or an item's record changes.
---

# Taskpilot

`AGENTS.md` (Feature-planning gate, Work Standards) owns when an item is needed, what each field holds and who
approves creation. `sdd-feature-author` writes new features. This skill is the tool.

Install: `npm install -g @alexey_platkovsky/taskpilot`
([docs](https://www.npmjs.com/package/@alexey_platkovsky/taskpilot)); verify with `taskpilot --help`. The workspace
`.taskpilot/` was initialized with `taskpilot init . --key amk --name "Agent Manifesto Kit"`.

## Commands

Close stdin, or some calls wait for input:

```bash
taskpilot --json validate < /dev/null
taskpilot --json item list --project amk < /dev/null      # --include-deleted only to recover or audit
taskpilot --json item show amk-1 < /dev/null
taskpilot --json item create --title "<title>" --type task --status backlog --created-by "<agent>" < /dev/null
taskpilot --json item update amk-1 --status in_progress < /dev/null
taskpilot --json item comment amk-1 "Short factual update." < /dev/null
taskpilot --json item parent CHILD_ID PARENT_ID < /dev/null
taskpilot --json item blocks BLOCKER_ID TARGET_ID < /dev/null
taskpilot --json item relates SOURCE_ID TARGET_ID < /dev/null
```

`create` also takes `--description`, `--priority`, `--parent` and repeated `--tag`; types are `epic`, `feature`, `task`, `bug`.

- List before creating. If two items fit, show both and let the user choose.
- The CLI has no `--dor` or `--dod`: add them as YAML lists to `.taskpilot/items/<id>.yaml` and keep every other key.
  Do not move them into the description.
- Validate after every change and fix reported errors before going on.
- Deletion is a soft delete, `item update <id> --status deleted`, after the user confirms the item's ID and title.
- Evidence and later decisions go into comments.

## Branch Segment

The item ID in lowercase with a three-digit number: `amk-1` becomes `amk-001`. `work-with-git` creates the branch.

## Output

Report the item IDs and titles, what changed, and the validation result. In a routed plan start with
`Skill: taskpilot - output below`.
