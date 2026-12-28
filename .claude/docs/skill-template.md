# Skill Template

Use this template for skills under `collection/skills/` and `.claude/skills/`. A bundle owns no skills: it lists them in
its `bundle.json`. A skill that depends on Blender starts with `blender-`.

A skill is a directory with a required `SKILL.md`: YAML frontmatter, then Markdown instructions. Readers are
current frontier models (2026: Claude 5, GPT-6, Gemini 4). Write what they cannot know, not how to work well.

## Limits

`test/skill-format.test.js` checks these:

- `SKILL.md` is at most 8192 bytes. Detail that only some runs need goes to `references/`, one level deep,
  linked from `SKILL.md` with the condition for reading it ("Read X before the first zone").
- `description` is at most 500 characters and valid YAML; quote it when it contains a colon and a space.
- `name` equals the folder name. It names the capability, not a persona.
- Links to files inside the skill resolve.

A reference file over 100 lines starts with a table of contents.

## File Shape

```markdown
---
name: <lowercase-hyphenated-name>
description: <what it does, when to use it, when not to if a neighbour is close>
---

# <Title>

<One or two sentences: the result and the boundary.>

## Prerequisites      (only with an external tool, CLI, MCP server or service: install, verify, link)

## Procedure          (numbered only when the order matters; otherwise goals and rules)

## Boundaries         (what needs the user's word, what is out of scope)

## Output             (what the report must contain)
```

Only the frontmatter and a body are required. Leave out a section that would state the obvious.

## What to Write

- Facts: tools, commands, paths, formats, versions, thresholds, licences, measured results.
- Decisions the owner made and the reason in a few words.
- Failure modes seen in real runs, with the fix.
- Checks with a concrete pass condition: a command, a number, a frame to look at.
- Exact sequences only for fragile operations, preferably as a script.

## What to Leave Out

- Habits current models already have: read the code first, follow conventions, run the tests, do not invent facts,
  do not overwrite unrelated work, verify before reporting.
- The same rule in several sections (`Safety`, `Stop Conditions`, `Verification`, `Output`). State it once.
- Stops for ordinary obstacles. Ask for confirmation only before an action that is destructive, irreversible,
  visible outside the project, or beyond the request, and when a missing input cannot be found or safely assumed.
  For anything else: say what to do, continue with the unaffected part, report the gap.
- `never` and `must` without a reason. A model reads them as absolute; write the exception or the reason.
- Standing orders to delegate or to review everything. Tie them to size or risk.
- Ready-made output tables for human readers. Name the facts the report needs.
- Model names, unless the skill runs that model. Keep those in one configurable place.

## Output Header

Emit `Skill: <name> - output below` only when a pipeline or manager waits for the result as a gate. Then state the
fields that the next step reads. Otherwise the report is plain text.

## Related Rules

- Routing and cross-agent sequencing stay outside skills, in a pipeline or the manager.
- Skills under `collection/` follow `.claude/conventions/capability-portability.md`.

Sources:
- https://code.claude.com/docs/en/skills
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
