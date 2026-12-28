# `.astro/portal.json`

One JSON object in a project root. Astro Preview reads the first root that has one; the paths below are relative to
that root (no leading `/`, no `..`, no hidden segments).

```json
{
  "version": 1,
  "type": "game",
  "title": "Tower Rush",
  "wiki": "docs/wiki",
  "sounds": ["assets/audio"],
  "run": "npm run dev",
  "autoUpdate": true,
  "model": "claude-sonnet-5-6",
  "effort": "medium"
}
```

| Key | Default | Meaning |
| --- | --- | --- |
| `version` | `1` | Format version; other values are rejected |
| `type` | required | `game` or `app`; selects the wiki template and the card icon |
| `title` | README heading | Display title on the card |
| `wiki` | `docs/wiki` | Folder of the wiki: `*.md` sections and folders with their subpages |
| `sounds` | `[]` | Up to 16 approved audio folders |
| `run` | none | One-line command run from the root; shown first in Overview → Run as `cd '<root>' && <run>` |
| `autoUpdate` | `true` | Lets the hook update the wiki; `portal.py disable` sets it to `false` |
| `model` | `claude-sonnet-5-6` | Model for wiki updates |
| `effort` | `medium` | `low`, `medium` or `high` reasoning effort for wiki updates |

Unknown keys are kept by `portal.py` and ignored by Astro Preview. An invalid manifest is reported in the portal and
the project still opens.

Wiki templates (`init`):

- game: Idea, Concepts & Art, Core Mechanics, Game Loop, Characters & Entities, Levels & World, Controls, Audio,
  Technology;
- app: Idea, Domain Concepts, Features, User Flows, Architecture, Technology.

`.state.json` in the wiki folder (written by `update`): `{"commit": "<sha>", "updatedAt": "<UTC ISO>", "model": ...,
"effort": ...}`. The portal marks the wiki "Needs update" when commits outside the wiki folder follow `commit`.
