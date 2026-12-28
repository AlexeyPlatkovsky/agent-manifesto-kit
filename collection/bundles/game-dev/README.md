# Game Dev

A starter setup for AI-assisted game development, installed into any game project in one pass: phase-based planning with a Taskpilot tracker and roadmap, domain-organized code with balance in data, a checked test pyramid with an optional test range, frame budgets and playtests, Codex image generation and independent code and visual reviews configured per role, Astro Preview registration, and offers of the 3D, art and sound companions the project actually needs.

## Contents

| Item | Purpose |
| --- | --- |
| `game-dev-setup` skill | Entry point: audit the project, propose a table of add / fix / remove / keep, apply after approval, re-review later |
| `game-dev-setup/scripts/` | `audit.py` and `install.py`, plus the runtime that `install.py` copies into the project's `tools/game-dev/` |
| `game-dev-setup/assets/agents-section.md` | The short AGENTS.md section that setup fills from game-dev.json |
| `game-dev-setup/references/config.md` | Every `game-dev.json` key and its default |
| `game-planning` skill | Phases (pre-alpha, alpha, beta, release), tracker shape and granularity, roadmap upkeep |
| `game-code` skill | Domain modules, simulation apart from presentation, balance in JSON or XLSX, Godot 4 and Three.js profiles |
| `game-testing` skill | Test pyramid, affected-only runs, balance simulations, optional test range |
| `game-performance` skill | Frame budget for the target devices, measuring in Godot and Three.js, finding the cost, usual fixes |
| `game-playtest` skill | Play the build as an evaluator, with evidence; prepare short playtests for the user |
| `game-delegation` skill | Image, code review and visual review roles; what stays in the main session |
| `game-code-reviewer`, `game-visual-reviewer`, `game-image-generator` agents | Thin wrappers around `tools/game-dev/delegate.py` |
| `RECOMMENDS.md` | Companion skills and bundles that setup offers when the project shows a need |

The runtime in `tools/game-dev/` (Python standard library; `openpyxl` only for XLSX):

| Script | Does |
| --- | --- |
| `check.py` | Runs every check below, then `commands.lint` (required for Three.js) and `commands.test`; the "done means checked" command |
| `delegate.py` | Codex image generation and cross-agent reviews with models from game-dev.json; prompt on stdin, `--skip-git-repo-check`, MCP servers off for reviews, `--ephemeral`, timeout |
| `balance.py` | `check`: data JSON against schemas; `import [--check]`: XLSX workbooks to JSON with drift detection |
| `pyramid.py` | Test levels by path pattern, focused or skipped tests, inverted pyramid |
| `code_size.py` | Source files: 400 lines warn, 600 fail; 140 columns; comments of 2 lines, descriptions of 5; suppressions with a reason; a baseline that only shrinks |
| `instruction_size.py` | AGENTS.md line limit, skill size, description length; skips skills and agents listed in `.agentkit-lock.json` |
| `prompts/*.md` | Role prompts for the reviewers and image generation; the project may tune them |

## What lands in a project

Setup writes little: a marked section in `AGENTS.md` (about 20 lines), the Claude Code adapter
that imports `AGENTS.md` when it is missing, `game-dev.json`, and `tools/game-dev/`. Everything
else is a proposal row the user approves: Taskpilot clean-up, the roadmap plan, Astro Preview
portal and wiki, companions. Rules that do not apply to the project are proposed for removal;
rules a script can check become checks.

Sync installs all seven skills; agents load only the skill a task needs and only the engine
profile `game-dev.json` names, so unused parts cost nothing at run time.

## Install and requirements

```bash
agentkit sync game-dev --provider claude,codex
```

Then ask the agent: "Use game-dev-setup on this project." Re-run the same request after a
bundle update or when the setup feels stale.

- [Python 3](https://www.python.org/downloads/), verify `python3 --version`. For XLSX balance:
  `python3 -m pip install openpyxl`, verify `python3 -c "import openpyxl"`.
- [Git](https://git-scm.com/downloads).
- Optional: [Taskpilot](https://www.npmjs.com/package/@alexey_platkovsky/taskpilot)
  (`npm install -g @alexey_platkovsky/taskpilot`), [Codex CLI](https://github.com/openai/codex)
  for images and Codex reviews, [Claude Code](https://code.claude.com/docs) for reviews of Codex
  sessions, [Godot 4](https://godotengine.org/download/) or Node 20+ with Vite for the engine
  profiles, `agentkit` to install companions.

Model defaults are written into the project's `game-dev.json` and changed there; see
[config.md](../../skills/game-dev-setup/references/config.md). `commands.lint` and `commands.test` run through the platform shell.

## Boundaries

- No linter config is shipped: setup proposes one that fits the project.
- No CLI changes and no always-on hooks; Astro Preview's wiki hook and the roadmap hook are
  offered by their own skills.
- No game-specific rules, numbers or style guides: those belong to the project.
- Engine profiles exist for Godot 4 and Three.js; other engines get the engine-agnostic rules.
- Companions are offered, never installed without the user's approval.
