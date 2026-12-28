# Godot 4 profile

## Layout

```
project.godot
src/<domain>/          # scripts by domain: combat/, units/, world/, ui/ ...
scenes/<domain>/       # .tscn next to the domain they belong to
data/                  # JSON the game loads (balance.data); schemas in data/schemas/
design/balance/        # XLSX sources when balance.source is xlsx
assets/                # art, audio, models; assets/generated/ for generated images
tests/unit|component|integration|e2e/   # test_*.gd, one level per folder
tools/                 # headless and Blender scripts, tools/game-dev/
```

- Scene-first: a reusable thing is a scene with its script; wire signals in the scene when
  possible. Autoloads only for true singletons (data registry, settings, save).
- Typed GDScript (`var hp: int`, typed function signatures); `class_name` for shared types.
- The simulation lives in plain `RefCounted`/`Resource` classes that never touch nodes, so it runs
  in unit tests without a scene tree.
- Load data once through a registry autoload that reads `data/*.json` and exposes lookups by id;
  fail loudly on a missing id.

## Tests and commands

| Level | Folder | What |
| --- | --- | --- |
| unit | `tests/unit/` | simulation and data rules, no scene tree |
| component | `tests/component/` | one scene or node with its script |
| integration | `tests/integration/` | several systems in a test scene |
| e2e | `tests/e2e/` | a scripted or bot playthrough, screenshots on failure |

- Test functions are `func test_<name>():`. A `# SKIP` line fails the pyramid check until it is
  removed, so fix or delete the test instead.
- The project supplies the runner (its own `tests/run.gd`, GUT or gdUnit4); record its full
  command in `commands.test`. Example: `godot --headless --path . -s tests/run.gd -- --level unit`.
  Use `--path` with the folder that holds `project.godot`; check it once with
  `godot --headless --path . --quit`. Profile written against Godot 4.4 and later.
- Rendering and screenshots need a display or GPU; headless runs cannot judge visuals.

## Test range

When `policies.test_range` asks for one: a `scenes/test_range/` scene behind the main menu's Test Range entry; sliders write into the data
registry at runtime, overlays are `CanvasLayer` nodes toggled from the range panel. What the range
must offer is in skill `game-testing`.
