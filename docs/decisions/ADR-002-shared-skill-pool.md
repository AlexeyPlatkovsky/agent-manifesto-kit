# ADR-002: One shared skill pool, bundles are lists

- **Status:** accepted
- **Date:** 2026-12-28

## Context

Ten of eleven bundles kept their skills in their own folder. A skill could be in one bundle only, so a bundle for films
could not list a modelling skill without a second copy, and `agentkit list skills` did not show bundled skills at all.
Skills made locally drifted away from the kit in several home folders.

## Decision

- All skills and agents live once in `collection/skills/` and `collection/agents/`. A bundle names them in `bundle.json`; the
  same skill can be in several bundles, and installing one bundle never overwrites or breaks another.
- Pipelines, conventions and templates stay in the bundle they serve. Nothing else uses them, sync does not install them,
  and `kit-adopt` names both a skill and a pipeline.
- The kit is the source of truth for every skill that is not tied to one project.
- `collection/renames.json` records former names, so lock files of real projects survive a rename or a removal.
- A sync run touches only the providers it is run for.

## Consequences

- A skill that names another skill has it as an install candidate: a test requires the bundle to include or recommend it.
- A bundle folder with its own `skills/` or `agents/` stops the CLI with the way to fix it.
- A single `sdd` or `qa` skill can be installed without its convention or templates; the CLI says what is missing.
- Renaming or removing a skill needs an entry in `renames.json` and a major part of the version (`release`).
