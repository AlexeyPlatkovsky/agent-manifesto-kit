# Agent Manifesto Kit

Agent Manifesto Kit is a curated library of reusable AI instruction capabilities for
real projects. It packages skills, agents, pipelines, conventions, and bundles that can
be adopted into Claude, Codex, or provider-neutral `.ai/` project layouts.

The included `agentkit` CLI lets you discover the catalog, copy selected capabilities
into a project, and optionally ask your preferred AI CLI to adapt the adopted files to
local naming, paths, and project conventions.

## Install

Install globally:

```bash
npm install -g agent-manifesto-kit
agentkit --version
```

Or run directly with `npx`:

```bash
npx agent-manifesto-kit list
```

## Update

Update the global CLI and its bundled catalog to the latest published npm version:

```bash
agentkit update
agentkit --version
```

The command runs `npm install --global agent-manifesto-kit@latest`, using your active npm
configuration and installation prefix. It takes no arguments, streams npm output and returns
nonzero if npm cannot start, fails or is interrupted. npm must be on `PATH`, with network
access and permission to write its global installation directory.

`update` always targets the global npm installation, including when invoked from a source
checkout or through `npx`. To use the latest version without a global installation, run
`npx agent-manifesto-kit@latest <command>`. Versions without `update` can use the npm install
command above. See [npm install](https://docs.npmjs.com/cli/v11/commands/npm-install/).

Refresh previously synced project capabilities separately, from each project:

```bash
agentkit sync
```

### Upgrade to 3.0.0

Run `agentkit sync` in each project. It reads the former names in `.agentkit-lock.json`, installs the skills under their
current names, removes the unmodified old copies and says what it did. A skill you edited stays under its old name, and
the report tells you where to move your changes.

| Former name | Current name |
| --- | --- |
| `machine-builder` | `blender-machine` |
| `concept-asset-builder` | `blender-hero-prop` |
| `realistic-reference-blender` | `blender-realistic-model` |
| `blender-reference-model` | `blender-model-from-sheet` |

`agentkit sync --provider claude` no longer deletes the files synced for Codex, and the other way round. To stop syncing
to a provider, use `--drop-provider codex`. Copies made with `agentkit adopt` are in no lock file: delete the old folders
by hand. Names that left in 2.0.0 (`refactor-code`, `task-discovery`, `session-retro` and others) are handled in the
same run; `agentkit list <old name>` shows what a name is called now.

## Quick Start

List available capabilities:

```bash
agentkit list
```

Show one catalog view:

```bash
agentkit list skills
agentkit list agents
agentkit list bundles
```

Adopt the Spec-Driven Development bundle for Claude:

```bash
agentkit adopt sdd --provider claude
```

Adopt the QA Automation bundle, which includes the general skills `test-writer` and `playwright-cli`:

```bash
agentkit adopt qa-automation --provider claude
```

Keep skills and agents synced into both Claude and Codex locations of a project:

```bash
agentkit sync blender-3d brainstorm --provider claude,codex
```

### Bundles for a kind of work

Every skill lives once in the shared pool, `collection/skills/`. A bundle is a list of skills for a kind of work, and the
same skill can be in several bundles. Install one or all of them: shared skills are installed once, and removing a bundle
keeps what another one still lists.

| Work | Install | What you get |
| --- | --- | --- |
| 3D in Blender | `agentkit sync blender-3d` | [Models](collection/bundles/blender-3d/README.md) from a sheet, from photos, hero props, machines, voxel characters; retargeting, scenes, review |
| Film in Blender | `agentkit sync blender-film` | [Story, storyboard, camera, animatic, edit](collection/bundles/blender-film/README.md), and the model, motion, sound and music skills it hands work to |
| Assets | `agentkit sync assets` | [Where to get](collection/bundles/assets/README.md) sounds, music, models, PBR textures, skies and animation clips |

Everything that depends on Blender starts with `blender-`. `agentkit list skills` shows for each skill the bundles that
install it. For 3D start with `blender-asset`, which chooses the skill and the effort for the task.

Use the local Astro Preview application for project asset previews:

```bash
agentkit sync astro-preview --provider claude,codex
```

The [Astro Preview skill](collection/skills/astro-preview/SKILL.md) registers a project in the
portal (`.astro/portal.json`), keeps its wiki current from recent commits with an optional hook,
declares approved sound folders and the run command, and covers stable preview links, linked
model animations, image differences, audio A/B and local HTML/Vite profiles.
Supply the application's checkout once through
`ASTRO_PREVIEW_DIR` or project context. The skill reuses its local server and catalog;
Agentkit installs the instructions, while the application is installed separately.

Review new portions of Codex, Claude Code and agy session history with persistent checkpoints and an offline HTML report history:

```bash
agentkit sync self-reflection --provider claude,codex
```

The [Self Reflection skill](collection/skills/self-reflection/SKILL.md) includes Python helpers,
tests and report templates. It reviews instructions and delegation, carries open episodes and
recommendations between runs, and keeps logs and review state local. Requires Python 3.10+
on macOS/Linux. Either install target (Claude or Codex) can run it; one review reads Codex JSONL,
Claude Code transcripts (including subagents) and agy (Antigravity CLI) transcripts, with token
metrics kept per provider. Claude Code keeps transcripts only for `cleanupPeriodDays` (30 days by
default), and agy conversations without a transcript cannot be reviewed. The full review works through
project history incrementally and publishes a cumulative report with a date/time selector. The same skill
has a quick retro of one finished session from a compact digest, and an optional Stop hook for Claude Code
and Codex that suggests it after a session with many failures, repeated scripts or corrections:

```bash
python3 .claude/skills/self-reflection/scripts/install_hooks.py
```

The bundled Claude exporter also supports an explicitly chosen project or global install.

Generate humanoid clips locally with NVIDIA Kimodo, starting and ending in a rig's own poses:

```bash
agentkit sync kimodo-motion --provider claude,codex
```

The [Kimodo Motion skill](collection/skills/kimodo-motion/SKILL.md) ships a patch that adds key-pose
constraints (upstream Kimodo's constraints JSON) to the native kimodo.cpp build, Python helpers for
generation, key-pose error gates, frame sheets and residual easing, and Blender scripts that turn a
Mixamo-named rig's pose into a key pose and bake takes back onto the rig. kimodo.cpp, its models and
Blender are installed separately; `KIMODO_ROOT` and `BLENDER` point at them.

Give any project a roadmap page from its TaskPilot items and git history:

```bash
agentkit sync roadmap --provider claude,codex
```

The [Roadmap skill](collection/skills/roadmap/SKILL.md) installs `scripts/roadmap.py` (`init`, `build`,
`check`, `path`), one shared template (English and Russian), a post-commit hook and the format
reference. The generated page is self-contained and carries its template id and data, so tools such as
Astro Preview can list it, and `check --template-from` reports a project whose template drifted.

Compare variants of 3D models, images or videos on a local HTML page:

```bash
agentkit sync compare-page --provider claude,codex
```

The [Compare Page skill](collection/skills/compare-page/SKILL.md) builds the page from a short JSON spec:
cards side by side, a before/after slider, 3D models that turn together, videos in sync, a table of
measured facts (triangles, textures, sizes) and a verdict. It works offline; the viewer library is included.

Hand a session's work over to a new session without relying on context compaction:

```bash
agentkit sync handoff --provider claude,codex
```

The [Handoff skill](collection/skills/handoff/SKILL.md) writes a short document with the goal, state,
decisions, rejected approaches and next steps to `docs/handoffs/<model>_<date>_<time>.md`, and its
script keeps only the five newest ones.

Run an art direction pass on a game, bringing its look closer to the concept art:

```bash
agentkit sync art-direction-pass --provider claude,codex
```

The [Art Direction Pass skill](collection/skills/art-direction-pass/SKILL.md) audits the game against its
concepts, iterates on lighting, atmosphere and materials with deterministic captures and a blind A/B
reviewer, and codifies the result as per-category art guidelines, a graphics profile and material
presets. It ships a Godot 4 capture autoload, a camera preset template and Python tools for comparison
sheets, blind pairs and image metrics (Pillow and numpy).

Build a game environment from a concept image, and game-ready machines from a spec:

```bash
agentkit sync concept-scene-builder blender-machine --provider claude,codex
```

The [Concept Scene Builder skill](collection/skills/concept-scene-builder/SKILL.md) turns a concept into
a parametric asset kit, a layout JSON (hex, square or free-form in metres) and a data-built golden
scene, with grid-overlay, crop and blend tools (Pillow and numpy). The
[Blender Machine skill](collection/skills/blender-machine/SKILL.md) builds mechs and vehicles as rigid
parts on an armature from a spec and ships a Blender `validate.py` for collisions, support margin,
budgets and sockets in test poses, and for collisions over the frames of a clip. It starts each machine from a unit brief, and its optional exact-solids route
(build123d) ships `solidkit.py` for body, joint and range-of-motion checks and `section.py` for mesh
sections of seams. An approved image-to-3D mesh enters the model as its pieces are, and
`mesh_fidelity.py` measures that the form has stayed. Both share the `docs/art/` format with Art
Direction Pass; Blender, build123d and the game engine are installed separately.

Enable the [Soft Dev bundle](collection/bundles/soft-dev/README.md) in a trusted software project.
This installs the delegation skills, the native executor, worker and reviewer, and the skills `test-writer`,
`test-review` and `review-code`. The setup command previews the standing
instruction that Codex and Claude Code will read in future sessions.

```bash
agentkit sync soft-dev --provider claude,codex
node .agents/skills/soft-dev-setup/scripts/setup.mjs
```

After reviewing it, run `node .agents/skills/soft-dev-setup/scripts/setup.mjs --apply` once.
The instruction asks the lead to delegate separable work when useful and likely cheaper. Collected small edits
and bulk reading go to subagents on a smaller model: `gpt-6.2-sol` in Codex, Sonnet in Claude Code. The read-only
review launcher defaults to Claude CLI Opus 5.6 at medium effort and accepts up to three tasks at once.
Its runs send briefs and relevant project content to Anthropic and consume Claude quota. Savings depend
on the work and the user's plan. For a single provider, pass the same provider to sync and both setup
commands. Claude-only projects use the script under `.claude/skills/`. Preserve the provider choice
on updates. See the bundle for permission limits, optional development tools and removal.

Choose ElevenLabs skills per project. A video with narration can start with just two groups.

```bash
agentkit sync elevenlabs-core elevenlabs-voiceover --provider claude,codex --dry-run
agentkit sync elevenlabs-core elevenlabs-voiceover --provider claude,codex
```

| Group | Contents |
| --- | --- |
| [elevenlabs-core](collection/bundles/elevenlabs-core/README.md) | CLI conventions, existing voices, models and usage |
| [elevenlabs-voiceover](collection/bundles/elevenlabs-voiceover/README.md) | Speech, dialogue, pronunciation, alignment and the [video-voiceover workflow](collection/skills/video-voiceover/SKILL.md) |
| [elevenlabs-audio](collection/bundles/elevenlabs-audio/README.md) | Sound effects, music and voice isolation |
| [elevenlabs-transcription](collection/bundles/elevenlabs-transcription/README.md) | Transcription |
| [elevenlabs-dubbing](collection/bundles/elevenlabs-dubbing/README.md) | Dubbing and voice conversion |

The offline helper plans counts and estimates, imports a saved timestamped response into a new take
and flags outdated takes. The separate ElevenLabs CLI handles account access and generation.
Review rights, inputs and budget before sending content. Sync makes no speech or model requests.

Set up a game project for AI-assisted development in one pass:

```bash
agentkit sync game-dev --provider claude,codex
```

The [Game Dev bundle](collection/bundles/game-dev/README.md) starts with `game-dev-setup`: it audits
the project, proposes what to add, fix or remove, and after approval writes a short AGENTS.md
section, `game-dev.json` (engine, phase, a model per role, commit, preview and test-range policies) and a
`tools/game-dev/` runtime: one check command, a test-pyramid check, balance checks (JSON schemas or
XLSX imported to JSON), an instruction-size check, and Codex image generation plus cross-agent code
and visual reviews. Six task skills cover planning by phase with Taskpilot, code and data layout
with Godot 4 and Three.js profiles, testing, delegation, performance against a frame budget, and playtests. It offers companions such as
`roadmap`, `astro-preview`, `blender-3d`, `sfx-creator` and `mixamo` only when the project needs them.

Make game sounds, and rig humanoids through Mixamo:

```bash
agentkit sync sfx-creator mixamo --provider claude,codex
```

[sfx-creator](collection/skills/sfx-creator/SKILL.md) is written for the sfx-factory, a private tool of the kit's author,
found through `SFX_FACTORY` or `paths.sfx_factory` in `game-dev.json`. Without it the skill leads to Stable Audio 3 on your
computer. [mixamo](collection/skills/mixamo/SKILL.md) uses the user's
own token from `--token-file`, `MIXAMO_TOKEN`, `MIXAMO_TOKEN_FILE` or `~/.config/mixamo/token`.

Find and download free sounds, textures, skies, models, people and animation clips, with the licence of every file on record:

```bash
agentkit sync free-sounds free-3d-assets free-animations --provider claude,codex
```

[free-sounds](collection/skills/free-sounds/SKILL.md) covers Pixabay, Freesound, OpenGameArt, Kenney and
archive.org; [free-3d-assets](collection/skills/free-3d-assets/SKILL.md) covers Poly Haven, ambientCG and
Microsoft Rocketbox; [free-animations](collection/skills/free-animations/SKILL.md) covers KayKit, Quaternius,
Rocketbox and open motion capture, and points to `mixamo` for Mixamo. They need Python 3, no account and no key. Sounds are searched in a browser, because the
sites ask programs to stay out; files saved there are registered with author and licence. `check` compares the folder with its list and writes
`CREDITS.md`.

Build one object to concept fidelity, and run a scene as an object conveyor:

```bash
agentkit sync blender-hero-prop concept-scene-builder --provider claude,codex
```

The [Blender Hero Prop skill](collection/skills/blender-hero-prop/SKILL.md) takes one object
from its concept sheet to a Blender and/or Three.js asset: a spec measured from the concept's pixels, a
numeric wear description per part and side, builder agents with a frozen shared studio, and an
independent reviewer of another model (Codex CLI, with a subagent fallback) scoring a weighted rubric
with memory of its previous round. The owner's remarks on the scene's pilot object go into a scene style
file that travels with every later object; baked GLB export and Godot capture carry the asset to other
engines. Concept Scene Builder uses it for `asset` entries: decompose the scene (large objects into parts),
build and approve a pilot, then run the remaining objects in parallel before assembly and the look pass.
It ships a workspace initialiser, silhouette and wear measurement tools (Pillow, numpy, scipy), the
review and texture-generation scripts, Blender, Three.js and Godot studio templates, and example wear
implementations.

Adopt a single skill for Codex:

```bash
agentkit adopt brainstorm --provider codex
```

`--provider=codex` is equivalent. Bare `provider=codex`, missing option values and unknown
adoption options are rejected before any files are copied.

Adopt into a specific project directory:

```bash
agentkit adopt sdd --provider agnostic --dest /path/to/project
```

## What Is Included

Agent Manifesto Kit ships reusable instruction assets:

| Type | Purpose |
| --- | --- |
| Skills | Focused execution instructions for a specific recurring task |
| Agents | Specialized review or analysis roles for delegated judgment |
| Pipelines | Sequenced workflows that route multiple capabilities |
| Conventions | Shared standards for structure, naming, formatting, or portability |
| Bundles | Lists of capabilities for one kind of work; a skill can be in several |

Bundles install their items into the provider's expected type-specific directories. For
example, adopting the `sdd` bundle for Claude places skills under
`.claude/skills/`, agents under `.claude/agents/`, and non-capability bundle directories,
such as templates, under `.claude/<bundle-name>/`.

## Commands

```bash
agentkit update
agentkit list [skills|agents|bundles]
agentkit lint [name]
agentkit adopt <name> [--provider claude|codex|agnostic] [--dest <dir>] [--force] [--cli <cli>]
agentkit ingest <path> [--bundle <name>] [--replace] [--kit <dir>]
agentkit sync [<name>...] [--provider claude,codex] [--remove <name,...>] [--drop-provider <claude|codex>]
              [--dest <dir>] [--force] [--dry-run]
```

Command summary:

| Command | Description |
| --- | --- |
| `agentkit update` | Install the latest published CLI and catalog globally through npm |
| `agentkit list [skills|agents|bundles]` | Show the full catalog or one selected view, with the bundles that install each skill; a former name shows its current one |
| `agentkit lint [name]` | Check all capabilities, or one named capability, for provider-specific tokens |
| `agentkit adopt <name>` | Copy a capability or bundle into your project |
| `agentkit ingest <path>` | Import a skill folder or agent file (Claude or Codex format) into the kit's `collection/` |
| `agentkit sync [<name>...]` | Keep hard copies of skills and agents in a project's native Claude and Codex locations |

Global options:

| Option | Description |
| --- | --- |
| `--version`, `-v` | Print the installed version |
| `--help`, `-h` | Show command help |

Adoption options:

| Option | Default | Description |
| --- | --- | --- |
| `--provider claude|codex|agnostic` | `claude` | Target project layout |
| `--dest <dir>` | Current directory | Project root to receive the files |
| `--force` | Off | Replace existing target files without prompting |
| `--cli <cli>` | None | Run an AI CLI after adoption to adapt files to the project |

## Providers

The default adoption step is deterministic. It copies the selected assets and applies
only mechanical provider transforms.

| Provider | Destination | Transform |
| --- | --- | --- |
| `claude` | `.claude/` | Copy Claude-native assets as packaged |
| `codex` | Skills: `.agents/skills/`; agents: `.codex/agents/*.toml`; other items: `.codex/` | Rewrite `.claude/` path tokens to Codex locations; render agents as Codex TOML (`name`, `description`, `developer_instructions`), mapping read-only Claude tool lists to `sandbox_mode = "read-only"` and dropping other Claude-only frontmatter with a warning |
| `agnostic` | `.ai/` | Rewrite `.claude/` path tokens to `.ai/` |

Codex discovers project skills under `.agents/skills/` and custom agents only as TOML under
`.codex/agents/`, so those two types do not use the `.codex/` root. Codex 0.179 runs an agent in the sandbox of
the session that started it and does not apply `sandbox_mode` from the agent file ([docs](https://learn.chatgpt.com/docs/agent-configuration/subagents)):
for an enforced read-only review start the session read-only. An agent may carry Codex-only
settings in a `codex:` frontmatter block (for example `model_reasoning_effort: high`); they are
written as TOML keys for Codex and ignored by other providers.

Use `agentkit lint` before or after adoption when you want to inspect capabilities for
provider-specific wording.

## Ingest

`collection/` is the single source for every provider. `agentkit ingest` brings an existing
capability into it from either tool's layout:

| Source | Result |
| --- | --- |
| Skill folder with `SKILL.md` (Claude or Codex) | `collection/skills/<name>/`, all files copied; dotfiles and `__pycache__` skipped |
| Claude agent `.md` | `collection/agents/<name>.md` |
| Codex agent `.toml` | `collection/agents/<name>.md`: `developer_instructions` becomes the body; `sandbox_mode = "read-only"` becomes a read-only `tools:` list; other scalar settings are kept under a `codex:` block; tables such as `[mcp_servers]` are reported and skipped |

Codex paths inside Markdown (`.agents/skills/`, `.codex/agents/*.toml`) are rewritten to the
canonical `.claude/` tokens that adopt and sync translate per provider. The item always goes
to the shared pool; `--bundle <name>` also adds it to the list in `collection/bundles/<name>/bundle.json`. Ingest refuses a name already used anywhere in the
catalog, and an existing item at the same location unless you pass `--replace`. It writes into
the kit checkout that runs the command, or into `--kit <dir>`.

## Sync

`agentkit sync` maintains hard copies (no symlinks) of skills and agents in a project:

| Provider | Skills | Agents |
| --- | --- | --- |
| `claude` | `.claude/skills/<name>/` | `.claude/agents/<name>.md` |
| `codex` | `.agents/skills/<name>/` | `.codex/agents/<name>.toml` |

The sync set (item names and the providers of each) and a SHA-256 hash of every written file are recorded
in `.agentkit-lock.json` at the project root; commit it with the project. Names you pass are
added to the set, `--remove` drops names, and running `agentkit sync` with no names refreshes
the set from the current kit.

On each run, sync:

- creates missing files and updates files it wrote whose contents still match the lock
- keeps and reports files edited locally, and existing files it did not create; `--force`
  replaces them
- replaces former names in the lock file by the current ones and says so
- removes files of dropped items when they are unmodified, and cleans up the folders that become empty; a skill
  with an edited file is kept whole
- writes only the providers it is run for: `--provider claude` leaves the Codex files alone, and names passed with it are
  synced to Claude only. `--drop-provider codex` removes a provider's files
- never touches files outside the lock file's records

Sync exits with status 1 when it kept any file, so automation notices. `--dry-run` prints the
plan without writing. Bundles sync their skills and agents; pipelines, conventions and bundle
extras stay with `agentkit adopt`.

## AI-Assisted Adaptation

Pass `--cli` to run an AI assistant after files are copied:

```bash
agentkit adopt sdd --provider claude --cli claude
agentkit adopt sdd --provider codex --cli codex
agentkit adopt brainstorm --provider codex --cli agy
```

The assistant receives a structured prompt that explicitly frames the adaptation as an
approved, actionable task (not a proposal), asking it to read your project's local
instructions and documentation, then adapt the adopted files — including any bundle
extras such as SDD templates — to your naming, paths, vocabulary, and conventions.

Codex runs with a writable sandbox and no approval prompts (`--sandbox workspace-write
--ask-for-approval never`) so it can make the edits directly instead of stopping to ask.
Claude Code receives the prompt over stdin rather than as a CLI argument, so large
prompts never hit OS argument-length limits.

Supported AI CLIs:

```text
claude, codex, agy, aider, opencode, grok, kilo, qwen
```

## Conflict Handling

When a target file already exists and `--force` is not set, `agentkit adopt` asks what
to do:

```text
Target already exists: .claude/skills/brainstorm
[r] replace  [s] skip  [A] replace all  [S] skip all: _
```

Use `--force` in automation when you want existing targets replaced without prompts.

## Release History

See [CHANGELOG.md](CHANGELOG.md) for published release history.

## License

MIT (c) Alexey Platkovsky
