# game-dev.json

Project root. Every key is optional; missing keys use these defaults. `gamedev_config.py` checks
section types, the enumerated values, the model fields and the test levels, and fails with the
key name.

| Key | Default | Meaning |
| --- | --- | --- |
| `version` | `1` | file format version |
| `engine` | `other` | `godot`, `threejs` or `other`; selects the test preset and the `game-code` profile |
| `genre` | `""` | free text, e.g. `tower-defense`; informs the balance source and planning |
| `phase` | `pre-alpha` | `pre-alpha`, `alpha`, `beta`, `release` |
| `policies.commit` | `on-request` | `on-request` or `after-checks` (commit each finished piece once check.py passes) |
| `policies.preview` | `in-game` | `in-game` or `web-page` |
| `policies.test_range` | `optional` | `required` (every new or changed system gets an entry), `optional` (keep an existing range current) or `none` |
| `models.image` | codex `gpt-6.2-sol` `high` | image generation; always Codex |
| `models.code_review` | codex `gpt-6.2-sol` `high` | independent code review, read-only |
| `models.visual_review` | codex `gpt-6.2-sol` `high` | fresh-context visual review, read-only |
| `models.claude_review` | claude `claude-sonnet-5-5` `high` | the reviewer used when the session itself is Codex |
| `balance.source` | `json` | `json` or `xlsx` |
| `balance.data` | `data` | JSON the game loads |
| `balance.schemas` | `data/schemas` | `<name>.schema.json` per data file |
| `balance.workbooks` | `design/balance` | XLSX sources when `source` is `xlsx` |
| `tests` | engine preset | `{case, levels[{name, pattern}], any_test, forbidden}` regexes, base level first |
| `commands.test` | `""` | the project's full test command; check.py runs it last |
| `commands.run` | `""` | how to start the game; also the Astro Preview run command |
| `limits` | 80 lines, 10000 chars, 400 chars | `instruction_files`, `max_lines`, `skill_max_chars`, `description_max_chars`; skills and agents listed in an `.agentkit-lock.json` (project root up to the git root) are skipped |
| `paths.generated_art` | `assets/generated` | the only folder image generation may write to |
| `paths.sfx_factory` | `null` | the sfx-factory checkout for the `sfx-creator` companion (`SFX_FACTORY` overrides) |
| `timeouts.delegate_seconds` | `1800` | a delegated run is killed after this |

Model names are defaults, not part of the bundle's contract: when a newer model is preferred,
change it here. Every model field is `{tool, model, effort}`; sandboxes are fixed by role
(image `workspace-write`, reviews `read-only`).

Example of a small file:

```json
{
  "engine": "godot",
  "genre": "tactics",
  "phase": "alpha",
  "policies": {"commit": "after-checks", "preview": "in-game"},
  "balance": {"source": "xlsx"},
  "commands": {"test": "godot --headless -s tests/run.gd", "run": "godot --path ."}
}
```
