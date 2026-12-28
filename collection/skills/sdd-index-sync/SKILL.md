---
name: sdd-index-sync
description: Rebuilds docs/INDEX.md (document map, feature registry, decision log) from the files that exist. Use after a document, feature or ADR of an SDD tree was added, changed or removed; it does not edit those documents (sdd-doc-author, sdd-feature-author).
---

# SDD Index Sync

Regenerate only `INDEX.md` in the docs root (`docs/` unless the project keeps another), from
`.claude/sdd/templates/docs/INDEX.md` and `.claude/conventions/sdd-doc-set.md`:

- the main and extension docs that exist;
- each `features/F<NNN>_*` folder with its requirement, task and scenario counts and its recorded status;
- each `decisions/ADR-*` with its recorded status.

Keep hand-written "read when" texts and notes; replace only the generated rows. Do not invent a status or add rules to the
index. Report gaps, such as a feature without scenarios or an ADR without a status, and leave them to their documents.
If the folder is not an SDD tree, say so instead of building one.

If the template or the convention is missing, keep the tables of the existing `INDEX.md` and update their rows. Without an
index to follow, stop. In both cases tell the user that `agentkit adopt sdd` (npm package `agent-manifesto-kit`) installs the two files; `agentkit sync` brings
only skills and agents.

## Output

`Skill: sdd-index-sync - output below`, then documents, features and ADRs registered, and the gaps found.
