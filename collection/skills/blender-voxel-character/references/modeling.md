# Geometry and colour

The worked example is an armoured knight, 1.80 m to the top of the helm crest, in a world of 5 cm cubes, seen by an
orthographic game camera at 120 px per metre. Take over the method; take the numbers from the brief.

## Scale and form

- Z up, the character faces −Y, the soles at Z=0. 1.80 m is 72 cells of 2.5 cm.
- The plane X=0 lies on a cell boundary. Give a symmetric part an even width. The half-open interval [a,b) mirrors to
  [−b,−a). Shifting the whole lattice by half a cube to get a centre point breaks the fit with the world.
- At 120 px/m a 5 cm face is about 6 pixels and a 2.5 cm face about 3, before foreshortening. For a hero, an elite or a
  boss the coarse step carries the mass of head, torso and limbs. The fine step is worth it where it gives a new
  silhouette, an opening or a contrasting seam. A large cape reads by its folds and its edge. Even subdivision and a random
  colour for every small cube often give noise. For an ordinary enemy first check that its distinguishing feature can be
  seen at combat distance.

## From boxes to a mesh

1. Describe the source by slot, bone, layer, colour and box bounds.
2. Rasterise into occupied integer cells, with an explicit priority where boxes intersect.
3. Build surfaces per pair (slot, bone). Drop an inner face only when both sides move together and belong to one slot.
4. Keep the caps of joints, the separate silhouettes of removable parts, and the openings for the body that moves inside.
5. On flat areas merge neighbouring coplanar faces of one colour and one weight. Under a weight gradient keep the rows in
   between at the places that bend.
6. If a cube-by-cube mesh was ordered for editing, keep one face on every open side of a cube, also on cloth of one colour.

## Changes that tested the method

| Part | What to do | How the error shows |
|---|---|---|
| Shoulder and pauldron | Set the width of the arm, the height of the joint and the shape of the armour separately. The arm enters the hollow of the dome. For a quarter sphere set the height of every X/Y column by a quarter ellipsoid, steps of 2.5 cm, the lower edge along the perimeter, the upper inner edge at the neck. Take the limit for the lining from the same height map. | Hide the plate and check the pivot, then bring it back and check three views. A shoulder that starts at the lower rim looks hung on. Dark cubes on the silver top show the lining coming through. |
| Helm | Keep the negative space of the T-shaped visor; step the cheeks and the nape inwards at the bottom. Leave a visible dark neck between helm and gorget. | A separate band of neck must read from the front and in profile. A neck bone alone makes no gap. Check a turn of the head. |
| Legs | Measure the cross-section of the main metal and the outer edge separately. When widening outwards, fix the inner bounds and the gap between the legs. | On the knight the shin guard was 15 cm wide, the boot 20 cm. The metal needed 5 cm to reach the edge of the boot, the protruding knee guard 2.5 cm. If the number and the goal disagree, name the measurements and the priority you chose. |
| Emblem and buckle | Draw the pattern in whole cells and check both axes of symmetry. The light centre of the knight's cross takes 2×2 cells. Build a buckle frame from four sides with an opening down to the base. | A single dot is lost at the game camera. Dark paint on a flat gold plate makes no opening. Check the front and an oblique view. |
| Armoured hand | Set the plane of the palm; bring the thumb out on the inner side, towards the grip. In the knight three separate ordinary fingers bend under the handle. For a simple game grip the whole hand may carry one weight, `Hand`. | Check both hands as mirror images, the gaps between the fingers, the handle inside the grip, the direction of the blade. Painted lines can mark the joints, but the silhouette stays a mitten. |
| Cape | If the top melts into the back, move the upper panel along its normal, and adapt the upper attachment and the transition to the next hinge. In the knight the top stands 2.5 cm off the back, and the whole cape is built from separate 2.5 cm cubes. | For "keep the lower part" compare the outer cells, normals, bone assignment and colour below the border. Vertex indices may change after a rebuild. The project compared 1,718 oriented samples of the lower sections. |
| Removable items | One slot is one removable item or one side of the body. The knight has 16 slots, including a body under the visible gaps. For a hero who can be fully undressed model the body under the armour separately. | Switch the slots off one by one. A common shell cut by material often leaves holes when a shoulder or a boot comes off. |
| Weapon | For a separate game sword put the local origin in the middle of the grip and the blade along the agreed axis (+Z in Blender for the knight). Export it as its own file. For a render attach a copy to `RightHand` and check that the point is inside the frame. | Compare both lattices at one length and one scale. On swords 0.90 m long a step of 2.5 cm kept a thin grip, the fuller and the shape of the guard; at 5 cm the grip came out thick and the point square. |

## One palette for the swappable meshes

The first export of the knight had 95 materials. One material per combination of slot and colour gets in the way of reuse and
splits the mesh into surfaces. What worked: one shared matte palette material, metallic 0, roughness 1.

- **Palette.** Use the palette of the project. Without one, [ENDESGA 32](https://lospec.com/palette-list/endesga-32) is a
  good default for this style.
- **Image.** A strip of 32×1. If the brief allows tonal variation, 32×9 with the base palette in the middle row and shades
  from −4 % to +4 % in sRGB. One reproducible hash of the coordinate of the **5 cm** block gives one tone to all its
  visible sides. Gold trims, emblems and small ornaments take the base row: two shades of gold alternating by cell were
  noise at the game camera.
- **UV.** Put all UV corners of a face on the centre of one texel: U=(column+0.5)/width, V=(row+0.5)/height. Use Closest
  (nearest) and pack the image into the GLB. To recolour a part, move the UV of its faces to another swatch.
- **Every mesh needs its UV map.** The Blender exporter wrote a mesh without one as a second copy of the shared material with
  the invalid `texCoord: -1` (seen in 5.2 and 5.3); `audit_glb.py --materials 1` catches it.
- **Check** the sRGB bytes of the image after export, and the filter that is really active in the engine. The lighting of the
  scene changes the look of the final frame.

Vertex colours are the riskier choice for Godot. Godot 4.7.2 read `COLOR_0` in one project but left the use of vertex colours
as albedo switched off in the imported material; Godot 4.8 switched it on for a small test file. The palette with UV worked
in both without extra settings, and 4.8 kept nearest filtering. With another engine version or a manual set-up check the
actual import.

A character on "one material" can still need several draw calls: count the surfaces of all slots, and say that this is an
estimate per pass.
