# Recommended Companions

## Purpose

Define the standard way a bundle declares optional companion capabilities — skills and agents of
the kit's shared pool, or other bundles, that complement the bundle but are not in the `includes`
of its `bundle.json`. This lets adoption tooling suggest a fuller setup without the bundle
absorbing or depending on those capabilities.

This convention is factual and structural. It defines how recommendations are declared and
what they mean, not how any capability behaves.

## Declaration

A bundle that has recommended companions has a `RECOMMENDS.md` file in its folder in the kit,
`collection/bundles/<name>/`. It is read from there and is not copied into a project. The file
contains a short intro and a table with these columns:

| Column | Meaning |
| --- | --- |
| Companion | The capability's name |
| Kind | `skill`, `agent`, `pipeline`, or `bundle` (a whole bundle installed as one unit) |
| Suggested source | Where it is in the kit: `collection/skills/<name>/`, `collection/agents/<name>.md` or `collection/bundles/<name>/` |
| Touchpoint | The point in the bundle's workflow where it helps, and why |

## Rules

- **Optional, never a dependency.** A recommended companion is never part of the bundle's
  required environment. The bundle must work fully without any companion installed. A skill or
  agent that the bundle needs belongs in `includes`; it can be in several bundles.
- **Loosely coupled.** Reference companions by name, kind, and a suggested source. A companion
  that is not in the kit is looked up in `collection/renames.json`: its current name is offered,
  and a removed or unknown one is skipped rather than failing.
- **Opt-in surfacing.** Tooling presents companions as suggestions for the user to accept or
  decline; it never auto-installs them.
- **Reference only.** `RECOMMENDS.md` carries no routing, gates, or behavioral rules. It is
  a lookup aid for the offer step, nothing more.

## Surfacing

Companions are surfaced at two moments, both opt-in:
- when the adoption tooling installs the bundle into a target project;
- when the bundle's own workflow reaches the point a companion supports.

In both cases the user chooses which, if any, to adopt; selected companions are installed
through the normal adoption path.
