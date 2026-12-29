# Changelog

All notable changes to this project are documented in this file.

Maintain this file as part of product or release-affecting work. Release automation publishes the version declared in `package.json`.

## 3.0.1 - 2026-12-29

`blender-film-director` gets what directing a longer film with it showed. New settings are off by default; smoke, flying
pieces and knees look different in every film.

### Added

- Looks: `bounce` (weak light colours a shadow before it reaches the lit tone; also per material in `mat()`) and `vignette`
  (darker corners).
- `sound.json`: `pan`, `far`, `start` and `in` for a sound, `hush` for a short silence before a blow.
- `after_camera`, a function of the film for rain and other things that belong to the camera of a frame.
- Advice on a light for each fighter and on comparing the numbers of a picture with its concept.

### Changed

- Smoke is made of lobed puffs instead of balls (`Dust(..., fine=5)` close to the lens), and flying pieces have chipped edges
  instead of being boxes. Puffs that are gone are no longer drawn.

### Fixed

- A leg that swings high, to the front or to the back, no longer turns its knee round.
- `"fade": 0` in a bed of `sound.json` starts the bed at once instead of stopping the mix with an error.

## 3.0.0 - 2026-12-28

One shared pool holds every skill, and a bundle is only a list. The same skill can be in several bundles, installing one
bundle never overwrites another, and what depends on Blender starts with `blender-`.

### Migration

Run `agentkit sync` once in each project. It replaces former names in `.agentkit-lock.json`, installs the skills under their
current names, removes the unmodified old copies and prints each step.

| Former name | Current name |
| --- | --- |
| `machine-builder` | `blender-machine` |
| `concept-asset-builder` | `blender-hero-prop` |
| `realistic-reference-blender` | `blender-realistic-model` |
| `blender-reference-model` | `blender-model-from-sheet` |

- Names that left in 2.0.0 no longer stop a sync: they are replaced or dropped with the reason.
- A skill with a locally edited file stays whole under its old name; the report says where to move the changes.
- Copies made with `agentkit adopt` are in no lock file; delete the old folders by hand.
- A script that relied on `agentkit sync --provider claude` to delete the Codex files needs `--drop-provider codex` now.
- Projects with the `game-dev` bundle: run `install.py --force-file` of `game-dev-setup` for `delegate.py`, `gamedev_config.py` and
  `prompts/code_review.md` to refresh the copies in `tools/game-dev/`.
- Projects with a `roadmap` page: build it once more, it was missing the items that Taskpilot archives.
- `compare.py` of `blender-model-from-sheet` exits with 0 (passed), 1 (below the limit) or 3 (as good as a sheet allows whose
  views disagree; not a pass) and writes a nested `compare.json`. `mesh_report.py --baseline/--protect` guards approved parts.

### Added

- Bundles `assets` (sounds, music, models, textures, skies, animation clips) and `blender-film` (filming, and the skills it
  hands models, motion, sound and music to).
- `blender-film-director`: story, storyboard, camera, animatic, edit and final render of a film in Blender, with a contract for
  the models it is given. Haze, lines, lamps, edge light, glow and trails of a shot can be changed without a new render
  (`render --layers`, `assemble`), and `study` measures cuts and rhythm of a reference clip.
- `blender-voxel-character`: voxel-styled characters from rigid parts on a grid.
- `local-music-gen` and `local-audio-review`: music from ACE-Step, and quality scores and measurements of audio, both on an
  Apple-silicon Mac.
- `collection/renames.json`: former names, read by `sync`, `adopt` and `list`.
- `agentkit sync --drop-provider <claude|codex>` removes a provider's synced files.
- `agentkit list` shows for each skill the bundles that install it, and what a former name is called now.

### Changed

- **`blender-3d`** also lists `blender-realistic-model`, `blender-hero-prop`, `blender-machine`, `blender-voxel-character`,
  `concept-scene-builder`, `compare-page`, `free-3d-assets`, `free-animations` and `mixamo`.
- **`blender-model-from-sheet`** builds characters and creatures too: it traces joints and inner lines, checks for crossing
  parts, and requires at least 95 % outline overlap per view on a clean orthographic sheet, measured by overlay. Low-poly is a
  default that the task can change.
- **`qa-automation`** installs `test-writer` and `playwright-cli`, which its pipelines need.
- `agentkit sync --provider X` writes only for that provider and leaves the other one's files alone. The lock file records items
  that are synced to fewer providers than the project uses.
- `agentkit sync` keeps or removes a skill as a whole, and warns when a settings file still calls a script it removes.
- `agentkit adopt` leaves a target alone that already equals the kit's version, and installs a single skill of any bundle,
  with a note when it needs files that only the bundle has.
- `agentkit ingest --bundle <name>` puts the item into the pool and adds it to the bundle's list.
- **`mixamo`**: `check` tests the token, and `download` refuses an existing file and a clip name that is inexact or not unique.
- **`free-3d-assets`** uses version 3 of the ambientCG API; version 2 gets no updates. **`free-animations`** also lists KinemIQ.
- **`free-sounds`** no longer searches by script, because Freesound and OpenGameArt ask programs to stay out: `search` and
  `get opengameart` are gone. A person searches in the browser; `get freesound <number>` fetches a chosen sound, and files from
  OpenGameArt and Kenney are saved by hand and registered with `add`.
- `free-3d-assets`, `free-animations` and `free-sounds` send the name `agentkit-assets/<version>` with their requests, as the API
  terms of Poly Haven ask.
- **`sfx-creator`** says at the start that the sfx-factory is a private tool of the kit's author, and has a way without it: Stable
  Audio 3 from its publisher.
- **`pencil-design`** follows the renamed product pen.dev and its present tools. **`playwright-cli`** uses `npx playwright cli` for a
  local install.
- **`astro-preview`** covers wiki subpages and the format of Reviews, and updates wikis with Claude Sonnet 5.6 by default. A model
  written in a project's `.astro/portal.json` stays. **`compare-page`** plays the sound of video groups on request.
- **`soft-delegation`** and the `soft-dev` bundle start Claude Opus 5.6 by default.
- Pinned to tested versions, because newer ones break the scripts: three.js 0.187.0 in `blender-hero-prop`, build123d 0.13.0 in
  `blender-machine`.
- ElevenLabs skills name the model in every request, since two API defaults are switched off in early 2027, and replace the deprecated
  commands of `dubbing` and `usage`.
- Each ElevenLabs group installs `elevenlabs-shared` itself; `elevenlabs-core` is needed only for voices, models and usage.
- A bundle folder with its own `skills/` or `agents/` stops the CLI with the way to fix it.

### Fixed

- `blender-hero-prop`: a baked part no longer paints over the edge of its neighbour in the texture.
- `blender-mocap-retarget` and `blender-asset`: scripts that failed or measured wrongly in Blender 5.2 and 5.3.
- `kimodo-motion`: the setup steps work again (missing submodule, model path, downloader on macOS).
- `self-reflection` reads the compressed session logs of Codex.
- `roadmap` shows archived items, hides deleted ones and accepts item ids in lower case.
- `codex exec` calls of `blender-hero-prop` and `game-dev-setup` never ask for approval, so nothing can agree on the user's behalf.
- Agents no longer carry a field that Codex reported as unknown at every sync.

## 2.0.8 - 2026-12-26

### Added

- `machine-builder` learns from a third machine, a 6 m biped taken from one drawing to walk, run and boarding clips in Godot:
  - `references/game-mesh.md`: unwrap, reduced LODs with a measured error, collision bodies and a numeric check of the
    export. An export may join the parts into one skinned mesh when the game needs no loose parts.
  - A walker walks a rough trial cycle on the blockout, before details, and the root bone stands upright from the start.
  - Crew access, internal bays and similar realism are offered once at the concept gate. They are not required.
- `validate.py`: `clips` in the spec checks the frames of stored actions for collisions.

### Changed

- `validate.py` also fails when parts on directly connected bones touch in a pose and not at rest, and when a limit, IK or
  driver keeps a posed bone from its pose. Units that passed before can fail: fix the joint, or list an intended contact in
  `allowed_contacts`. Pairs that touch at rest are listed in the report as `joint_contacts_at_rest`.

### Fixed

- `validate.py` measured parts hidden in the viewport at their old position. It shows them first, and reports parts in
  hidden collections as a failure.
- `validate.py` no longer deletes the spec when `--out` names the same file, also through a link or another letter case.
- `validate.py` rejects a test pose named `rest`: it replaced the real rest pose that the joint check compares with.

## 2.0.7 - 2026-12-26

### Added

- `free-sounds`: finds and downloads free recorded sounds from Pixabay, Freesound, OpenGameArt, Kenney and archive.org.
- `free-3d-assets`: finds and downloads free PBR textures, HDRI skies, models and rigged people from Poly Haven,
  ambientCG and Microsoft Rocketbox.
- `free-animations`: chooses between KayKit, Quaternius, Mixamo, Rocketbox and open motion capture, downloads clips and
  lists the animations and bones of a glTF file.
- All three keep source, author, licence and checksum of every file, refuse licences that forbid use in a product, and write
  `CREDITS.md`.

## 2.0.6 - 2026-12-24

### Added

- `compare-page`: builds a local HTML page that compares 3D models (GLB), images or videos side by side and with a
  before/after slider, with measured facts and a verdict. Buttons are in English or Russian.

### Changed

- `game-dev`: `game-dev-setup` suggests `compare-page` when `policies.preview` is `web-page`, and the rule it writes to
  `AGENTS.md` covers sliders, measured numbers and removing leftovers after approval.

## 2.0.5 - 2026-12-21

### Added

- `realistic-reference-blender` is available as a standalone skill for 3D modeling from references,
  texture baking and mesh optimization, rigging, and animation in Blender. It ships helpers for matching
  camera landmarks, auditing geometry and animation, and solving two-link IK and planted travel cycles.

## 2.0.4 - 2026-12-21

### Added

- `soft-dev`: the agent `soft-dev-executor` carries out a list of mechanical edits on a smaller model (Sonnet in Claude
  Code, `gpt-6.2-sol` in Codex).
- `soft-delegation`: a threshold for a hand-off (about 8 of the lead's own steps), a brief template and
  [cost notes](collection/skills/soft-delegation/references/cost.md).

### Changed

- `soft-dev-worker` runs on a smaller model instead of the session's.
- `soft-delegation`: the launcher is now mainly for independent reviews; its details moved to `references/launcher.md`.
- An agent whose `codex` block names a model or an effort no longer causes a warning about the Claude field it replaces.

### Upgrade

After `agentkit sync`, projects that turned automatic delegation on repeat the
[setup](collection/bundles/soft-dev/README.md#install) with the same providers to get the new instruction.

## 2.0.3 - 2026-12-20

### Added

- `soft-dev` for Codex and Claude Code, with a previewable one-time setup, reversible instructions,
  read-only worker and reviewer, and a restricted Claude CLI launcher. It defaults to Opus 5.5 at
  medium effort, with up to three independent tasks, timeouts and usage reporting.
  It also installs the general skills `test-writer`, `test-review` and `review-code`.
- Bundles can include flat capabilities by name in `bundle.json`; the items stay adoptable alone.
- Five opt-in ElevenLabs groups covering shared CLI usage, voiceover, audio, transcription and dubbing.
  The `video-voiceover` helper plans requests and imports existing timed audio as separate takes offline.
- A maintainer preview for refreshing the 14 curated resources from `elevenlabs generate-skills`.
  The handwritten voiceover workflow stays separate.

Use `agentkit sync soft-dev` followed by the [one-time setup](collection/bundles/soft-dev/README.md).
For video narration, use `agentkit sync elevenlabs-core elevenlabs-voiceover`.
Existing sync sets remain unchanged until the user adds an item.

## 2.0.2 - 2026-12-19

### Added

- `game-dev`: `code_size.py` checks source files in `check.py`: 400 lines warn and 600 fail, 140 columns also inside shader
  and HTML strings, comments of 2 lines in code and 5 in a description, suppressions only with a reason. Limits are in
  `game-dev.json` `code`. `--staged` is for a pre-commit hook. `--baseline` records the problems of an existing project, which may then only shrink.
- `game-dev`: `commands.lint` runs in `check.py`; a Three.js project without it fails.
- `game-dev-setup`: the audit reports a missing linter or formatter and the files over the limits; `install.py --lint-command`.
- `game-code`: rules for the hot path, with the Three.js traps (shader programs lost with their last material, effects
  created per shot, levels all built at startup).

### Changed

- Code reviews (`game-dev` prompt, `review-code`) read large changed files as a whole and look at objects created in hot paths.

### Upgrade

After `agentkit sync game-dev`, replace three runtime files (in a Codex-only project the skill is under `.agents/skills/`). Add
`--dry-run` first if the project adapted them; `--engine` must be given, but an existing `game-dev.json` is not rewritten:

```bash
python3 .claude/skills/game-dev-setup/scripts/install.py --project . --engine threejs --force-file tools/game-dev/check.py --force-file tools/game-dev/gamedev_config.py --force-file tools/game-dev/prompts/code_review.md
```

Then set `commands.lint`, format the project, and record a baseline if old files are over the limits.

## 2.0.1 - 2026-12-17

### Changed

- `roadmap`: tasks with subtasks fold and unfold at every level of the chain (a keyboard-accessible
  button per row, Alt+click for the whole chain below, Fold all / Unfold all in the header; turning
  "fold finished" back on folds finished chains again).
- `roadmap`: a click on a task (title, row or bar) opens its card in a modal: status, type, priority,
  dates, author, tags, parent and links (blocks, blocked by, relates, rework; they open the linked card),
  description, DoR, DoD, subtasks with statuses and the history. A plan block's card stays beside the
  chart it filters. Focus returns to the task's row when the card closes.
- `roadmap.py` puts `dor`, `dod` and `author` in every row (output contract schema 1, new row keys) and
  its reader for machines without PyYAML handles folded lines, indented dashes, empty `[]` lists,
  block scalars and ` #` comments as PyYAML does, so a page no longer depends on PyYAML being installed. Item ids, statuses and tags are escaped everywhere in the page.
- The template changes its id: rebuild each project's page after `agentkit sync roadmap`.

## 2.0.0 - 2026-12-16

The skills were revised for current models (Claude 5, GPT-6, Gemini 4). They now hold facts, decisions, thresholds
and known failures, and leave out working habits those models have anyway.

### Migration

`agentkit sync` stops in a project whose `.agentkit-lock.json` names an item that no longer exists. Run this once per
project; a name the project does not have only prints a warning:

```bash
agentkit sync --remove explain-code,implement-feature,refactor-code,task-discovery,task-validation,business-analyst,task-complete,memory-management,meta-tags-optimizer,schema-markup-generator,frontend-impeccable-polish,session-retro
```

- `session-retro`: if its Stop hook is registered, first run `install_hooks.py --remove` of the old copy, or after the
  migration `agentkit sync self-reflection` and then its `install_hooks.py`, which replaces the old entry (add `--shared` if the hook was installed that way).
- `qa-automation`: add `agentkit sync test-writer playwright-cli` (or `adopt` each); the bundle no longer has its own copies.
  If you adopted the bundle's pipelines, refresh them with `agentkit adopt qa-automation --force`; it overwrites local edits in the bundle.
- Copies made with `agentkit adopt` are in no lock file; delete the folders of the removed skills by hand, also
  `qa-test-writer`, `qa-playwright-cli` and the `retro-analyst` agent.
- A locally modified copy of a removed skill is kept by `sync` unless `--force` is given.

### Removed

- `explain-code`, `implement-feature`, `refactor-code`, `task-discovery`, `task-validation`, `business-analyst`,
  `task-complete` and `memory-management`: current models do this without a skill.
- `meta-tags-optimizer` and `schema-markup-generator` (the latter also advised comments inside JSON-LD, which is invalid).

### Changed

- **Merged:** `qa-playwright-cli` into `playwright-cli`, `qa-test-writer` into `test-writer` (red phase or coverage),
  `frontend-impeccable-polish` into `frontend-impeccable-design`, and the `session-retro` bundle with its
  `retro-analyst` agent into `self-reflection` as a quick retro of one session, with the same digest script and Stop hook.
- **Every `SKILL.md` is at most 8192 bytes.** Nine larger skills keep the procedure and the rules in `SKILL.md` and have the detail in
  `references/`: `machine-builder`, `concept-scene-builder`, `concept-asset-builder`, `art-direction-pass`, `self-reflection`,
  `sfx-creator`, `astro-preview`, `blender-reference-model` and `blender-mocap-retarget`.
- `frontend-impeccable-design` is rewritten: the list of default looks is up to date, and most absolute bans became choices that need a reason.
- Shorter: `review-code`, `test-writer`, `test-review`, `qa-test-debugger`, `work-with-git`, `documentation-maintenance`, `frontend-audit`,
  `prepare-release-notes`, `pencil-design`, `playwright-cli`, `kit-adopt` and the three `sdd-*` skills. Confirmation is asked for
  destructive, irreversible or outward actions, not for ordinary errors.
- The `Skill: <name> - output below` header stays only where a pipeline or manager waits for it.
- `game-dev`: an independent code review depends on risk instead of following every non-trivial change; smaller tasks than one per
  feature are created when the user wants them; `policies.test_range` in `game-dev.json` (`required`, `optional`, `none`; default
  `optional`) replaces the mandatory test range. Set `required` to keep the former rule.

### Added

- `game-performance` (`game-dev` bundle): frame budget for the target devices, measuring in Godot and Three.js, finding the cost,
  usual fixes.
- `game-playtest` (`game-dev` bundle): playing the build as an evaluator with evidence, and short playtests for the user.
- `scripts/snapshot.sh` in `machine-builder`, `concept-scene-builder` and `art-direction-pass`: records and restores working-tree states
  without commits. It replaces the shell function the three skills carried in their text.

### Fixed

- `machine-builder`: the `description` was not valid YAML for strict parsers.

### Internal

- `test/skill-format.test.js` checks the size, frontmatter, name and links of every skill.

## 1.8.10 - 2026-12-16

### Added

- `handoff`: saves the state of a session as a short document for the next one, from an English template
  (goal, state, decisions, rejected approaches, next steps, verification, open questions), and ends with a
  prompt to paste into the new session. `scripts/handoff.py` names the file
  `docs/handoffs/<model>_<YYYY-MM-DD>_<HH-MM-SS>.md` and keeps the five newest handoffs (`--keep` changes it);
  files with other names are never deleted.

## 1.8.8 - 2026-12-10

### Changed

- `self-reflection` reads Claude Code and agy (Antigravity CLI) sessions as well as Codex ones.
  - One batch covers all three providers by default; `--provider` narrows it and
    `--logs provider=<directory>` sets explicit roots (a bare directory is still a Codex root).
  - Claude Code: main transcripts and subagent transcripts are their own sessions, found by the
    recorded working directory; a message split over several records is charged once, with the largest
    usage seen; subagent transcripts copied into a fork are their own `<agentId>@<fork>` sessions; API
    request copies, injected attachments, thinking blocks and records Claude Code wrote again are left
    out; history copied into a fork and compaction summaries are marked as inherited context.
  - agy: transcripts from `brain/<id>/.system_generated/logs/transcript_full.jsonl`; workspace,
    parent and agent name come from `conversation_summaries.db`, opened read only; tool results are
    paired with the calls of the latest planner step by order; conversations without a transcript are
    reported as coverage gaps.
  - Session IDs become `provider:id`. A state written by the Codex-only helper is migrated on first use
    and keeps its reviewed positions; the migration is one-way (1.8.7 cannot read a migrated state), and
    a batch prepared by the old helper must be prepared again. The first run after the upgrade also
    selects all retained Claude Code and agy history; `--provider codex` keeps the earlier scope.
  - Token metrics are normalised (input without cache, cache read, cache write, output, reasoning) and
    reported per provider, never summed across providers; the report page shows a column pair per
    provider and the provider of each reviewed range. Earlier reports still render.
  - A changed reviewed prefix still stops `prepare`; the message names the provider and, for agy,
    conversation compaction as the likely cause.
  - `evidence` pages end at record boundaries and hold at most `--limit` items unless one record alone
    has more; an agy page rebuilds its call pairing from the latest planner step, not the whole file.
  - Evidence items have the same fields for every provider. `coverage.providers` records which
    providers a batch selected.
  - New `scripts/providers.py`, `references/providers.md` and `tests/test_providers.py`.

## 1.8.7 - 2026-12-02

### Changed

- `machine-builder` learns from a second machine, built on an image-to-3D mesh the user had approved as
  the form reference. Rebuilding its shell "after the mesh" drifted from the form in steps a blind
  reviewer never named, and the user rejected it; taking the pieces as they are was accepted at once.
  - Generated-mesh route: approved pieces enter the model as the generator made them. By default the
    script only scales, sorts into rigid parts, cuts at joints and zone borders, removes what is hidden
    inside neighbours and caps open edges. Mirroring halves, smoothing, reducing triangles, cutting
    seams and rebuilding a zone need the user's word for that zone, asked on a "mesh | model" sheet.
  - New `scripts/mesh_fidelity.py` (a library for Blender's Python) reports per zone how many source
    vertices are lost and cut and how far the model is from the source surface; `require()` stops the
    build on any lost vertex.
  - `solids+generated_mesh`: solids build the joints named in the agreement and what the user rejected.
    Body checks are not run on kept pieces; those nodes are recorded as check debt. Where the halves of
    the mesh differ, a joint is measured and built per side.
  - Kept pieces get no cut seams: their relief is read from edge highlights, baked as the distance to
    the convex edges of each face and drawn by the engine material.
  - A triangle budget exceeded by kept pieces is reported with options, not decimated; unattended runs
    leave such failures open and name them.
  - Review loop: the reviewer receives frames of the source mesh and the fidelity line; two consecutive
    rejections of one zone or node by the user stop the builder until another approach is agreed.
  - New `references/generated-mesh.md`; `references/field-lessons.md` records the run.

## 1.8.6 - 2026-12-01

### Changed

- `machine-builder` learns from a light scout walker built node by node as exact solids, and from five
  builders that then worked from its brief alone:
  - New `concept_gate` argument: the user approves the concept before anything is built. New `geometry`
    argument with the routes `kit`, `blueprint` (part outlines traced from an orthographic sheet),
    `generated_mesh` (an approved image-to-3D mesh as the form reference, cleaned by script) and `solids`
    (also `solids+blueprint`, `solids+generated_mesh`).
  - Solids route (`references/solids.md`): joints, links and shells are built with build123d, which is
    installed separately and only for this route. New `scripts/solidkit.py` checks that every part is one
    closed body, that neighbours touch without overlap or gap, and that a joint moves through its whole
    range without the bodies meeting, then exports the meshes and interface points for the Blender
    assembly. New `scripts/section.py` draws a section of the exported meshes, which shows a seam closed
    by a zero-thickness skin that a body check passes.
  - Unit brief (`references/brief.md`): one file per unit that a builder and a reviewer work from, with
    the list of intentional differences from the reference.
  - Panel lines are part joints: a shell is laid out into separately made parts first, and seams follow
    from their boundaries.
  - The review loop sends frames at three detail levels with one view per file, lets the reviewer answer
    "not visible" and name the frame it needs, and stops when one remark has survived three passes.
  - Canon and variants: a variant is built next to the canon and never overwrites it.
  - `references/field-lessons.md` records what the runs showed and what changed after them.

## 1.8.5 - 2026-11-29

### Fixed

- `game-dev`: `delegate.py` starts the Codex and Claude CLIs on Windows, where npm installs them as `.cmd`
  shims; it runs the shim's Node or native target directly, never through `cmd.exe`. Image and review
  dry runs work without the CLI installed, and a timeout names the CLI rather than its interpreter.
- `game-dev`: `instruction_size.py` skips skills and agents that `agentkit sync` manages (listed in
  `.agentkit-lock.json` in the project root or above it, up to the git root) and reports how many it
  skipped, so a project's `check.py` no longer fails on companion copies it cannot edit.

### Changed

- `astro-preview` keeps its description within 400 characters and moves the wiki update details into
  `references/update.md`; a package test keeps `game-dev` and its always-offered companions within the
  bundle's instruction limits.

## 1.8.4 - 2026-11-29

### Added

- `game-dev` bundle: a starter setup for AI-assisted game development, installed in one pass.
  - `game-dev-setup` audits a game project (engine, AI instructions and their size, Taskpilot shape,
    roadmap, Astro Preview, data, tests, assets, CLIs, hard-coded model names), proposes a table of
    add / fix / remove / keep, and after approval writes a short AGENTS.md section, `game-dev.json` and
    the `tools/game-dev/` runtime; re-running it reviews drift and adapted files.
  - Runtime: `check.py` (one "done means checked" command), `delegate.py` (Codex image generation and
    cross-agent code and visual reviews with models from `game-dev.json`; prompt on stdin, MCP servers
    off for reviews, ephemeral, timeout), `balance.py` (JSON schema subset check, XLSX-to-JSON import with
    drift detection), `pyramid.py` (Godot and Three.js test-level presets), `instruction_size.py`.
  - Task skills `game-planning` (phases, tracker granularity, roadmap), `game-code` (domain modules,
    simulation apart from presentation, numbers in data, Godot 4 and Three.js profiles), `game-testing`
    (pyramid, affected-only runs, test range) and `game-delegation`, plus the agents
    `game-code-reviewer`, `game-visual-reviewer` and `game-image-generator`.
  - `RECOMMENDS.md` lists the companions setup offers on a matching signal.
- `sfx-creator`: game sound effects with a local sfx-factory (library search, Stable Audio generation,
  cleaning, loops, layering, listening-board feedback, licensed export). The factory location comes
  from `SFX_FACTORY` or `paths.sfx_factory` in `game-dev.json`; the skill asks when neither is set.
- `mixamo`: rig humanoid models and download animations through Mixamo's web API with the user's own
  token (`--token-file`, `MIXAMO_TOKEN`, `MIXAMO_TOKEN_FILE` or `~/.config/mixamo/token`). The token is
  never printed, is redacted from output and is only sent to mixamo.com; network-free script tests.

### Changed

- `astro-preview` adds project portal upkeep: the `.astro/portal.json` manifest, `docs/wiki` pages,
  wiki updates from recent commits, post-commit/post-merge hook install and removal, enable/disable,
  and sound and run-command declarations, alongside the existing asset preview workflow. The Astro
  Preview checkout is set with `ASTRO_PREVIEW_DIR` or `--astro-dir`.
- The recommended-companions convention accepts `bundle` as a companion kind.

## 1.8.3 - 2026-11-27

### Changed

- `concept-asset-builder` learns from its first building (a two-storey shop, reviewer 6.99 → 7.92):
  - `wear_stats.py` measures wear that is darker than the surface (chip `mode: "dark"`, peeling plaster over
    a darker layer) against a high-percentile wall reference in a wide window, and drops per-view
    `exclude_rects` (shop glazing, signs) from every measurement.
  - New `overlay_masks.py` draws the chip, rust and grime masks over the concept or a render in one command.
  - `codex_review.sh` attaches the builder's extra renders (`out/<pipeline>/extra_*.png`: interior cutaways,
    sections, close-ups) so parts the five views cannot show are reviewed too.
  - The Blender, Three.js and Godot studios fit the object on both image axes, so wide objects stay in frame.
  - `measure_silhouette.py` reports positions in object coordinates per view (the back mirrors x, the
    sides report z).
  - SKILL.md adds a `constraints` block for the owner's hard numbers, a check of generated sheets for
    stamped wear patterns, a section on large and composite objects (plans, extras, instancing, expected
    time and scores) and the saturation caveat of coverage measurements; field lessons and the builder
    brief template follow.

## 1.8.2 - 2026-11-26

### Added

- Added the standalone `concept-asset-builder` skill: builds one game object from its concept sheet to
  concept fidelity in Blender and/or Three.js, in the shared style of its scene. A spec measured from the
  concept's pixels (`measure_silhouette.py`), a numeric wear description per zone, part and side backed by
  calibrated, scale-normalised wear measurements (`wear_stats.py`), builder agents in a frozen shared studio,
  and an independent reviewer of another model (`codex_review.sh`, Codex CLI, with a subagent fallback)
  that scores a weighted rubric, sees its previous review and the builder's decisions log. An owner
  checkpoint on the scene's pilot object feeds a scene style file used by every later object. Ships
  `init_workspace.sh`, Blender/Three.js/Godot studio templates, baked GLB export with per-part baking,
  texture generation (`gen_texture.sh`), templates (builder brief, rubric, zones, wear description, scene
  style), the shared wear language, field lessons from real runs and example wear implementations, with
  model-free tests that skip without Pillow, numpy or scipy.

### Changed

- `concept-scene-builder` gains the object conveyor: a `build: asset` kit type built with
  `concept-asset-builder`, recursive decomposition of large objects into parts with an `assembly` block,
  a pilot object approved by the owner whose remarks become the scene style file, the remaining objects
  in parallel, and assembly plus the look pass only after the objects pass their reviews.

## 1.8.1 - 2026-11-16

### Added

- Added the standalone `art-direction-pass` skill: an iterative art direction pass that brings an
  existing game's visuals closer to its concept art (deterministic preset captures, per-category
  direction documents, a gap report, one-group-at-a-time iterations kept or reverted on a blind A/B
  reviewer's verdict) and codifies the result as a graphics profile, material presets and asset
  checklists. Ships a Godot 4 capture autoload and preset template, `compare.py` (comparison sheets,
  per-preset blind pairs whose mapping is never written inside the reviewer's folder) and
  `metrics.py` (luminance, saturation, palette), with model-free tests that skip without Pillow and
  numpy. The capture autoload records GPU and CPU render time per preset with vsync off.
- Added the standalone `concept-scene-builder` skill: rebuilds a concept image as a game environment
  (terrain, water, roads, vegetation, buildings, lighting; no units) from a parametric, data-driven
  asset kit and layout JSON for grid or free-form scenes, with a golden scene as the comparison
  fixture, a per-asset defect pass and field lessons from real runs. Ships `grid_overlay.py`
  (homography grid or metre measurement grid over the concept), `crop.py` and `blend.py` with
  model-free tests; works alongside `art-direction-pass` and falls back without it.
- Added the standalone `machine-builder` skill: spec-driven, rigged hard-surface machines (walkers,
  tracked, wheeled, hover, rotorcraft, fixed-wing, static) generated by Blender kit scripts, with an
  example spec and `validate.py`, which checks per-pose part collisions, support margin, budgets,
  islands and sockets (with base poses for sweeps, translations such as suspension travel and
  per-pose ground checks) and exits non-zero on any failure or error, never leaving a stale passing
  report (covered by a Blender test that runs when Blender is available).

### Changed

- Version parts are now named `release.major.minor`, effective from 1.8.1: `minor` (last digit) for
  fixes and backward-compatible collection content such as new skills, `major` for new or changed
  consumer-facing CLI commands and adoption workflows, `release` for breaking changes; the highest
  bump in a release wins.

## 1.8.0 - 2026-11-04

### Added

- Added the standalone `roadmap` skill: one self-contained Gantt page per project, built from the
  TaskPilot items, the git history of those files and of commits naming item ids, and an optional plan
  file (phases, estimates, milestones). `scripts/roadmap.py` provides `init`, `build`, `check` and
  `path` (standard library only, deterministic output); every project uses the same `en`/`ru`
  template, stamped into the page as `<meta name="roadmap-template">` with the data as JSON, so a
  consumer can read it and `check --template-from` detects template drift. Includes a post-commit
  hook, the format reference and model-free tests.

## 1.7.0 - 2026-10-21

### Added

- Added the standalone `kimodo-motion` skill: local NVIDIA Kimodo text-to-motion through kimodo.cpp
  with a shipped key-pose patch (`kmd-generate --constraints` reading upstream's `fullbody`,
  `end-effector` and hand/foot constraints), start/end key poses held over several frames with hand
  and foot orientation, key-pose error gates, offset easing of the model's residual, frame sheets
  with per-frame junction strips, and Blender scripts for rig pose -> key pose and rig retargeting
  with a direction gate. Includes model-free tests and a Blender round trip.
- Added the standalone `self-reflection` skill with incremental Codex session review,
  persistent checkpoints, evidence-backed recommendations and an offline HTML history.
  Includes Python helpers/tests, JSON and HTML templates, and a Claude Code exporter that
  works from CLI-installed copies. Both Claude and Codex installations read Codex JSONL;
  native Claude transcript parsing is not included.
- Added the standalone `astro-preview` skill for local browser previews of project images,
  audio, models and animation. It covers a consumer-configured checkout, idempotent project
  roots, stable links/CLI open, linked animation inspection, HTML/Vite profiles, audio A/B RMS,
  pixel differences, real browser verification and explicit runtime/write boundaries.

## 1.6.0 - 2026-10-10

### Added

- Added a low-poly geometry policy, parametric organic-form guidance, generated/imported
  mesh provenance and licence checks, and hash manifests for frozen deliveries.
- `mesh_report.py --organic` persists component and self-overlap counts and gates mesh
  health, single-component geometry and zero self-overlap. Explicit `--strict --pairs A:B,C:D`
  checks world-space surface intersections. Legacy `--strict` remains compatible.

### Changed

- `blender-3d` skills carry practices learned in a consumer game project: a measured spec
  sized to the task (dimensions, colours per region, feature checklist, tolerances) before
  every asset, judged in the required views; measurement on the original through a matched
  camera; organic forms use component and self-overlap gates instead of mask tracing;
  builders use `--set` overrides instead of source rewrites; generated or imported meshes
  receive orientation checks.
- Retargeting reviews characters animated, including extreme poses and head, neck, shoulder,
  hip and inner-thigh close-ups, measures rigid-layer drift against a contract tolerance, and
  adds pitfalls for narrowed checks, bone rolls, shearing transition triangles, garment liners
  and held-prop reach.
- The visual reviewer describes the candidate before comparing, reports overshoot, and returns
  `unverified` when motion is in scope but only static renders were supplied. Live preview
  rounds shown to the user take the same review gate as a delivery under the chosen profile.

## 1.5.0 - 2026-10-01

### Added

- Added `agentkit update` to install `agent-manifesto-kit@latest` globally through npm,
  with streamed output, strict argument validation and propagated installation failures.
  Project capabilities continue to refresh through `agentkit sync`.

- Expanded `blender-3d` with a `blender-asset` entry skill and nested Quick, Standard and
  Production workflows. The full bundle syncs into Claude and Codex with no CLI changes.
- Added compact artifact/evidence handoffs, bounded repair reservations and per-phase usage
  records that distinguish unknown metrics from measured zero and identify parent/child calls.
- Added task-defined strict motion thresholds with coverage reporting, exact exported clip-set
  validation and optional mesh, skin and rig requirements.

### Changed

- Reference matching uses task-specific tolerances and identity checks instead of a universal
  silhouette score. Review effort and required views follow the chosen profile and changed scope.
- Retargeting chooses root displacement explicitly and applies pose offsets only to observed
  defects. Required missing evidence blocks acceptance; independent review is required for
  Production. Consumer projects retain machine paths, model choices and budgets.

### Fixed

- Package-content tests omit lifecycle scripts from their temporary manifests so npm 10
  cannot run Git hook setup outside a repository during `npm pack --dry-run`.
- Loop-seam checks sample fractional action endpoints precisely instead of rounding both to
  the same whole frame and potentially hiding a rotation discontinuity.

## 1.4.0 - 2026-10-01

### Added

- Added the public `session-retro` bundle: a digest-preparation skill and a read-only
  `retro-analyst` agent that reviews a finished Claude Code or Codex session and proposes at most
  five evidence-backed improvements (new or fixed scripts, skill pitfalls, project facts,
  removals). Approved changes use the consumer project's normal workflow. Its scripts summarize both tools' session logs
  (`session_digest.py`), provide one Stop hook for both tools that never blocks and nudges once
  per session when failure, repetition, inline-script, file-churn or correction thresholds are
  crossed (`retro_hook.py`), and register that hook in personal `.claude/settings.local.json`
  (or shared `.claude/settings.json` with `--shared`) and `.codex/hooks.json` (`install_hooks.py`).

### Changed

- Python bytecode caches are ignored so they cannot enter the repository or the package.

### Fixed

- `adopt` accepts `--provider=codex` as well as `--provider codex`. Missing option values,
  unknown adoption options and extra positional arguments fail before files are copied,
  instead of silently selecting the default Claude layout.
- Retro hook state stores derived pending-tool metadata without raw commands or request text,
  and resets counters when a transcript is truncated or replaced by a different path.
- Hook installation preserves unrelated scripts named `retro_hook.py` and rejects provider
  overrides among threshold flags. Digest detail is capped while signal totals remain exact.

## 1.3.0 - 2026-09-30

### Added

- Added `agentkit ingest <path>` to import a skill folder, a Claude agent `.md`, or a Codex
  agent `.toml` into `collection/` (flat or `--bundle <name>`) in canonical form. Codex agents
  become Markdown agents with a read-only `tools:` list for read-only sandboxes and a `codex:`
  block for other settings.
- Added `agentkit sync` to keep hard copies of skills and agents in a project's native Claude
  (`.claude/skills`, `.claude/agents`) and Codex (`.agents/skills`, `.codex/agents/*.toml`)
  locations, tracked by `.agentkit-lock.json`: owned files update in place, local edits and
  unowned files are kept unless `--force`, dropped items and providers are removed, and
  `--dry-run` previews changes.
- Added the public `blender-3d` bundle: `blender-reference-model` and `blender-mocap-retarget`
  skills with tested Blender and image scripts, and a read-only `visual-reviewer` agent.

### Changed

- Boolean CLI flags (`--force`, `--replace`, `--dry-run`) no longer consume a following
  positional argument.
- A read-only Claude tool list is reported as translated to Codex `sandbox_mode` rather than
  dropped.
- The `kit-adopt` bundle names `AGENTS.md` (or the tool's equivalent root contract) as the
  instruction entrypoint instead of listing a Claude-specific file.

## 1.2.1 - 2026-09-30

### Fixed

- Fixed Codex adoption so Codex can discover adopted capabilities: skills are now written to
  `.agents/skills/<name>/` instead of `.codex/skills/`, and agents are rendered as native Codex
  TOML (`.codex/agents/<name>.toml` with `name`, `description`, `developer_instructions`)
  instead of Markdown. Read-only Claude tool lists map to `sandbox_mode = "read-only"`; an
  optional `codex:` frontmatter block supplies other Codex settings; other Claude-only keys are
  dropped with a warning. `.claude/skills/` and `.claude/agents/*.md` references are rewritten
  to the matching Codex locations.

## 1.2.0 - 2026-07-13

### Added

- Added exact lowercase `agentkit list skills`, `agentkit list agents`, and
  `agentkit list bundles` views while preserving the default full catalog.
- Added explicit validation for unsupported selectors, extra arguments, and unknown list
  options, plus stable empty-result behavior.

## 1.1.2 - 2026-07-10

### Fixed

- Fixed the release workflow by pinning the npm CLI upgrade to npm 11, preventing npm 12's newer Node engine requirement from breaking releases on the workflow's pinned Node version.

## 1.1.1 - 2026-07-10

### Fixed

- Fixed `agentkit adopt --cli` so copied capabilities are actually adapted in target projects: Codex now runs with a writable sandbox and no approval prompts (`--sandbox workspace-write --ask-for-approval never`) instead of inheriting a read-only, proposal-only sandbox; the adaptation prompt now uses explicit approval/action language so it is treated as an actionable task rather than context; Claude Code now receives the prompt over stdin instead of argv so large prompts no longer risk hitting OS argument-length limits; copied bundle extras (e.g. SDD templates) are now included in the adaptation file list.

## 1.1.0 - 2026-07-07

### Added

- Added the `qa-automation` bundle with QA test creation, test debugging, Playwright CLI, exploration, review, and verification capabilities.

### Changed

- Updated project documentation for the released post-1.0 workflow and ongoing feature development.
- Updated the release workflow to publish the exact version declared in `package.json` with npm trusted publishing through GitHub Actions OIDC.
- Added npm duplicate-version checks and GitHub release creation for the matching `v<version>` tag.
- Removed semantic-release from release automation so protected `main` is not updated outside pull requests.

## 1.0.0 - 2026-06-20

### Added

- Published the initial stable `agent-manifesto-kit` package to npm.
