# Shared foundations

Once per project, extended by every unit.

Check and create if missing:
- `docs/art/direction/50-characters.md` (the `art-direction-pass` category-file format: role, shape language, proportions, detail hierarchy, material presets, palette slice, readability, asset spec, Do/Don't, Uncertain), with a **Machines design language** section: bevel widths per part size, chamfer angles, armour plate thickness, panel size and panel-line rules, joint-type catalogue, colour blocking, decal rules (numbers, stripes, insignia), wear level, emissive rules, scale references (cockpit hatch, ladder rung, human pilot 1.8 m).
- `tools/blender/units/kit/` — parametric part library: armour plates, joint housings, actuators and pistons, hydraulic lines, weapon pods (missile racks, cannons, lasers, gatlings), sensors and cockpits, vents and heat sinks, feet and toes, hands, wheels, road wheels and track links, rotors, nozzles, landing gear, hatches, ladders, antennas. One script per family, parameters at the top, deterministic with `--seed`.
- `docs/art/units.md` — registry of all units: id, profile, class, thumbnail, status.

If the project has no design language yet, derive it from the first unit's concept, write it down, and keep it for every next unit. Consistency across units matters more than the beauty of one unit: everything must look like it came from the same factories.
