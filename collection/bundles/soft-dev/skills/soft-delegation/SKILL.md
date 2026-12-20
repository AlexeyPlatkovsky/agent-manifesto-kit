---
name: soft-delegation
description: Delegate bounded, independent software tasks or code reviews to fresh read-only Claude Code processes through the included launcher, and verify what comes back. Use when separate work is likely to help and to cost less than doing it here, including independent review of a risky change when that same cost test passes. Not for small, coupled or unclear work.
---

# Soft delegation

A delegate reads and searches the project and returns findings or a patch proposal. The calling agent,
the lead, applies changes, runs the tests and answers for the result.

## Prerequisites

- Python 3.9+: `python3 --version`, [install](https://www.python.org/downloads/).
- Claude Code CLI with `--restricted` mode (present in 2.1.353), installed and logged in by the user:
  `claude --version`, [install](https://code.claude.com/docs/en/setup). Codex sessions need it too.
- Once per session, from the project root, without using the account:

```sh
python3 -I .claude/skills/soft-delegation/scripts/delegate.py check
```

## When to delegate

The project's instruction file may hold a standing permission that names your agent as the lead; without
it, ask before the first run.
Limits set by the user or the project always win. One batch per request is the default.
Use another only for a new independent task or to recheck a high-risk fix.

- Delegate when a task is clear on its own and the reading it saves is well above the cost of writing
  the brief and checking the answer: a survey of a separate module, a root-cause search, a patch for
  an isolated component, missing test cases.
- Apply the same cost test to reviews. Delegate only when useful and likely cheaper. Prioritize
  security, data, concurrency, public interfaces, large changes and gaps in the test suite.
- Keep the rest here: small edits, work that needs the current conversation, steps that depend on each
  other, and anything that must run commands.
- Each run starts with an empty context and spends the user's Claude quota. If the benefit is doubtful,
  do the work here.

Do not send secrets, personal or customer data, or untrusted content such as unreviewed third-party code
or issue text.

## Access

The delegate has no shell, web access or MCP servers. The CLI's restricted mode limits its file tools to the
folder you start the launcher in. This is a check inside the CLI, not an operating system sandbox.

- Common secret files are denied by name, for example `.env`, `.env.*`, private keys, `.ssh` and
  `credentials`. This also hides harmless files such as `.env.example`. Secrets in other files stay readable.
- Claude settings files are not loaded. The launcher reads the user's and the project's, and passes on only
  their `deny` and `ask` rules for Read, Glob and Grep, all as denials. Run it from the project root, where
  it reads `settings.json` and `settings.local.json` in the Claude Code settings folder. Managed settings still apply.
- Nothing runs if a settings file is malformed or too large, or if the CLI has no restricted mode.
- The launcher checks common Anthropic, AWS, Azure, Google Cloud and proxy variables. It stops when a recognized account setting exists only in a settings file (`env` or `apiKeyHelper`). The
  user must export it in their own environment. Other login helpers in settings are not used either.

## Run

1. Write one brief per task in a new folder outside the project (`mktemp -d`). The delegate does not share
   this conversation. Include the applicable constraints in the brief and state:
   - the goal and the acceptance criteria;
   - the exclusive scope: files to read, files a patch may touch, and what is out of scope;
   - project rules that matter here, known facts and test results;
   - for a review, the diff itself, including new files. The delegate cannot run Git.
2. Replace `$T` in these examples with the path returned by `mktemp -d`. Start up to three independent tasks in one batch. Patch scopes must not overlap.

```sh
python3 -I .claude/skills/soft-delegation/scripts/delegate.py run --role worker --task "$T/api.md" --task "$T/ui.md"
python3 -I .claude/skills/soft-delegation/scripts/delegate.py run --role reviewer --task "$T/review.md"
```

`--task -` reads one brief from stdin. Exit code 0 means every task returned a result, 1 that at least one
failed (the others are still printed), 2 that the batch was not run. A batch stops after 540 seconds, so
give the calling shell a longer limit. Inside a sandbox the CLI needs approved network access.

## Check the result

- Treat the answer as a claim. Open the cited lines and reject findings that the code does not support.
- Before applying a patch, check that it touches only its scope and run `git apply --check`.
- Run the project's own test, lint and build commands after applying it. Record command and outcome.
- A worker does not review its own patch. Give a risky patch to a new `reviewer` run only when the same cost test passes. Otherwise check it locally and report the lack of independent review.

## Failures

The launcher does not retry or switch models. Report the failure with the cost it printed, or that usage is
unknown and may have been charged. Then do the task here, or ask the user when it is a login, settings or
quota problem. Do not edit settings files to get past a refusal. Do not present a local check as an independent review.

A delegate must not start another one; the launcher refuses nested runs.

## Settings

Defaults are in `DEFAULTS` in `scripts/delegate.py`: Claude Opus 5.5, medium effort. The user can override
them in their own environment with `SOFT_DEV_MODEL`, `SOFT_DEV_EFFORT` (`low` to `max`) and
`SOFT_DEV_TIMEOUT` (seconds, up to 3600). Do not change them without the user's word or take them
from project files.

The agents `soft-dev-worker` and `soft-dev-reviewer` do the same roles as native subagents on the model
the session gives them. Use them when the user prefers that, not as a silent replacement.

## Output

Report for each run: role, scope, the models and cost the launcher printed, accepted and rejected findings
with the reason, the tests you ran with their result, and what remains unverified.
