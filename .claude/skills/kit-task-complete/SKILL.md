---
name: kit-task-complete
description: Closes non-trivial routed work in this repository with one report - validation evidence per planned gate, then the closure table. Use as the last step of a routed plan, and earlier for the validation part alone when a review waits for evidence.
---

# Task Complete

One report replaces the former separate validation and closure artifacts. Skip it for trivial direct work.

## Validation

`Skill: kit-task-complete - output below (validation)`

One line per gate planned by `kit-manager`: the gate, `passed`, `failed`, `skipped` or `blocked`, and the evidence (command
and result, inspection, reviewer verdict). A skipped or blocked gate needs its reason. Summarize long output. End
with the area that stays unverified, if any.

## Closure

`Skill: kit-task-complete - output below (closure)`

| Step | Skill / Agent | Comment |
| --- | --- | --- |

- Keep exactly these three columns (`.manifesto/protocols/task_complete.md`).
- One row per planned step, also when it was skipped, changed or blocked, with the reason in `Comment`.
- For a routed handoff, `Comment` names its visible artifact, for example `Agent: instruction-evaluator - output above`.
- When a required artifact is missing, write `Blocked:` and its name instead of declaring completion.

Report what happened, not the ideal plan, and add no new steps here.
