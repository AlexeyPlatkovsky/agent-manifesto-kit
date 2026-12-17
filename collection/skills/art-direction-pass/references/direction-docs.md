# Direction documents and gap report

## Direction documents

```
docs/art/
  direction/
    00-global.md          # applies to everything
    10-terrain.md
    20-architecture.md    # buildings, structures, walls, bridges
    30-props.md
    40-vegetation.md
    50-characters.md      # heroes, NPCs, enemies, mechs, vehicles, units
    60-vfx.md
  gap-report.md
  iterations/
  CHANGELOG.md
  reference/              # concepts, per category if available
```

Every statement must be an actionable constraint with numbers where possible. Bad: "richer, more polished". Good: "roofs overhang walls by 0.4–0.6 m; recessed openings are 2–3 value steps darker than the wall".

If a trait cannot be read confidently from the concept, write it under `Uncertain` instead of inventing it. The concepts may be AI-generated: they define mood, palette, lighting, value structure, shape language and detail density — not every individual detail. Never copy non-functional or physically implausible details.

**00-global.md** sections:
- Mood in one sentence, then the 5 traits that create it
- Palette: dominant / secondary / accent as hex, with value (0–100) and approximate share of screen
- Value structure: where the darkest and lightest values live; foreground/midground/background separation
- Lighting: key direction (azimuth/elevation), key color and intensity, fill/ambient color, shadow color, shadow softness, warm/cool relationship
- Atmosphere: fog color, density, height falloff, aerial perspective, sky
- Post: tone mapper, exposure, contrast, saturation, grading, bloom (only with purpose), AA, AO
- Camera and composition: projection, angle, framing, focal hierarchy
- Global material rules: roughness ranges, metallic usage, texel density (px/m), bevel width scale, weathering level
- Readability rules: what must always stand out at gameplay distance
- Uncertain

**Each category file** (10–60) uses the same template:
- Role in the scene (focal / supporting / background) and screen share
- Shape language: dominant forms, angular vs soft, exaggeration, bevel/chamfer width
- Proportions and scale with numbers (relative to player/character height)
- Detail hierarchy: macro / medium / micro — what goes where, density, quiet areas
- Materials: preset table — name, albedo hex, roughness, metallic, normal strength, texture scale
- Palette slice: which global colors this category may use
- Readability: value/hue separation from neighbours at gameplay distance
- Asset spec for NEW assets: triangle budget, texel density, pivot and scale conventions, naming, which material presets to use, LOD rules. Write it so an asset-generation pipeline (e.g. Blender scripts) can follow it mechanically.
- Do / Don't (short, concrete)
- Uncertain

Category-specific emphasis:
- terrain: macro value variation, tiling breakup at gameplay distance, blend transitions, contact with objects
- architecture: silhouette variety, roof/overhang thickness, recess depth, grounding, construction logic
- props: clustering, scale consistency, they support rather than compete
- vegetation: cluster shapes, color variation range, wind motion, density at gameplay camera
- characters: silhouette and value separation from environment, team/faction color rules, rigid vs skinned parts, emissive usage
- vfx: color and value budget relative to the scene, bloom budget, duration, readability of gameplay information

## Gap report

`docs/art/gap-report.md` — a prioritized table: Category | Target | Current | Root cause (geometry / material / texture / lighting / camera / color management / environment design / missing context / inconsistency) | Fix | Impact | Effort | Verification | Status.

Do not start with textures when lighting, values or composition are the real problem.
