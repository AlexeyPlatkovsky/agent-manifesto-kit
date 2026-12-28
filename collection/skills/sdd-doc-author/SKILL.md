---
name: sdd-doc-author
description: Writes or updates one document of a docs/ SDD tree from its template, inside its ownership boundary. Use for idea, architecture, design, testing, roadmap, an ADR, or an extension doc (api, db, security, operations, integrations, glossary). Feature folders belong to sdd-feature-author, docs/INDEX.md to sdd-index-sync.
---

# SDD Doc Author

`.claude/conventions/sdd-doc-set.md` decides what each document owns, the tiers, the split rule and the IDs; the templates
are in `.claude/sdd/templates/docs/`. Read the convention and the template before writing.

If one of them is missing, tell the user that `agentkit adopt sdd` (npm package `agent-manifesto-kit`) installs both; `agentkit sync` brings only skills and
agents. When the project already has documents of this set, follow their headings, IDs and links instead, and say that
the convention was not checked. With neither, stop: a guessed format would not fit the set.

- One document per run.
- Write from confirmed sources: the user, the repository, existing docs. Mark inferences as assumptions.
- Material another document owns becomes a link, not a copy. When a section of `architecture.md` outgrows the overview,
  move it to the extension doc and leave a summary and a link.
- Ask when two documents could own the content, when it contradicts an owning document, or when the document is not in
  the project's tier.

## Output

`Skill: sdd-doc-author - output below`, then the file, new or revised, sections changed, content moved or linked,
assumptions, whether `INDEX.md` needs a sync, and any blocker.
