# Three.js profile

## Layout

```
src/sim/<domain>/      # pure TypeScript rules and state: no three.js, DOM, timers or Math.random
src/render/<domain>/   # three.js scenes, meshes, materials, cameras
src/ui/                # menus and HUD
src/audio/             # sound playback
src/data/              # typed loaders for data/*.json
data/                  # JSON the game loads (balance.data); schemas in data/schemas/
design/balance/        # XLSX sources when balance.source is xlsx
tests/integration/     # *.int.test.ts
tests/e2e/             # *.spec.ts (Playwright)
tools/                 # simulations, Blender scripts, tools/game-dev/
```

- Strict TypeScript (`"strict": true`), ES modules, Vite. No `any` in simulation code.
- `src/sim` never imports from `src/render`, `src/ui` or `src/audio`; enforce it with a
  dependency rule (for example dependency-cruiser or an ESLint import rule) in the check command.
- Random numbers come from a seeded generator passed into the simulation; time comes from the
  fixed-step loop, never `Date.now()` or `performance.now()` inside `src/sim`.
- Data loaders validate on load in development and expose typed lookups by id.
- Since r183 `THREE.Clock` is deprecated: use `THREE.Timer`. `PCFSoftShadowMap` is deprecated too, and `PCFShadowMap` is soft.
- Dispose geometries, materials and textures when a scene is left; reuse materials across
  instances.
- `commands.lint` runs a linter and a formatter check. It fails functions over 120
  lines (not in tests), complexity over 25 and import cycles; aim for 80 lines and 15. typescript-eslint 8
  supports TypeScript below 6.1 while 7.1 is current; oxlint does not depend on the version.

## Hot path

- Effects (tracers, blasts, rings, sparks) share geometries and come from pools filled at load.
- three.js deletes a shader program with its last material. Disposing one-shot materials, or the
  effects that warmed the shaders up, compiles the program again in combat: keep one material of
  each kind alive.
- No `new`, `clone()`, array literal or closure per frame in update, light sorting, reflection or
  post passes; use module-level scratch vectors.
- Pool enemies by body type. A planar reflection or shadow pass draws the scene again: leave small
  parts and distant enemies out, with `layers` on the reflection camera and `castShadow = false` for shadows.
- `DoubleSide` only for open geometry (cloth, leaves, cards).
- Build a level when it is entered, not all at startup; move heavy generated textures to files.
- Draw-call counts, culling and spatial grids follow a measurement (skill `game-performance`);
  the rules above do not wait for one.

## Tests and commands

| Level | Place and suffix | Runner |
| --- | --- | --- |
| unit | `src/**/*.unit.test.ts` beside the module | Vitest |
| component | `src/**/*.comp.test.ts` (a render or UI piece with a fake scene or jsdom) | Vitest |
| integration | `tests/integration/*.int.test.ts` | Vitest |
| e2e | `tests/e2e/*.spec.ts` | Playwright |

- `.only`, `.skip` and `.fixme` with a title fail the pyramid check.
- While working: `npx vitest run <changed paths>` or `npx vitest related --run <files>`; the full run
  (`commands.test`, for example `npm test && npx playwright test`) before finishing.
- e2e tests drive the game through a test hook (`window.__game` in development builds only), not
  pixel positions; screenshots are evidence for visual review, not assertions.

## Test range

When `policies.test_range` asks for one: a `?range` route behind the main menu's Test Range entry; sliders write into the loaded data at
runtime, and the stats panel shows FPS and `renderer.info` draw calls. What the range must offer
is in skill `game-testing`. Checked in December 2026 with three.js r188, Vite 8, Vitest 5 (Node.js 22.12
or newer) and Playwright 1.66; check the project's versions.
