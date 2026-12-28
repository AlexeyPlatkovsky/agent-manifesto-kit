---
name: game-dev-setup
description: Set up or re-review a game project for AI-assisted development in one pass - audit it, propose what to add, fix or remove (lean AGENTS.md section, game-dev.json with per-role models and policies, tools/game-dev checks, Taskpilot, roadmap, Astro Preview, companions), apply after approval. Use for a game new to this bundle, after a bundle update, or when its AI setup feels heavy or stale.
---

# Game dev setup

One entry point for the game-dev bundle. It never writes before the user approves the proposal,
and it leaves the project with less instruction text, not more: rules that a script can check
become checks, rules that do not apply are removed.

## Prerequisites

- Python 3 (standard library). XLSX balance needs `openpyxl`: `python3 -m pip install openpyxl`.
- Git. Optional CLIs that the audit looks for: `taskpilot`, `codex`, `claude`, `agentkit`,
  `godot`, `blender`, `node`.
- This skill's resources, installed with it under `.claude/skills/game-dev-setup/` (other tools
  use their own skills directory): `scripts/` (audit, install and the runtime copied into the
  project), `assets/agents-section.md`, `references/config.md` (every game-dev.json key).

## Stop conditions

- The project folder is not a game, or the user wants only one narrow change: do that change, skip the setup.
- Uncommitted work (`git.uncommitted` in the audit) in files the proposal would touch: ask the
  user to commit or stash first.
- The user has not approved the proposal table: write nothing.
- `install.py` reports `conflict`: show the file and the difference; ask whether to keep it or
  replace it (`--force-file PATH` for one file, `--force` for every differing runtime file). A
  conflict on the Claude Code adapter is resolved by merging the `@AGENTS.md` import by hand.

## Procedure

The stop conditions apply at every step and halt it.

1. **Audit** (read-only): `python3 .claude/skills/game-dev-setup/scripts/audit.py --project . --json`.
   Read its facts; then read the project's AGENTS.md, the Claude Code adapter that imports it, the
   skills and agents it lists, and the README. Note what each rule is for.
2. **Ask** only what the audit cannot answer, one question at a time:
   genre and the shape of its balance data (see "Balance source" below), the commit policy
   (`on-request` or `after-checks`), the preview policy (`in-game` or `web-page`), the test range
   policy (`required`, `optional` or `none`), the current
   phase if `docs/roadmap_plan.json` does not say it, and the test and run commands if none are
   evident. Defaults are in `references/config.md`; offer them as the first option.
3. **Propose** one table, nothing written yet:

   | Item | Action | Why | Files |
   | --- | --- | --- | --- |

   Actions are `add`, `fix`, `remove`, `keep`. Cover:
   - the AGENTS.md game-dev section and the Claude Code adapter;
   - `game-dev.json` and the runtime in `tools/game-dev/`;
   - code limits (`code` in the audit), before any feature work: a linter and a formatter when the
     project has none (the audit sees config files only; look into `package.json` and
     `pyproject.toml` too), both in `commands.lint` whenever that is empty, and a pre-commit hook
     that runs `code_size.py --staged` and the lint command;
   - files over a limit: format the project first, because formatting makes packed files longer and
     a baseline never rises. Then split, or record `python3 tools/game-dev/code_size.py --baseline`
     and add a task per file. With a baseline already there, a new offender is split or fixed;
   - existing rules that duplicate the section, contradict it, belong to a finished phase, or
     can become a script check (propose the check);
   - model names hard-coded in scripts (`hardcoded_models`): point them at `game-dev.json`;
   - an established test layout that matches no level (`tests.problems`): either map it with
     `tests.levels` in game-dev.json or plan the move into the preset folders - the user picks;
   - gameplay JSON outside the data folder (`json_in_code`): set `balance.data` to where it
     lives or plan the move, and add schemas;
   - Taskpilot: init when missing, re-parent orphan tasks, move DoD out of descriptions
     (rules: skill `game-planning`);
   - the roadmap plan (companion `roadmap`) and the game's Astro Preview entry with wiki and
     README (companion `astro-preview`, following that skill; wiki updates do not commit unless
     the commit policy is `after-checks`); skip a companion that is not installed;
   - companions from `suggest` with their signal, installed with
     `agentkit sync <name> --provider <providers>`; leave out what has no signal.
4. **Apply** after approval, in this order:
   `python3 .claude/skills/game-dev-setup/scripts/install.py --project . --engine <e> --genre <g>
   --phase <p> --balance <json|xlsx> --commit <p> --preview <p> --test-range <p> [--lint-command CMD] [--test-command CMD] [--run-command CMD]`
   (run it with `--dry-run` first and show the output), then the approved removals and fixes,
   then companions, Taskpilot and Astro Preview steps. `install.py` never rewrites an existing
   `game-dev.json`: edit the approved keys in the file, then run it again to re-render the section.
5. **Verify**: `python3 tools/game-dev/check.py` and `python3 tools/game-dev/delegate.py check`.
   Report the printed lines. A failing pyramid or balance check in an existing project is a
   finding to plan, not a reason to weaken the check.

## Re-review

Run the same procedure on a project that already has `game-dev.json`. The audit compares the
runtime with this kit version; the proposal lists stale or adapted runtime files, section drift,
rules that grew back into AGENTS.md, phase changes, and companions that are now needed or no
longer used. Keep project adaptations unless the user chooses the kit version.

## Balance source

The game always reads JSON from `balance.data`. Choose the source by the data's shape:

- **json** (with a schema per file in `balance.schemas`): few entities with nested parameters -
  action, runner, arcade, settings, input bindings.
- **xlsx** (imported to JSON by `tools/game-dev/balance.py import`): tables of many entities by
  many stats that people tune side by side - strategy, tactics, tower defense, RPG, cards.

## Output contract

Report:

| Field | Content |
| --- | --- |
| Mode | setup / re-review |
| Engine, genre, phase | values written to game-dev.json |
| Applied | the approved table rows, each with its result |
| Removed | rules or files removed, with where their intent now lives |
| Companions | installed / offered and declined |
| Checks | the lines check.py and delegate.py check printed |
| Open items | conflicts, failing checks, decisions left to the user |
