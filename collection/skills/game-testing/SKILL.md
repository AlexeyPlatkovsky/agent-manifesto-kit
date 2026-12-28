---
name: game-testing
description: Test a game with a real pyramid - many unit tests of rules and data, fewer component and integration tests, a few end-to-end playthroughs; run only what a change can affect while working, and check the shape with a script. Use when adding or changing tests, fixing a regression, or when tests are slow, flaky or top-heavy.
---

# Game testing

## Prerequisites

- `game-dev.json` (`engine`, `tests`, `commands.test`, `policies.test_range`) and `tools/game-dev/` from `game-dev-setup`.
- The engine profile in skill `game-code` names the folders, suffixes and runners.

## Rules

- **Lowest level that catches it.** A rule, formula or data constraint gets a unit test. A scene,
  node or widget with its script gets a component test. Systems talking to each other get an
  integration test. A playthrough (scripted or bot) is e2e and covers a journey, not a rule.
- **Shape is checked.** `python3 tools/game-dev/pyramid.py` fails when a test file matches no
  level, a test is focused or skipped, or a level holds more tests than the level below.
- **Data is tested by its schema and by rules.** Schemas catch shape and range; unit tests catch
  rules across rows (no unit costs nothing, every wave references an existing unit).
- **Balance is measured, not felt.** Balance claims come from batch simulations: many seeded runs
  per configuration, one compact table (win rate, time to kill, resources). Keep the simulation
  command in the repository.
- **Every regression gets a test** at the level where it could have been caught, in the same change.
- **Deterministic tests.** Seed every random generator; no sleeps for timing, step the simulation.
  A flaky test is fixed or deleted the day it is seen, never retried into green.
- **Visuals are reviewed, not asserted.** Screenshots and captures feed the visual reviewer (skill
  `game-delegation`); pixel comparisons only for fixed, deterministic UI.

## Running

- While working: only the tests the change can affect - the touched domain's tests and the
  integration tests that use it. Do not rebuild every asset or run every suite for one change.
- Before reporting done: `python3 tools/game-dev/check.py` (game-dev checks plus `commands.test`).
- Heavy tools (headless engines, Blender, simulations) run one at a time unless the project's
  command runs them in parallel by design.

## Test range

A test range is a scene where each system can be tried alone: spawn units or objects for either side,
tune data values live with sliders, toggle debug overlays, read FPS. The project decides with
`policies.test_range` in game-dev.json:

- `required`: the range opens from the main menu, and a new or changed system gets its entry in the
  same change.
- `optional` (default): keep an existing range current; propose one when systems are hard to reach by
  playing.
- `none`: use the game itself or a debug command.

The engine profile in `game-code` says how to build it. Give the user a short numbered list of what
to check by hand, there or in the game.

## Procedure

1. List the behaviors the change adds or alters; pick the level for each.
2. Write the failing test first for a bug or a new rule; watch it fail for the right reason.
3. Implement, run the affected tests, then `pyramid.py`.
4. Update the test range as `policies.test_range` asks.
5. Run `check.py` and report its lines.

## Output contract

Report tests added or changed per level, the
pyramid line (`test declarations: ...`), what was run while working, and the check.py lines.
