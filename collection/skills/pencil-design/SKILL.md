---
name: pencil-design
description: Creates and edits UI/UX designs in .pen files through the MCP server of pen.dev (formerly Pencil). Use for a page mockup, a layout rework or a design system on the pen.dev canvas; design only, no application code. For UI built directly in code use frontend-impeccable-design.
---

# Pencil Design

[pen.dev](https://docs.pen.dev/), called Pencil until 2026, keeps designs in `.pen` files. They are JSON and fit in Git, but
change them only through its tools: ids and references break when edited as text.

## Prerequisites

One of these; both need a pen.dev account, and signing in is the user's step:

- The desktop app or the IDE extension running with the document open, and this AI tool turned on in **Settings → MCP**. The
  MCP server is still named `pencil`. Restart the AI tool after turning it on
  ([setup](https://docs.pen.dev/getting-started/ai-integration)).
- The CLI without a window: `npm install -g @pen.dev/cli` (Node.js 22.19 or newer), `pen login`, check with `pen version`
  and `pen status`. `pen interactive -i in.pen -o out.pen` calls the same tools; `save()` before `exit()`
  ([reference](https://docs.pen.dev/for-developers/pen-cli)).

If neither is there, say what to install or open and stop: there is no other safe way to change the file.

## Procedure

The tools were renamed in 2026, so go by the live tool list. In current versions:

1. `get_app_state()` shows the open documents. Check that the right one is active before you edit; `open_document` opens
   another one where the server offers it.
2. `read_skill()`, then the files it points to that the task needs (`pen-schema.md`, `execute.md`). Read the project's brand
   or design docs. `get_style()` lists visual styles; use one only when the project has no style of its own.
3. Read and change the document with `execute`, a JavaScript snippet with functions such as `Pages`, `Get`, `Insert` and
   `Print`. Look at the existing components and variables first and reuse them. One snippet per logical section:
   a large one is hard to repair. After a failed call check what is on the canvas before you repeat it.
4. Look at each finished section with `TakeScreenshot([id])` inside `execute`, and check overlaps and overflow. Prefer a section to
   the whole page: it costs less and shows more.
5. `save` where the tool exists; otherwise the app or the IDE saves, so say whether the file on disk has changed.

An older server has `get_editor_state` or `get_app_state({ include_schema: true })`, `batch_get`, `batch_design`, `get_guidelines`,
`get_screenshot` and `export_nodes` instead. Follow the descriptions it gives, and tell the user that an update is available.

## Rules

- Name layers by purpose ("Settings Panel"), not by type ("Frame 3").
- Bind colors, spacing and fonts to variables, and use component instances instead of copies.
- `Export()` in `execute` writes PNG, JPEG, WEBP, PDF, SVG or HTML. Export only when asked.
- Do not run `pen --prompt`: it starts another agent on the user's account for work you can do through the tools.

## Output

The file and layers changed, the guidelines or design docs used, the screenshot you checked, design decisions you made
for the user, whether the file is saved, and warnings left open.
