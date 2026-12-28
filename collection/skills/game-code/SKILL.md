---
name: game-code
description: Write and organize game code - domain modules, a simulation separated from presentation, gameplay numbers and content in data files (JSON with schemas or XLSX imported to JSON) instead of logic, and the engine profile (Godot 4 or Three.js) named in game-dev.json. Use when adding or restructuring game code, adding units, items, levels or tuning values, or when balance data and its checks change.
---

# Game code

## Prerequisites

- `game-dev.json` (`engine`, `balance`) and the runtime in `tools/game-dev/` (from `game-dev-setup`).
- Read only the profile for the configured engine:
  `.claude/skills/game-code/references/engine-godot.md` or
  `.claude/skills/game-code/references/engine-threejs.md`. For `other`, follow the rules below
  and the project's own conventions.

## Rules

- **Domain modules.** Group code by game domain (`combat/`, `units/`, `economy/`, `world/`,
  `ui/`, `audio/`), not by technical kind. One file, one responsibility; a file that needs "and"
  to describe it is two files. `code_size.py` warns past 400 lines and fails past 600: at
  the warning propose a split by responsibility, before the failure forces one. A part that reaches back into the whole `game` object is not split. Shared helpers live in a small `core/` and depend on nothing above.
- **Simulation apart from presentation.** Rules and state change in plain code that renders
  nothing. Rendering, UI, audio and input read that state and send commands. Where the game
  needs replays, networking or reproducible tests, the simulation advances in fixed steps from a
  seeded random generator and never reads wall-clock time.
- **Numbers and content in data.** Stats, costs, timings, spawn tables, drop rates, level lists
  and key bindings live in `balance.data`; logic reads them by id. A literal in logic is
  allowed only for a true constant (a physics epsilon, an array index). Every data file has a
  schema, except JSON generated from a workbook (checked by `import --check`);
  `python3 tools/game-dev/balance.py check` validates them.
- **XLSX source** (`balance.source: xlsx`): edit the workbook in `balance.workbooks`, never the
  generated JSON; row 1 keys, row 2 a note with unit and range, rows from 3 data; sheets starting
  with `_` are notes. Run `python3 tools/game-dev/balance.py import`, commit workbook and JSON
  together; `import --check` fails on drift.
- **Nothing created per frame or per shot.** Meshes, materials, vectors, arrays and nodes in the hot
  path come from pools or reused scratch objects; the engine profile lists the traps.
- **Player text** goes to the localization files with a key; code and data refer to the key.
- **Names** come from the game's vocabulary in its design document; do not invent synonyms.
- **No speculative systems.** Build what the current phase needs (`phase` in game-dev.json).
  Ask before inventing a mechanic the design does not describe.
- **Comments** say why, in English: at most two lines in code, five in a description. No commented-out code.

## Procedure

1. Read the design document's section for the system and the matching engine profile.
2. Put new numbers and content into data first (schema or workbook), then write the logic that
   reads them, then the presentation.
3. Add the tests the change needs (skill `game-testing`) at the lowest level that catches it.
4. Run `python3 tools/game-dev/balance.py check` and the affected tests; before finishing, run
   `python3 tools/game-dev/check.py`.
5. When balance changes need evidence, run or add a batch simulation (many seeded runs, one
   compact table per configuration) instead of judging from one playthrough.

## Output contract

Report modules touched, data files and schemas added or
changed, tests added (with level), and the check.py lines.
