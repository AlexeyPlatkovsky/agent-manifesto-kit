---
name: astro-preview
description: Work with Astro Preview, the local portal and asset viewer of all projects - register a project, give it a portal manifest and a wiki (idea, concepts, mechanics or features, technology), declare its approved sound folders and run command, update the wiki from recent commits with a cheaper model, install or turn off the wiki hook that does it after merges to main, and open browser previews of images, sound, 3D models, animations, local HTML/Vite apps or comparisons. Use when a project should appear in Astro Preview, when its wiki is missing or stale, when sounds or run commands shown in the portal are wrong, to enable or disable automatic wiki updates, or when assets need a visual or audible check in the existing viewer rather than a project-specific preview app.
---

# Astro Preview

## Scope

Astro Preview is a local TypeScript server and browser app (http://127.0.0.1:4174). Its home shows every registered
project as a card; inside a project an icon rail switches Overview (README, Run commands, LAUNCH), Wiki, Files,
Sounds, Roadmap, Reviews and Launch settings. This skill keeps a project's portal files current and opens assets in
the viewer. Building or changing Astro Preview itself is outside it. Astro only reads projects; everything the portal
shows lives in the project:

| File | Purpose |
| --- | --- |
| `.astro/portal.json` | Manifest: `type` (`game` or `app`), `title`, `wiki` folder, `sounds` folders, `run` command, `autoUpdate`, `model`, `effort` |
| `docs/wiki/NN-slug.md` | Wiki pages, ordered by file name; the first `# heading` is the page title |
| `docs/wiki/.state.json` | Written by the updater: last processed commit and time; drives the "Needs update" mark |
| sound folders | Every audio file in a folder listed in `sounds` is an approved sound; subfolders are categories; sfx-factory sidecars (`<name>.json`) and `ATTRIBUTION.txt` supply licence and credits |
| `docs/roadmap.html` | Roadmap page built by the `roadmap` skill, linked in the Roadmap section |

Manifest format and defaults: [references/manifest.md](references/manifest.md).

## Prerequisites

- An Astro Preview checkout; the consumer supplies its path as `ASTRO_PREVIEW_DIR` (or `register --astro-dir`). Do not assume a personal path or a published npm package. Its `README.md` is the tool documentation. Install [Node.js](https://nodejs.org/en/download) matching its `package.json` engine and run `npm --prefix "$ASTRO_PREVIEW_DIR" install` once if dependencies are absent. Verify with `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" --help`; if the checkout cannot be located, ask for its path and stop that operation; never substitute another viewer silently.
- Portal commands: [Python 3.10+](https://www.python.org/downloads/) (standard library) and `git`; verify `python3 .claude/skills/astro-preview/scripts/portal.py --help`.
- Wiki updates by model: a logged-in [Claude Code](https://code.claude.com/docs/en/setup) `claude` CLI (`claude --version`). Without it, write the wiki pages yourself.
- Vite profiles: the project's own installed [Vite](https://vite.dev/guide/); verify `node node_modules/vite/bin/vite.js --version` from its Vite directory. Astro Preview never installs packages.
- `.blend`, OBJ and FBX previews: [Blender](https://www.blender.org/download/) at the default macOS path or `VIEWER_BLENDER`; verify it with `--version`. GLB/glTF need no Blender.

## Portal commands

Run from the project root or pass `--project DIR`. The script is installed with this skill under
`.claude/skills/astro-preview/` (other tools use their own skills directory; a global install uses that location):
`P=.claude/skills/astro-preview/scripts/portal.py`.

```sh
python3 $P init --type game|app [--title T] [--sounds assets/audio,sfx] [--run "npm run dev"]  # never overwrites
python3 $P register [--name NAME] [--astro-dir DIR]  # add the project to Astro Preview's catalog (its CLI)
python3 $P status [--json]             # manifest, pages, hook, staleness
python3 $P update [--full] [--no-commit]  # update the wiki now (--full rewrites it), commit docs/wiki alone
python3 $P hook install|remove         # post-commit + post-merge hook: background update on main
python3 $P disable | enable            # autoUpdate false/true in the manifest (the hook stays, does nothing)
```

Tests of the tool: `python3 -m unittest discover -s .claude/skills/astro-preview/scripts`.

## Giving a project a portal

1. `init` with the right type; fill `title`, `sounds` and `run` (the command run from the project root, e.g.
   `npm run dev` or `godot --path .`). Keep paths relative, no `..` or hidden folders.
2. Fill the wiki: either `update` (the configured model reads the repository and fills every page), or write the
   pages yourself from what the project really contains. English, concise, no invented features. Keep the
   `NN-slug.md` names of the template; add pages with new numbers when a topic needs its own page.
3. `register` (or Astro's **Add project**) so the card appears; Astro refreshes on reload.
4. Optionally `hook install`. Commit `.astro/portal.json` and `docs/wiki/` following the project's own Git rules.

Wiki pages show the project, not only describe it. Embed the project's own files with Markdown image syntax and a
path relative to the page, one per line (consecutive lines form a gallery), with a short caption as alt text:
`![Hero concept](../../art/concepts/hero.png)`, `![Tank](../../models/tank.glb)`, `![Key art](<../../art/key art.png>)`.
Images show at full size, GLB/glTF as a rendered still and other models (.blend .fbx .obj) as their thumbnail;
clicking opens a preview tab. Only files inside the project root that its scan lists resolve, so hidden, build and
dependency folders and symlinks never show. Concepts & Art, Characters & Entities and Levels & World should carry
visuals when the repository has them; the updater's prompt asks for this, and `update --full` adds them to old pages.

## How the update works

`update` creates a detached git worktree of HEAD in a temporary folder and runs `claude -p` there with the manifest's
`model` and `effort` (configuration defaults in [references/manifest.md](references/manifest.md)), tools limited to
reading and to editing `docs/wiki/**`. Only the wiki folder is copied back; anything else the agent changed is
discarded with the snapshot. Then `.state.json` is written and `git commit -- docs/wiki` commits the wiki alone, so
the user's staged or unstaged work stays as it was. It refuses while `docs/wiki` has uncommitted edits and is a no-op
when no commit outside the wiki followed the processed one. A project can be a subfolder of its repository: commands
use `--project` (as registered in Astro) or the nearest folder holding a manifest. The snapshot skips LFS downloads
and checkout hooks. Before writing, it checks that the branch, the committed wiki and the working wiki did not change
while the agent ran; otherwise it writes nothing. Only wiki files tracked at the processed commit can be deleted; if
the commit fails, the files it wrote are restored.

`hook install` appends a block marked with the project folder (several projects in one repository each keep their
own) to `.git/hooks/post-commit` and `post-merge`, keeping existing hook content. With a hook manager
(`core.hooksPath`) or a non-shell hook it refuses and prints the line to add there (`--force` overrides). It acts only
on `main`/`master` in the main checkout, outside rebases and merges, not for its own or the roadmap hook's commits,
and only when `autoUpdate` is true. It detaches and logs to `.git/astro-wiki.log`; a per-project lock prevents
parallel runs. Unattended runs need a `claude` login (`claude auth login`, or `claude setup-token` with
`CLAUDE_CODE_OAUTH_TOKEN` in the hooks' environment). A failed run writes nothing; the error is in the log (hook) or
on stderr. `ASTRO_CLAUDE` overrides the `claude` executable (tests use a fake).

## Previewing assets

1. Locate the actual output files and select the smallest useful roots; prefer generated asset folders over the whole repository. Keep the project name stable and use absolute paths.
2. Reuse a running instance if its page loads with the intended catalog. Otherwise run `npm --prefix "$ASTRO_PREVIEW_DIR" run dev` in a managed terminal (`start` for an existing build) and open `http://127.0.0.1:4174`, respecting `VIEWER_PORT`. Stop only a process this task started.
3. Register idempotently: `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" project add "Project name" --root /abs/outputs --root /abs/refs --json`, then `project show "Project name" --json`. CLI and server must share `VIEWER_DATA_DIR` when set. Existing roots remain. On duplicate names, stop and ask for a unique name. `project list`, `asset list` and `project scan` (with `--json`) read the catalog. Reload the viewer page after catalog changes.
4. For a stable link: `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" open "project-id" "asset-a" "asset-b" --layout 2 --json`, then open the URL with the browser tool. Links capture project, assets and layout, not camera or playback state; a stale ID is reported, never invented.
5. Choose the relevant files: zoom/pan for images, waveform/playback/seek/loop for sound, camera/wireframe/parts/animation for 3D. Use 2–6 comparison slots across projects; Linked animations share time and play state while each slot keeps its clip; Front/Rear/Left/Right/Top, Skeleton and Bounds aid inspection. Verify playback advances in every relevant slot.
6. Two sounds: Audio A/B switches at the current position (RMS matching cannot match silence). Two same-size images: Pixel difference (first frame/page, up to 8 MP); report changed-pixel count/percentage and the heatmap.
7. HTML/Vite apps: in Project previews reuse or add a profile with an authorized root and entry, then Start and Open preview. Viewer links never start profiles. If Vite is absent, skip that launch and continue.
8. After asset changes, wait for live refresh (Refresh for exports that keep size/mtime) and verify the real browser result. An API response or screenshot alone does not prove sound is audible or animation plays; report what was actually checked.

## Boundaries

- Never make Astro Preview write into a project; change the project's files and let the portal re-read them. Do not hand-edit `.state.json`; turn automation off with `disable`, not by deleting the hook. Wiki pages describe the project as it is; plans belong in the task tracker and the roadmap.
- Registering folders authorizes catalog/cache changes only; viewers keep source assets read-only. Review decisions, comments, archive and deletion write review state; do them only on explicit request.
- Starting Vite or Godot runs the project's trusted code with host permissions. Launch only the user's intended project. Keep the server on loopback; never upload assets, publish the app or replace a user's running process.
- GLB/glTF dependencies must stay inside configured roots; do not weaken path validation or fetch remote dependencies. Video, Draco/meshopt/Basis-compressed glTF and other unsupported formats have no viewer; report the limitation and continue. Exporting converted assets outside the cache needs a separate request.

## Output Contract

Emit `Skill: astro-preview - output below`, then state:

- Portal: manifest path and type, wiki pages created or updated (and whether committed), hook and `autoUpdate` state, or "not touched".
- Viewer URL, whether the server was reused or started, registered project name/ID and roots.
- Assets/view mode, optional profile/runtime URL, and observed rendering, playback or comparison metrics.
- Limitations, missing prerequisites, failed updates or unverified playback/rendering.
