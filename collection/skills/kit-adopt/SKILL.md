---
name: kit-adopt
description: Installs a kit bundle or a single capability into a project by hand - copies it, rewrites paths and placeholders, registers it in the project's instructions. Use when the agentkit CLI is not available or the assets need adaptation it does not do.
---

# Kit Adopt

When `agentkit` is available, let it copy (`agentkit adopt <name>` or `agentkit sync <name>`) and do only steps 3 to 6.

1. Settle the source (a bundle, or an item with what its README lists under "Depends on"), the target project, its
   capability folder and its instruction file (`AGENTS.md` or the tool's equivalent).
2. Copy with the bundle's internal structure, so that conventions and templates stay where the skills look for them.
   If the bundle has a `bundle.json`, also copy each capability named in `includes`. It is in the kit's flat
   `collection/skills/`, `agents/`, `pipelines/` or `conventions/`, and goes where a single capability of its type goes.
3. Rewrite bundle-relative paths to the new location.
4. Fill declared placeholders from the project or the user. Other project-specific text stays as it is.
5. Register the capabilities in the instruction file's list of capabilities; add a short labelled section if there is
   none. Do not add routing rules.
6. Offer the companions in the source's `RECOMMENDS.md`; install only those the user picks.

An existing file at the target is shown to the user with the difference, and replaced only on their word. Continue with
the other files.

## Output

`Skill: kit-adopt - output below`, then what was installed and where, rewrites and placeholder values, the registry
change, companions offered, files not replaced, and anything that could not be found.
