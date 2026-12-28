---
name: kit-adopt
description: Installs a kit bundle or a single capability into a project by hand - copies it, rewrites paths and placeholders, registers it in the project's instructions. Use when the agentkit CLI is not available or the assets need adaptation it does not do; otherwise run agentkit adopt or agentkit sync.
---

# Kit Adopt

When `agentkit` is available (npm package `agent-manifesto-kit`), let it copy and do only steps 4 to 6. `agentkit sync <name>`
installs skills and agents and keeps them current; `agentkit adopt <name>` also installs pipelines, conventions and
templates, once.

## Where Things Are in the Kit

- Every skill is in `collection/skills/<name>/`, every agent in `collection/agents/<name>.md`. This is one shared pool.
- A bundle is `collection/bundles/<name>/`. Its `bundle.json` lists skills and agents of the pool in `includes`; the same one
  can be in several bundles. `README.md` says what depends on what. Pipelines, conventions and other folders such as
  `templates/` stay in the bundle's own folder, and `includes` does not name them.
- `collection/renames.json` maps former names to current ones. Look there when a name is not in the pool: `to` is the
  current name, `null` means that it was removed, and `note` says why or what to do.

## Where They Go

| Kind | Claude Code | Codex | Other tools |
| --- | --- | --- | --- |
| skill (whole folder) | `.claude/skills/<name>/` | `.agents/skills/<name>/` | `.ai/skills/<name>/` |
| agent | `.claude/agents/<name>.md` | `.codex/agents/<name>.toml` | `.ai/agents/<name>.md` |
| pipeline, convention | `.claude/pipelines/`, `.claude/conventions/` | `.codex/pipelines/`, `.codex/conventions/` | `.ai/pipelines/`, `.ai/conventions/` |
| other folder of a bundle | `.claude/<bundle>/<folder>/` | `.codex/<bundle>/<folder>/` | `.ai/<bundle>/<folder>/` |

A Codex agent is a TOML file with `name`, `description` and the text as `developer_instructions`. Keys under `codex:` become
top-level keys; a tool list without `Edit` or `Write` becomes `sandbox_mode = "read-only"`; other Claude keys are left out.

## Procedure

1. Settle the source (a bundle or an item), the target project, its tool and its instruction file (`AGENTS.md` or the
   tool's equivalent). For a single item of a bundle, check the README's "Depends on" for a convention or templates that
   it reads.
2. Copy each name in `includes` from the pool, then the bundle's own pipelines, conventions and folders. Leave out
   `README.md`, `RECOMMENDS.md` and `bundle.json`.
3. Rewrite the `.claude/` paths inside the copied Markdown to the target's folders from the table.
4. Fill declared placeholders from the project or the user. Other project-specific text stays as it is.
5. Register the capabilities in the instruction file's list of capabilities; add a short labelled section if there is
   none. Do not add routing rules.
6. Offer the companions in the bundle's `RECOMMENDS.md`; install only those the user picks.

## Files That Already Exist

- Equal to what you would write: leave it. Another bundle brought the same skill.
- Different: someone edited it, or it comes from another kit version. Show the user the difference and replace it only on
  their word. Continue with the other files.
- Listed in the project's `.agentkit-lock.json`: `agentkit sync` manages it. Report that instead of changing it by hand.

## Output

`Skill: kit-adopt - output below`, then what was installed and where, rewrites and placeholder values, the registry
change, companions offered, files that were already there or not replaced, and anything that could not be found.
