# Reviews: `review/items.json`

A JSON array in `review/` of a project root (or up to three folders above it). Astro Preview shows it in the project's
**Reviews** section and writes the user's decisions and notes back. Keep every field you do not know.

```json
[
  {
    "id": "hero-cloak",
    "title": "Hero cloak colours",
    "kind": "choice",
    "status": "pending",
    "date": "2026-12-03 12:00",
    "files": ["art/hero.png", "art/hero-red.png", "art/hero-blue.png"],
    "labels": ["Original", "Red", "Blue"],
    "base": 0,
    "changes": [null, "Red cloak", "Blue cloak, taller collar"],
    "pins": [
      {
        "id": "3fa1c2d4",
        "file": "art/hero-red.png",
        "x": 0.42,
        "y": 0.31,
        "text": "Raise the shoulder",
        "date": "2026-12-03 12:10"
      }
    ]
  }
]
```

| Field | Meaning |
| --- | --- |
| `kind` | `image` (one image or video), `compare` (two; images open with a swipe, and all such pairs can be shown on one page), `choice` (pick one), `gallery`, `sounds` |
| `status` | `pending` waits for the user, `needs_work` goes back to you, `review` is with an agent, `approved`, `archived` |
| `files` | Paths relative to the folder that holds `review/` |
| `labels` | Names, parallel to `files` |
| `base` | Index in `files` of the original the others are variants of |
| `changes` | What each file changes compared with the base, parallel to `files`; `null` for the base |
| `pins` | The user's notes. `file` repeats an entry of `files`; `x` and `y` are shares of the image's width and height from its top left corner; `time` is seconds in a video |

## Working with notes

1. Read the `pins` without `resolved`: each is one change the user wants at that point or moment.
2. Make the change, then set `"resolved": "YYYY-MM-DD HH:MM"` on that note. Leave its text as it is.
3. New variants: add an item, set `base` and `changes`, use `status` `pending`. The decision is the user's: do not set
   `approved` or `archived` yourself.

Write the whole file to a temporary file beside it and rename it over the old one, while holding `review/.items.lock`
(create it exclusively, delete it after): Astro Preview does the same, so neither loses the other's edits.
