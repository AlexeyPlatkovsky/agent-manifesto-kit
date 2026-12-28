---
name: frontend-impeccable-design
description: Designs a new UI surface in real code, or polishes a built one, with one deliberate visual direction instead of the model's default look. Use for pages, components, dashboards, landing pages, game menus and HUDs, and to refine or clean up an interface. For an accessibility or quality report use frontend-audit, for .pen files pencil-design.
---

# Frontend Design

## Start From the Project

Read the brand and design files (`PRODUCT.md`, `DESIGN.md`, guidelines), tokens, components and neighbouring screens. An
existing system wins over everything below: extend it. A new dependency or a second component library needs a reason
and the user's agreement.

Say who uses the surface, where and to do what. Then decide whether the design is the product (landing page, campaign,
game title screen) or serves it (tool, dashboard, settings, HUD). The first may surprise; the second should disappear
behind the task.

## Choose One Direction

Before writing code, state in a few lines: the direction in plain words, a color strategy (one accent, one dominant
color, a small palette, or color as the surface), light or dark with the situation that decides it, and typefaces with
a reason. Show variants only when the user asked for them or the choice is truly theirs.

Then check it: could someone guess this look from the product category alone, or does it look like any generated page?
If so, take the direction from something specific to this product: its material, its place of use, its history, its
world.

## Current Default Looks

Asking for "not generic" only swaps one default for another, so check for these by name. Each is fine when the
direction calls for it and you can say why:

- cream or off-white page with a serif display face and a terracotta accent; purple gradient on white; near-black page
  with one neon accent;
- newspaper columns with hairline rules and square corners on any subject;
- pill-shaped buttons and badges everywhere; a small uppercase label above every heading; `01 / 02 / 03` section numbers;
- one word of the headline in italics or in the accent color; details joined with middle dots; an arrow after every link;
  monospace for ordinary labels to look technical; emoji or Unicode signs instead of icons;
- gradient text, decorative glass, glows, hard offset shadows, a colored stripe on one side of cards;
- rows of identical icon, heading and text cards; a hero with a big number and small stats; cards inside cards;
- Inter, Roboto or a system stack as the only typographic idea;
- a fade-up on every section; a modal for a step that fits in place;
- copy that restates the heading, or praises the product instead of saying what it does.

## Craft

- Color in OKLCH, with less chroma near black and white and neutrals tinted toward the brand. Check contrast, 4.5:1 for text.
- A clear type scale (about 1.25 or more between steps), body lines of 65–75 characters.
- Spacing that groups: tight inside, loose between. Use a container only when it does something.
- Animate `transform` and `opacity`; ease out; respect `prefers-reduced-motion`.
- Design the empty, loading, error, long-text and narrow states, not only the ideal one.
- Placeholder copy must look like a placeholder: no invented prices, quotes, customers or numbers.
- Game UI: readable at the real resolution and viewing distance over the moving scene, usable with the game's input
  device, inside safe areas, and quiet while the player is busy.

## Polishing an Existing Surface

Keep behavior, component contracts and accessibility attributes. Find what breaks the surface's own direction, fix the
largest differences first, and rebuild an element rather than nudge it when its idea is the problem. If there is no
direction yet, propose one before touching details. A change of behavior or structure is the user's decision.

## Look at It

Render it and look, at a narrow and a wide size and in each theme, then fix what you see. If it cannot be rendered, say
that the result is visually unchecked.

## Output

The direction and why, the files changed, what you looked at, and the choices left to the user.

Attribution: `collection/NOTICE.md`.
