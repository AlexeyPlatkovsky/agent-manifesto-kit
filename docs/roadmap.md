# Roadmap

## Release Stance

The kit uses SemVer-shaped `X.Y.Z` versions with its own part names and bump policy,
`release.major.minor`, defined in the root contract (from 1.8.1 a new skill bumps the last
digit). `package.json` declares the release version and the release workflow publishes that
exact version. The repository is in ongoing post-1.0 feature
development; release history is recorded in `CHANGELOG.md`.

A release groups its changes under one version. Review corrections and follow-ups in an
unreleased PR are recorded in that version's existing changelog section. The root contract
defines version selection and the boundary between pending and already published releases.

## Phases

### 1.1.x — Released adoption baseline

- **Goal:** Provide catalog discovery, deterministic provider adoption, bundles, and optional
  AI-assisted adaptation.
- **Features:** Taskpilot `amk-4` (capability discovery and adoption) and `amk-5`
  (AI-assisted adaptation)
- **Milestone / exit criteria:** Published releases include passing build/tests and aligned
  release metadata; the current baseline is `1.1.2`.

### Next feature horizon — Maintainer-directed evolution

- **Goal:** Extend reusable capabilities and adoption workflows while preserving the
  collection/workshop boundary.
- **Features:** Taskpilot `amk-6` (filtered list views), `amk-7` (capability tags and tag
  filtering), `amk-8` (unique bundle indexes and deduplication, delivered by `amk-121`: one shared pool with
  list-only bundles, 3.0.0), `amk-37` (capability ingestion
  and provider sync), `amk-38` (public `blender-3d` bundle), and `amk-46` (session retro with a
  Stop-hook nudge), plus `amk-56` (cost-aware Blender profiles and evidence/usage handoffs, 1.5.0)
  and `amk-62` (explicit CLI self-update through npm). The pending 1.6.0 continuation,
  `amk-66`, refines existing Blender reference geometry, measured specifications, mesh
  provenance, animated review and frozen deliveries; `amk-69` repairs its reproducible
  organic-mesh validation gate.
- **Milestone / exit criteria:** A feature has accepted requirements, implementation tasks,
  scenarios, passing validation, and synchronized documentation.

## Sequencing & Dependencies

- Product capabilities must be authored under `collection/` before they can be catalogued or
  adopted.
- Provider behavior and catalog scanning must remain synchronized with bundle structure.
- Release metadata follows product or release-affecting changes.
- Taskpilot feature items provide the traceability layer for future implementation work.

## Non-Goals (Over Time)

- Separate hand-authored provider source trees — deferred while deterministic transforms are
  sufficient; `agentkit sync` generates native Claude and Codex copies from the one source.
- User-level (home directory) sync targets — deferred; sync writes into a project.
- Moving workshop capabilities from `.claude/` to `.ai/` — excluded by an accepted local
  project decision.
