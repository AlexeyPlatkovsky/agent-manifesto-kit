# Production decisions

## Fidelity checks

Record reference width and height, normalized positions (x / width, y / height), projected subject bounds and visible anchors. Match framing without cropping evidence. Compare the rendered and reference anchors in the same crop. Normalize errors by subject diagonal. A large shared directional offset suggests camera error. A localized error suggests geometry. A good match in only one view calls for a depth check. Do not treat an unseen side as measured.

For skin or soft tissue use plausible layer scale and deformation, subtle color variation and separate wet interfaces. For feathers or fur inspect growth direction, clumping and transitions at joints. For glass model interfaces and verify refraction through thickness. For manufactured objects set bevel size physically, preserve planar highlights and inspect clearances in exploded or rotated views. Avoid exaggerated wear.

## Transfer

1. Work on matched master and target copies in the same bind space. Apply consistent transforms. Fix face orientation, UV flips, overlap and hard-edge seams. Decide final triangulation before baking tangent normals.
2. For regular source surfaces resample rings by arc length, retaining UV correspondence. Project source fibers into the atlas using their roots, tips, radius and pigment. For arbitrary meshes use Cycles selected-to-active, high sources selected and target active, with an active image texture node for each target material. Separate nearby parts or bake by matched names. Test cage distances against thin parts and concavities.
3. Bake albedo without direct or indirect lighting, or route the requested channel through emission on a temporary material. Bake tangent-space normals with +Y for glTF. Use sRGB for base color, Non-Color for data. Pack occlusion, roughness and metalness into RGB only when supported by the destination shader. Re-normalize filtered normal vectors. Check padding at small mip levels. Inspect cutout edges against light and dark backgrounds.
4. Budget GPU memory separately from compressed disk size. A 2048-square RGBA8 map takes 16 MiB before mipmaps. Reduce low-frequency maps first. Check overdraw from transparent layers. Compare deformation, backlit outline, surface response and contact shadows in motion.

## Motion

For a planted walk with period N frames at F frames/s and travel D per cycle, forward speed is D × F / N. Key frames 1 through N+1, display frames 1 through N. Repeat translations with offset for forward travel. Subtract travel for the stationary version. Measure slip against the first point of each stance interval. When checking the stationary clip, restore virtual travel first. Compare rotations after removing root motion. Check angular velocity and contact transitions on either side of the seam.

For two-link IK choose a pole from the rest knee, verify reach between the difference and sum of link lengths, and solve the triangle in that plane. Move a target or update stance before clamping unreachable poses. For multiple legs stagger recovery according to the animal. For mechanical assemblies constrain axes, angular range and clearance. For soft parts inspect volume loss, twisting and corrective shapes. Use subframe samples for fast contacts.
