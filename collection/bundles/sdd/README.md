# SDD Bundle

Spec-Driven Development kit: a cohesive, project-agnostic set of capabilities for
creating and maintaining a `docs/` specification tree that drives implementation,
plus reviewing and adopting one into an existing project.

This bundle is product output. It is meant to be copied into a consumer project and
adapted with minimal effort. Its skills and agents live in the kit's shared pool
(`collection/skills/`, `collection/agents/`) and `bundle.json` lists them. The convention, the pipelines and the
templates stay in this folder: they only make sense together, and `agentkit sync` does not install them.

## Contents

| Item | Type | Path | Depends on |
| --- | --- | --- | --- |
| `sdd-doc-set` | convention | `conventions/sdd-doc-set.md` | — |
| Doc + feature templates | templates | `templates/` | `sdd-doc-set` |
| `sdd-doc-author` | skill | `../../skills/sdd-doc-author/` | `sdd-doc-set`, templates |
| `sdd-feature-author` | skill | `../../skills/sdd-feature-author/` | `sdd-doc-set`, templates |
| `sdd-index-sync` | skill | `../../skills/sdd-index-sync/` | `sdd-doc-set` |
| `sdd-spec-reviewer` | agent | `../../agents/sdd-spec-reviewer.md` | `sdd-doc-set` |
| `sdd-gap-analyzer` | agent | `../../agents/sdd-gap-analyzer.md` | `sdd-doc-set` |
| `sdd-bootstrap` | pipeline | `pipelines/sdd-bootstrap.md` | skills + `sdd-spec-reviewer` |
| `sdd-adopt` | pipeline | `pipelines/sdd-adopt.md` | `sdd-gap-analyzer` + skills + reviewer |
| Recommended companions | manifest | `RECOMMENDS.md` | — (optional companions only) |

## The document set it produces

This bundle produces and maintains a `docs/` specification tree (main docs, optional
extension docs, ADRs, and per-feature folders). The structure, document ownership, tiers,
ID scheme, and traceability spine are defined once in `conventions/sdd-doc-set.md` — that
convention is the single source of truth. This README does not restate it.

## Recommended companions

`RECOMMENDS.md` lists optional capabilities from the general collection that complement the
spec-to-build-to-verify loop (brainstorm, test-writer, test-review,
code-reviewer, and so on). None are required — the bundle works on its own. `kit-adopt` and
the SDD pipelines surface them as opt-in suggestions at install time and after the spec docs
are created.

## How to copy

- Whole bundle: `agentkit adopt sdd`. `agentkit sync sdd` keeps the skills and agents current, but not the rest.
- A single skill: `agentkit adopt sdd-doc-author` installs it and says what is missing. It needs the convention and
  the templates of this bundle.
- Every template under `templates/` is plain Markdown and can be copied directly
  into a project's `docs/` and edited by hand if you are not using the skills.
