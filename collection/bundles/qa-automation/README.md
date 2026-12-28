# QA Automation Bundle

QA Automation kit: a cohesive, project-agnostic set of capabilities for creating,
debugging, and reviewing automated tests with strong evidence trails, browser inspection,
and validation discipline.

This bundle is product output. It is meant to be copied into a consumer project and
adapted with minimal effort. Its skills and agents live in the kit's shared pool (`collection/skills/`,
`collection/agents/`) and `bundle.json` lists them. The convention and the pipelines stay in this folder: they
sequence exactly these items, and `agentkit sync` does not install them.

## Contents

| Item | Type | Path | Depends on |
| --- | --- | --- | --- |
| `qa-verification` | convention | `conventions/qa-verification.md` | - |
| `qa-test-debugger` | skill | `../../skills/qa-test-debugger/` | `qa-verification` |
| `qa-explorer` | agent | `../../agents/qa-explorer.md` | `qa-verification` |
| `qa-test-reviewer` | agent | `../../agents/qa-test-reviewer.md` | `qa-verification` |
| `qa-test-from-spec` | pipeline | `pipelines/qa-test-from-spec.md` | skills + agents + `qa-verification` |
| `qa-test-debug` | pipeline | `pipelines/qa-test-debug.md` | skills + agents + `qa-verification` |
| `test-writer` | skill | `../../skills/test-writer/` | - |
| `playwright-cli` | skill | `../../skills/playwright-cli/` | Playwright CLI |
| Companions | manifest | `RECOMMENDS.md` | optional |

## Install

```bash
agentkit adopt qa-automation
```

It includes `test-writer` (stage 3 of `qa-test-from-spec`) and `playwright-cli` (live browser evidence for `qa-explorer`
and debugging). `agentkit sync qa-automation` keeps the skills and agents current, but not the pipelines and the convention.

## Workflow Shape

The bundle separates four concerns:

- exploration before implementation
- test creation or debugging
- independent test review
- verification evidence before handoff

The pipelines are routing artifacts. They sequence the bundle's skills and agents, but do
not implement step logic themselves.

## Recommended Companions

`RECOMMENDS.md` lists optional general collection capabilities that complement QA
automation work, especially documentation maintenance, code review and frontend audit.

## How to Copy

- Whole bundle: `agentkit adopt qa-automation`.
- A single item: `agentkit adopt <name>`, plus anything in the "Depends on" column.
- For live browser exploration, install and verify Playwright CLI before using
  `playwright-cli`.
