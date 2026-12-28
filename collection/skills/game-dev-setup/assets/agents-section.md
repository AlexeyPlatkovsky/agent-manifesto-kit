<!-- game-dev:begin (managed by game-dev-setup: change game-dev.json, then re-run the setup review) -->
## Game development

- Settings live in `game-dev.json`: engine {engine}, genre {genre}, phase {phase}, a model per
  role, and the policies below. Change models and policies there, never in scripts or prompts.
- Phase {phase}: build only what this phase needs; move the rest to a later phase or drop it.
  Phases, roadmap and Taskpilot items: skill `game-planning`.
- Code is split into domain modules. Gameplay numbers and content live in `{data}` ({balance}),
  never in logic. Layout, data and engine rules: skill `game-code`.
- Source files stay under {max_lines} lines. When a change grows a file past {warn_lines}, name it in the final
  report with a way to split it. Do not get around a limit with packed lines, numbered files or a suppression.
- Write each test at the lowest pyramid level that catches the behavior. While working, run the
  tests the change can affect; {test_range}. Skill `game-testing`. Frame budget: skill
  `game-performance`; trying the build as a player: skill `game-playtest`.
- Images are generated, and risky code and visuals that must match a concept are reviewed, by the roles
  in `game-dev.json` through `tools/game-dev/delegate.py`. Skill `game-delegation`.
- Text for AI readers (instructions, prompts, code comments) is English. Player-facing text lives
  in localization files.
- Commits: {commit}
- Previews: {preview}
- Done means checked: run `python3 tools/game-dev/check.py` and report what it printed. When a rule
  can be checked by a script, add the check instead of another sentence here.
<!-- game-dev:end -->
