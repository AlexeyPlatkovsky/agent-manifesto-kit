---
name: sdd-index-sync
description: Rebuilds docs/INDEX.md (document map, feature registry, decision log) from the files that exist. Use after a document, feature or ADR was added, changed or removed.
---

# SDD Index Sync

Regenerate only `INDEX.md` in the docs root, from the bundle's `templates/docs/INDEX.md` and the `sdd-doc-set` convention:

- the main and extension docs that exist;
- each `features/F<NNN>_*` folder with its requirement, task and scenario counts and its recorded status;
- each `decisions/ADR-*` with its recorded status.

Keep hand-written "read when" texts and notes; replace only the generated rows. Do not invent a status or add rules to the
index. Report gaps, such as a feature without scenarios or an ADR without a status, and leave them to their documents.
If the folder is not an SDD tree, say so instead of building one.

## Output

`Skill: sdd-index-sync - output below`, then documents, features and ADRs registered, and the gaps found.
