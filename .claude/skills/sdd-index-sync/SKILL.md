---
name: sdd-index-sync
description: Rebuilds docs/INDEX.md from the context documents that exist, the ADRs and the Taskpilot items of project amk. Use after a document, ADR or feature item was added, renamed or removed.
---

# SDD Index Sync

Regenerate only `docs/INDEX.md`, from `.claude/sdd/templates/docs/` and the layout in `.claude/conventions/sdd-doc-set.md`:

- the document map with the main and extension docs that exist;
- the Taskpilot pointer table: stable IDs and a short scope, no type, status or description
  (`taskpilot --json item list --project amk < /dev/null`);
- the decision log with each `docs/decisions/ADR-*` and its recorded status.

Keep hand-written "read when" texts and notes. Do not invent a status: report an ADR without one, a stale
`docs/features/` reference, or an indexed item that Taskpilot does not have.

## Output

`Skill: sdd-index-sync - output below`, then documents, items and ADRs registered, and the gaps found.
