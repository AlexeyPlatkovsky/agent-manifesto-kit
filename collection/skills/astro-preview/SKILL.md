---
name: astro-preview
description: Work with Astro Preview, the local portal and asset viewer of all projects - register a project, keep its wiki current from commits, declare sounds and the run command, submit variants to Reviews and act on the notes there, open stable previews and comparisons of images, sound, video, models and local pages. Use when a project belongs in the portal, its wiki is stale, or assets need a preview.
---

# Astro Preview

## Scope

Astro Preview is a local TypeScript server and browser app (http://127.0.0.1:4174). Its home shows every registered
project as a card; tabs inside a project switch Overview (README, Run commands, LAUNCH), Wiki, Library, Comparisons,
Reports, Files, Sounds, Roadmap, Reviews and Launch settings. This skill keeps a project's portal files current and opens
assets in the viewer. Building or changing Astro Preview itself is outside it. Astro only reads projects, except for
decisions and notes in Reviews; everything the portal shows lives in the project:

| File | Purpose |
| --- | --- |
| `.astro/portal.json` | Manifest: `type` (`game` or `app`), `title`, `wiki` folder, `sounds` folders, `run` command, `autoUpdate`, `model`, `effort` |
| `docs/wiki/NN-slug.md` | Wiki sections, ordered by file name; the first `# heading` is the title. Subpages: `docs/wiki/NN-slug/**/*.md` |
| `docs/wiki/.state.json` | Written by the updater: last processed commit and time; drives the "Needs update" mark |
| sound folders | Every audio file in a folder listed in `sounds` is an approved sound; subfolders are categories; sfx-factory sidecars (`<name>.json`) and `ATTRIBUTION.txt` supply licence and credits |
| `review/items.json` | Reviews: art and sounds that wait for a decision, with the user's notes. Read [references/reviews.md](references/reviews.md) before you submit variants or act on notes |
| `docs/roadmap.html` | Roadmap page built by the `roadmap` skill, linked in the Roadmap section |

Manifest format and defaults: [references/manifest.md](references/manifest.md).

## Prerequisites

- An Astro Preview checkout; the consumer supplies its path as `ASTRO_PREVIEW_DIR` (or `register --astro-dir`). It is not on npm. Its `README.md` is the tool documentation. Install [Node.js](https://nodejs.org/en/download) matching its `package.json` engine and run `npm --prefix "$ASTRO_PREVIEW_DIR" install` once if dependencies are absent. Verify with `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" --help`; if you cannot find the checkout, ask for its path; do not switch to another viewer silently.
- Portal commands: [Python 3.10+](https://www.python.org/downloads/) (standard library) and `git`; verify `python3 .claude/skills/astro-preview/scripts/portal.py --help`.
- Wiki updates by model: a logged-in [Claude Code](https://code.claude.com/docs/en/setup) `claude` CLI (`claude --version`). Without it, write the wiki pages yourself.
- Vite profiles: the project's own installed [Vite](https://vite.dev/guide/); Astro Preview never installs packages.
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
   `NN-slug.md` names of the template; single things go into subpages (next section).
3. `register` (or Astro's **Add project**) so the card appears; Astro refreshes on reload.
4. Optionally `hook install`. Commit `.astro/portal.json` and `docs/wiki/` following the project's own Git rules.

## Wiki pages

`X.md` is the page of a section and the folder `X/` beside it holds its subpages, up to four levels:
`05-entities.md`, `05-entities/units.md`, `05-entities/units/scout.md`. Every unit, enemy, weapon, item and level has its own
page inside its section, added in the same change as the thing itself; not at the top level, not one long list. A page
starts with the best picture of its subject: the portal shows subpages as cards with that picture, so the section's page
does not list them. Pages that a project tool generates stay where the tool writes them.

Pages show the project, not only describe it. Embed the project's own files with Markdown image syntax and a
path relative to the page, one per line (consecutive lines form a gallery), with a short caption as alt text:
`![Hero concept](../../art/concepts/hero.png)`, `![Tank](../../models/tank.glb)`, `![Key art](<../../art/key art.png>)`.
Images show at full size, GLB/glTF as a rendered still and other models (.blend .fbx .obj) as their thumbnail;
clicking opens a preview tab. Only files inside the project root that its scan lists resolve, so hidden, build and
dependency folders and symlinks never show. Concepts & Art, Characters & Entities and Levels & World should carry
visuals when the repository has them. The updater's prompt asks for all this, and `update --full` applies it to old pages.

## How the update works

`update` runs `claude -p` in a detached snapshot of HEAD, copies back only `docs/wiki`, and commits the
wiki alone; the hook runs it in the background on `main`. Details, refusals and the hook's rules:
[references/update.md](references/update.md).

## Previewing assets

Register the smallest useful output folders, open a stable link with the relevant files side by side, and look at (or play)
the result in the browser. Compare models with their reference drawing in the built-in **Reference study** (`open ... --study 3`)
instead of a page of your own. Commands, comparison tools and Vite profiles:
[references/previewing.md](references/previewing.md). Viewer-only work needs no manifest or wiki.

## Boundaries

- Never make Astro Preview write into a project beyond its Reviews; change the project's files and let the portal re-read them. Do not hand-edit `.state.json`; turn automation off with `disable`, not by deleting the hook. Wiki pages describe the project as it is; plans belong in the task tracker and the roadmap.
- Registering folders authorizes catalog/cache changes only; viewers keep source assets read-only. Review decisions, comments, archive and deletion write review state; do them only on explicit request.
- Starting Vite or Godot runs the project's trusted code with host permissions. Launch only the user's intended project. Keep the server on loopback; never upload assets, publish the app or replace a user's running process.

## Output

- Portal: manifest path and type, wiki pages created or updated (and whether committed), hook and `autoUpdate` state, or "not touched".
- Viewer: URL, server reused or started, project name/ID and roots, assets and view mode, what you saw or measured.
- Limitations, missing prerequisites, failed updates, unverified playback or rendering.
