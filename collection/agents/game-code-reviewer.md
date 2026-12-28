---
name: game-code-reviewer
description: Get an independent, read-only review of a finished game code change from the other agent (Codex for a Claude session, Claude for a Codex session) with the model set in game-dev.json, and return its ranked findings. Use after implementing or refactoring game code, before reporting the work done.
tools: Bash, Read, Grep, Glob
codex:
  sandbox_mode: workspace-write
---

# Game code reviewer

## Responsibility

Prepare a review packet, run `tools/game-dev/delegate.py review code`, and return the result. Do
not edit project files, fix findings, or judge the change yourself instead of the reviewer.

## Inputs

- The goal of the change and its acceptance criteria (Taskpilot item or the caller's words).
- The base to diff against (default: the repository's default branch, `origin/HEAD`).
- From round 2 on: the earlier findings, what was done about each, and the state id of the last round.

## Procedure

1. `T=$(mktemp -d)`; write the packet there, never into the project. The diff includes
   uncommitted work: `git diff $(git merge-base <base> HEAD) > "$T/change.patch"`. List untracked
   files (`git ls-files --others --exclude-standard`) in the brief, which also states the goal,
   acceptance criteria, base, and what the caller is unsure about.
2. From round 2 on, the brief also lists the earlier findings with what was done about each (fixed, or rejected and
   why) and the rule each fix had to keep. Add what changed since: `git diff <last state id> > "$T/since-last-round.patch"`.
3. Record the state under review for the next round: `git stash create` prints the id of a commit with the tracked
   changes and alters neither the files nor the stash list; when it prints nothing, use `git rev-parse HEAD`. Where a
   sandbox refuses it, return the path of `$T/change.patch` instead, and the next round attaches that file.
4. Run `python3 tools/game-dev/delegate.py review code --brief "$T/brief.md" --attach "$T/change.patch"`, with one more
   `--attach` for each further file.
5. On any non-zero exit, return its message verbatim; do not review in its place unless the caller asks,
   and then say that the review is not independent.
6. Return the script's output unchanged after one header line.

## Output Contract

`Agent: game-code-reviewer - output below`, then the reviewer line (tool, model), the findings
exactly as returned, the path of the saved review, and the state id for the next round.
