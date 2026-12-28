---
name: frontend-audit
description: Reviews an existing UI for accessibility (WCAG 2.2 AA), keyboard use, semantics, contrast, responsive layout and visible performance hazards, and reports findings by severity without editing. Use for an a11y, responsive or UI quality audit. To design or polish the look, or to fix what the audit found, use frontend-impeccable-design.
---

# Frontend Audit

The output is a report; fixes are a separate request. The standard is WCAG 2.2 AA unless the project documents another
target. Name it in the report, and claim conformance only for criteria actually checked.

Run the UI when you can (the `playwright-cli` skill, or the browser of your tool): at 320, 768, 1024 and 1440 px, with the
keyboard only, in each theme, with reduced motion and with forced colors. Add axe-core or Lighthouse if the project has
them; automated checks find only part of the failures. From source alone, mark what depends on runtime as
`needs runtime check`.

## Where Audits Miss Things

- **Keyboard and focus**: focus returns to the trigger when a dialog closes; focus is not hidden under sticky headers
  (2.4.11); custom widgets follow their ARIA pattern's keys; `outline: none` has a replacement.
- **Semantics**: clickable `div`s; errors not tied to fields with `aria-describedby`; several landmarks of one kind without
  labels; heading levels that jump.
- **ARIA**: roles that repeat native semantics; references to missing ids; `aria-hidden` on something focusable; live
  regions that announce every render.
- **Contrast**: text 4.5:1, large text 3:1 (1.4.3); focus rings, input borders and icons 3:1 (1.4.11), in every state and
  theme; meaning carried by color alone.
- **Forms**: nothing asked twice in one process (3.3.7); sign-in works with paste and password managers, without a puzzle
  or memory test (3.3.8); help in the same place on every page (3.2.6).
- **Pointer and layout**: targets at least 24 × 24 CSS px, or enough space around smaller ones (2.5.8), 44 × 44 for primary
  actions; a drag has an alternative (2.5.7); custom sliders and drag areas work by touch and do not block scrolling; no
  horizontal scroll at 320 px (1.4.10); text survives 200 % zoom (1.4.4).
- **Right to left**, on pages with `dir="rtl"`: margins, positions and arrows that keep the left-to-right side.
- **Media**: useful `alt`, empty for decoration; captions; `prefers-reduced-motion` respected without losing
  the feedback that a state changed.
- **Performance**: images without dimensions (layout shift), oversized images, animated layout properties, a whole library
  imported for one function, blocking scripts in the head.

## Severity

- **Blocker**: fails a criterion of the project's target, or breaks keyboard access.
- **Major**: likely to hurt real users.
- **Minor**: small effect, fix on the next pass.
- **Info**: worth knowing, not a violation.

When the target standard is unclear, use WCAG 2.2 AA and say that severities depend on it.

## Output

The scope and standard, then a table: severity, location (file and line, selector or screenshot region), issue with its
criterion, suggested fix. Then what was not checked and why, and the one next step you recommend. When a pipeline waits
for the result, start with `Skill: frontend-audit - output below`.

Attribution: `collection/NOTICE.md`.
