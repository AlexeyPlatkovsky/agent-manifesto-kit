# Soft Dev Bundle

Automatic delegation for software projects: the lead in Codex or Claude Code hands collected small edits and bulk
reading to subagents on a smaller model, and reviews to fresh, read-only Claude processes, then checks the
results itself. It also brings the skills for writing tests, reviewing tests and reviewing code.

## Contents

| Item | Type | Purpose |
| --- | --- | --- |
| `soft-dev-setup` | skill | turn automatic delegation on or off in `AGENTS.md` and `CLAUDE.md` |
| `soft-delegation` | skill | when a hand-off pays, the brief, how to check results, the review launcher |
| `soft-dev-executor` | agent | subagent on a smaller model that carries out a list of mechanical edits |
| `soft-dev-worker` | agent | read-only subagent on a smaller model for findings and patch proposals |
| `soft-dev-reviewer` | agent | read-only subagent on the session's model for independent reviews |
| `test-writer` | skill | write tests from a requirement or a bug, failing first or as coverage |
| `test-review` | skill | check that tests protect the behavior they claim |
| `review-code` | skill | review a diff, branch or set of files by severity |

The last three work without the delegation setup and can also be synced alone by name. All items live in the kit's
shared pool; `bundle.json` lists them.

## Prerequisites

| Tool | Check | Install |
| --- | --- | --- |
| Node.js 20+ | `node --version` | https://nodejs.org/en/download |
| Python 3.9+, only for the review launcher | `python3 --version` | https://www.python.org/downloads/ |
| Claude Code CLI, logged in, only for the review launcher from Codex | `claude --version` | https://code.claude.com/docs/en/setup |

The subagents need only the CLI you already work in. The review launcher always runs Claude, so Codex users need
the Claude Code CLI for it. That CLI must have `--restricted` mode (present in 2.1.353); the launcher's `check`
command tells you if it does not.

## Models

| Agent | Claude Code | Codex |
| --- | --- | --- |
| `soft-dev-executor` | Sonnet, medium | `gpt-6.2-sol`, medium |
| `soft-dev-worker` | Sonnet, high | `gpt-6.2-sol`, high |
| `soft-dev-reviewer` | the session's model | the session's model |

In Codex a read-only agent runs in the sandbox of the session that started it, and the agent file cannot narrow it: `soft-dev-worker`
and `soft-dev-reviewer` then write nothing because their instructions say so. For an enforced limit start the session read-only.

To change them, edit `model` and the effort in the project's `.claude/agents/*.md` and `.codex/agents/*.toml`.
`agentkit sync` keeps edited files and reports them. Codex loads project agents only in a trusted project.

The lead hands work over from about 8 of its own steps (model calls). A one-line fix stays with it. The estimate behind this
number is in the [cost notes](../../skills/soft-delegation/references/cost.md).

## Install

From the project root:

```bash
agentkit sync soft-dev
node .claude/skills/soft-dev-setup/scripts/setup.mjs           # preview
node .claude/skills/soft-dev-setup/scripts/setup.mjs --apply   # one time
```

The subagents are ready after this. Only if you want to use the review launcher, check its requirements too:

```bash
python3 -I .claude/skills/soft-delegation/scripts/delegate.py check
```

For projects that also need documentation, handoff and Git support, include the
[optional companions](RECOMMENDS.md) in the same sync:

```sh
agentkit sync soft-dev documentation-maintenance handoff work-with-git
```

If you sync for Codex only, use `.agents/skills/` in these paths and add `--provider codex` to both setup
commands; for Claude only, add `--provider claude`. Start a new agent session afterwards.

After a bundle update, run `agentkit sync` and repeat preview and setup with the original provider selection. Check the authorized leads in the current section before applying.

## What you agree to

`--apply` adds a short standing permission to the instruction files. From then on the agent may start
delegated runs without asking, for separable work that should cost less than doing it itself, and
for independent reviews of risky changes.
Subagents run in the session's own provider and use its quota. `soft-dev-executor` edits files in your working tree
with the permissions of the session. Each launcher run uses your Claude quota and sends the brief and the files
it reads to Anthropic. A failed or stopped run can cost money too; the launcher prints the reported cost or
says that usage is unknown. You can set
stricter limits anywhere in your instructions; they override the section.

Each section names the lead agents it applies to. A Codex-only section gives Claude Code no permission, even
if `CLAUDE.md` imports `AGENTS.md`.

## Safety

These limits are for the review launcher. Subagents follow the session's own permissions.

- The delegate gets only Read, Glob and Grep: no shell, no edits, no web access and no MCP servers. The CLI's
  restricted mode limits these tools to the project folder. This is a check inside the CLI, not an operating
  system sandbox, so do not use it on untrusted content.
- Common secret files such as `.env`, private keys and `credentials` are denied by name. Secrets in other
  files stay readable.
- User and project Claude settings are not loaded. Only their `deny` and `ask` rules for reading are passed
  on, as denials. If a settings file cannot be read safely, nothing runs. Managed settings still apply.
- If a recognized endpoint, proxy or login is set only in a Claude settings file (`env`, `apiKeyHelper`), the
  launcher refuses to run until you export it in your own environment.
- At most three tasks run in parallel, with a time limit. Failed runs are reported, not retried, and no
  other model is tried. Nested runs are refused.
- The launcher does not use a `claude` executable located inside the project.

The launcher's model, effort and time limit default to Claude Opus 5.6, medium and 540 seconds. Override them in your own
environment with `SOFT_DEV_MODEL`, `SOFT_DEV_EFFORT` and `SOFT_DEV_TIMEOUT`.

## Uninstall

Run the setup first, while its script is still installed:

```bash
node .claude/skills/soft-dev-setup/scripts/setup.mjs --remove --apply
agentkit sync --remove soft-dev
```

This restores both instruction files and leaves your own text in place. The test and review skills go with the
bundle, unless the project also synced them by name.
