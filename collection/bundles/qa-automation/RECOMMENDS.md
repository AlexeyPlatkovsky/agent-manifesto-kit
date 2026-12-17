# Recommended Companions

Capabilities from the general collection that complement the QA Automation bundle.
`test-writer` and `playwright-cli` are used by its pipelines and belong to every installation;
the others are optional. These are surfaced as opt-in suggestions by adoption tooling, including
`agentkit adopt`.

See `../kit-adopt/conventions/recommended-companions.md` for the declaration format.

| Companion | Kind | Suggested source | Touchpoint |
| --- | --- | --- | --- |
| `test-writer` | skill | `collection/skills/test-writer/` | Required: writes the tests in `qa-test-from-spec` |
| `playwright-cli` | skill | `collection/skills/playwright-cli/` | Required for live UI evidence |
| `documentation-maintenance` | skill | `collection/skills/documentation-maintenance/` | Updating testing docs, commands, or workflow notes |
| `test-review` | skill | `collection/skills/test-review/` | Lightweight review when an isolated agent is not needed |
| `code-reviewer` | agent | `collection/agents/code-reviewer.md` | Independent review when QA changes also touch product code |
| `docs-manager` | agent | `collection/agents/docs-manager.md` | Broader documentation stewardship after QA workflow changes |
| `frontend-audit` | skill | `collection/skills/frontend-audit/` | Accessibility and responsive UI audit during browser-based QA |
