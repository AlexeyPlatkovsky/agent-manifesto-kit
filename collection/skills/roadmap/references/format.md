# Roadmap format (contract v1)

## Files in a project

| File | Role |
| --- | --- |
| `.taskpilot/items/*.yaml` | Source: items (`id` like `AV-12`, `type`, `status`, `parent_id`, `links.blocks`, `links.relates_to`, `created_at`, `updated_at`; shown in the task card: `description`, `dor`, `dod`, `tags`, `priority`, `created_by`). Key `items_dir` in the plan overrides the folder. |
| `.taskpilot/archived/YYYY-MM/*.yaml` | Source: closed items that TaskPilot moved out of `items/` (its server does so 14 days after the last update by default). They stay on the roadmap; the folder `archived` beside `items_dir` is read. A file in `items/` wins over an archived one. |
| `docs/roadmap_plan.json` | Hand-edited plan (below). `--plan PATH` overrides the location. |
| `docs/roadmap.html` | Generated page, tracked in git, deterministic. Key `output` or `--out` overrides the path. |
| `.claude/skills/roadmap/` | The copied skill: `scripts/roadmap.py`, `assets/template.html`, `assets/post-commit.sh`. |

Statuses: `backlog`, `ready`, `in_progress`, `done`, `cancelled`, `deleted` (TaskPilot's soft delete). Cancelled and deleted
items are off the roadmap (their other children move up to the nearest shown ancestor). Item ids sort by their number (`AV-9` before `AV-20`), and any prefixes
are fine (they are read from the item ids).

## Plan file keys (all optional except that the file exists)

- `title`: page title (default: the project folder name). `lang`: `en` (default) or `ru`.
- `output`, `items_dir`: paths relative to the project.
- `phases`: `[{id, title, goal, blocks: [{title, note, items: [ids], size, done}]}]`. A block counts the leaves under
  its items; `size` is an estimated number of tasks for work not yet split into items (raises the total); `done: true`
  marks a block finished outside TaskPilot. Phase ids are unique and non-empty; an id appears in one block only.
- `plan`: `{id: {start, end} | {estimate_days} | {started} | {finished}}`: planned dates (ISO) or an estimate for an
  unfinished leaf; `started`/`finished` correct the real start or end of work done elsewhere.
- `rework_of`: `{id: [ids it redoes]}`. `milestones`: `[{date, label, since?}]`: vertical lines; `since: true` on one
  adds an "only since this milestone" filter. `default_estimate_days`: length of an unplanned estimate bar (default 1).
- Keys starting with `_` are notes and ignored.

## Output contract

The page contains, in `<head>`, `<meta name="roadmap-template" content="1-<12 hex>">`: `1-` plus the first 12 hex
digits of the sha256 of the template text (CRLF normalised to LF; `template_id()` in `roadmap.py`). All roadmaps built
from the same template carry the same id. The data is
`<script type="application/json" id="roadmap-data">{...}</script>` (every `<` escaped as `\u003c` so item text can never end the script, one row per line) with keys
`schema` (1), `title`, `lang`, `now` (latest event, ISO), `id_prefixes`, `milestones`, `phases` (with `done`/`total`),
`summary` (`{leaves: {status: n}, done, total}` over shown leaf rows) and `rows` (one per shown item in tree order:
`id`, `title`, `type`, `status`, `priority`, `parent`, `children`, `depth`, `counts`, `created`, `updated`, `desc`,
`tags`, `dor` and `dod` (lists of strings, empty when absent), `author` (`created_by` or null), `blocks`, `relates`,
`rework_of`, `bars`, `ticks`, `history`, optional `summary` and `phase`; new row keys may be added within schema 1). `<title>` is `<title>: roadmap`
(`<title>: роадмап` for `ru`).

Dates and ticks come from the local git history (`HEAD` for statuses, all local branches for commits naming ids), so
a page is reproducible only from a checkout that has the same branches; `check` in a fresh clone may report
`output-stale` until the branches exist locally.

## The page

Rows with subtasks have a fold button (keyboard-accessible) at every depth; Alt+click folds or unfolds the whole chain
below, and the header has Fold all / Unfold all. "Fold finished" folds groups whose leaves are all closed until the
user unfolds them. Clicking a task (its title, row or bar) opens its card in a modal: status, type, priority, dates,
author, tags, parent, blocks / blocked by / relates / rework links (they open the linked card), description, DoR, DoD,
subtasks with their statuses, and the history (bars, statuses in git, commits). Esc, the close button or the backdrop
close it, and focus returns to the task's row. A plan block's card opens beside the chart it filters, not over it. Fold state is kept in `localStorage` where the page may use it (not in Astro Preview's sandbox).

## Keeping roadmaps consistent

- One template: the canonical copy is `assets/template.html` of the kit's `roadmap` skill; projects copy it unchanged.
- `check` verifies the plan schema, that the page exists, was built from the local template and equals a fresh rebuild;
  `--template-from <canonical template>` also fails with `template-drift` when the local template is not the canonical one.
  Problem codes: `plan-missing`, `plan-json`, `plan-schema`, `unknown-id`, `duplicate-item`, `bad-date`, `bad-estimate`,
  `output-missing`, `output-invalid`, `template-mismatch`, `template-drift`, `output-stale`, `build-failed`.
- The hook (`assets/post-commit.sh`) rebuilds and commits the page after relevant commits on `main`.
- Astro Preview shows each linked roadmap with its template status (current / differs) and freshness.
