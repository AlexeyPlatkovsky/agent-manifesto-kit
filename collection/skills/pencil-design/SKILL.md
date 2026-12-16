---
name: pencil-design
description: Creates and edits UI/UX designs in Pencil .pen files through the Pencil MCP server. Use for design requests such as a page mockup or a layout rework; design only, no application code.
---

# Pencil Design

[Pencil](https://pencil.dev) stores designs in encrypted `.pen` files. Only its MCP tools can read or change them; file
tools return noise. If `get_editor_state` is not callable, ask the user to open Pencil and connect its MCP server to
this AI tool.

## Procedure

1. `get_editor_state(include_schema=true)`. Open the file the user named with `open_document(path)` (absolute path), or
   `open_document()` when no editor is open.
2. Read what is there with `batch_get`, the project's brand or design docs, and the matching `get_guidelines`.
3. `snapshot_layout`, then change with `batch_design` in batches per logical section. Use helper functions and loops; one
   large insert with many descendants fails more often.
4. Look at the result: `get_screenshot` (node, or `document`), and `snapshot_layout` again for overlaps and overflow.

## Facts

- Siblings render in reverse order in the Layers tab: order them bottom to top and right to left where it matters.
- A failed `batch_design` is rolled back as a whole. Fix warnings in the next batch.
- Name nodes by purpose ("Settings Panel"), not by type ("Frame 3").
- Other tools: `get_variables` / `set_variables` (design tokens), `find_empty_space_on_canvas`,
  `search_all_unique_properties`, `replace_all_matching_properties` (bulk change), `export_nodes` (PNG, JPEG, WEBP, PDF).
  The connected server's schema is authoritative when it differs.

## Output

The file and nodes changed, the guidelines or design docs used, the screenshot you checked, design decisions you made
for the user, and warnings left open.
