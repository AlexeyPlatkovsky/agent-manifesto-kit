---
name: game-planning
description: Plan a game's work by phase (pre-alpha, alpha, beta, release) and keep its Taskpilot tracker useful - epics, features with separate DoR/DoD, tasks sized as one reviewable change, bugs only when they outlive the work that found them, and a current roadmap. Use when planning work, creating or closing items, moving work between phases, or when the tracker looks noisy.
---

# Game planning

## Prerequisites

- `taskpilot` CLI (`npm install -g @alexey_platkovsky/taskpilot`; verify `taskpilot --help`) and
  an initialized workspace (`taskpilot init . --key <KEY> --name "<Game>"`).
- `game-dev.json` for the current phase. Optional companion `roadmap` for the roadmap page.

## Phases

The current phase is `phase` in game-dev.json; the roadmap plan holds the dates.

| Phase | Goal | Exit criteria |
| --- | --- | --- |
| pre-alpha | The core loop is playable end to end | Every core system works in greybox; each one can be tried alone (in the test range when `policies.test_range` is `required`); numbers come from data; no final art required |
| alpha | Feature complete | Every planned feature exists in first-pass form; first-pass art and sound; balance simulations run; save/load and settings work |
| beta | Content complete and stable | All content in; polish, performance budget met, localization, no known crash; only fixes and tuning land |
| release | Shippable | Store build, platform checks, release notes |

- Work that the current phase does not need goes to a later phase or is cancelled, even when it
  is easy. Visual polish is not pre-alpha work unless it blocks judging the core loop.
- A request from a later phase is the user's decision: do it, say which phase it belongs to, and tag the
  item accordingly.

## Tracker shape

- **epic**: a large capability or milestone area (combat, economy, first biome). Has features.
- **feature**: one player-visible capability. `description` is a short goal, scope and non-goals;
  `dor` and `dod` are separate fields (never inside the description); tests belong in `dod`.
  Every feature has a parent epic and a phase tag (`pre-alpha`, `alpha`, `beta`, `release`).
- **task**: one reviewable change, usually a few hours of agent work, with its parent feature.
  By default there is no task per step, file or review round: steps go in the task's comments. If the
  user wants finer tasks, create them.
- **bug**: a defect that survives the work that found it (found later, in another area, or left
  for another phase), linked to the related feature. A defect fixed in the same task is a comment
  on that task, not an item.
- Status: a parent moves to `in_progress` when its first child starts and to `done` only when all
  children are done or cancelled. Nothing stays `in_progress` without work on it. Obsolete items
  are `cancelled` with a one-line reason; deletion is only on the user's explicit request.
- Item IDs go into branch names and commit messages so the roadmap can link work to items.

## Taskpilot commands

```sh
taskpilot --json validate < /dev/null
taskpilot --json item list < /dev/null
taskpilot --json item create --type feature --title "..." --parent EPIC --tag alpha --description "..." < /dev/null
taskpilot --json item update ID --status in_progress < /dev/null
taskpilot --json item comment ID "What changed and what was verified." < /dev/null
```

- Close stdin (`< /dev/null`): with an open terminal stdin some calls wait or are killed.
- When the CLI cannot set `dor`/`dod`, edit those keys in `.taskpilot/items/<ID>.yaml` as YAML
  lists, keep every other key, then run `validate` at once.
- Validate after every create or update and fix reported errors before going on.

## Roadmap

With the `roadmap` companion: phases and milestones live in `docs/roadmap_plan.json`, the page
is generated from Taskpilot. After items or phases change: `build`, then `check`; never hand-edit
the page. Phase blocks list epics or features, not tasks.

## Procedure

1. Read game-dev.json (`phase`), the roadmap plan and the open items of the current phase.
2. For a new request, find the epic and phase it belongs to. Agree the feature's scope, DoR and
   DoD with the user, then create the feature and its tasks; when the phase is unclear, propose one.
3. Review the tracker when asked or when it looks noisy: merge micro-tasks into one task, turn
   same-task defects into comments, re-parent orphans, cancel obsolete items, move out-of-phase
   work. Propose the changes as a table first; apply after approval.
4. Rebuild and check the roadmap when items or phases changed.

## Output contract

A table: item ID, title, type, phase, action
(created / updated / cancelled / moved / kept), and the `validate` result.
