# Profiles

Each profile defines the skeleton template, mandatory motions (test poses / sweeps) and typical concept errors.

In every profile the `root` bone stands upright on the ground between the contacts, without roll. A root lying along the ground made Godot read a 90° turn of root motion about the wrong axis; correcting it later changes every clip.

**walker** — sub-types biped, reverse-joint (digitigrade), quad, hexapod.
- Skeleton: root → pelvis → torso (twist) → arms/weapon mounts, head/cockpit; legs hip (3 DOF) → knee → ankle (2 DOF) → toes optional.
- Motions: stride both sides, crouch with flat feet, step-up (one leg raised ~0.5 m), full torso twist sweep, arms raised/forward.
- Ground check on; support margin in every pose.
- Trial gait, when the game will animate the walker: before detailing key one rough walk cycle on the blockout from a script, and a run when the game has one, at the game's speed. Run it through `clips` in `validate.py`, and read off the joint ranges and the leg reach it needs. Static poses miss both, and on a finished model a changed hip or limit costs the unwrap and the LODs. The cycle is a test, not a deliverable: before export remove the action and its `clips` entry.
- Typical errors: knees that cannot bend past ~20°, thigh armour fused to the pelvis, flat single-plate feet on a heavy machine, decorative gears, arms that collide with the torso when it twists.

**tracked** — tanks, tracked artillery, APCs.
- Skeleton: root → hull → turret (yaw) → mantlet/gun (pitch); road wheels and sprockets as bones (spin, suspension travel).
- Motions: full turret sweep 360° at max depression and max elevation (two sweeps with a base `pose` holding the gun), suspension compression per side (test poses with `loc` on the wheel bones).
- Tracks: separate part on the hull, UV-scroll friendly; wheels touch the track run.
- Typical errors: gun hitting the hull or engine deck when traversing at depression, turret wider than the ring allows, wheels floating above the track.

**wheeled** — trucks, buggies, wheeled APCs.
- Skeleton: root → body → axles/wheel hubs (spin, steer on steering axles, suspension travel) → turret if any.
- Motions: full steering lock both sides with suspension compressed (test poses combining `rot` and `loc`), turret sweep.
- Typical errors: wheels clipping fenders at lock, no visible suspension, wheels too small for the mass.

**hover** — hovercraft, hover tanks.
- Skeleton: root → body → fans/nozzles (tilt) → turret.
- Ground check off (the profile default; `ground_check` in the spec overrides it); test nozzle tilt range with sweeps. Skirt clearance is not checked by `validate.py`: measure it in a side render and record it in the review.
- Typical errors: no visible lift source, nozzles that cannot tilt.

**rotorcraft** — helicopters, gunships.
- Skeleton: root → fuselage → main rotor hub (spin) → blades; tail rotor; landing gear (optional retract); weapon pylons.
- Motions: rotor sweep (blade clearance from tail boom and pylons, with flapping angle), gear down.
- Ground check only in a gear-down pose: `ground_check_poses: [gear_down]`.
- Typical errors: blades intersecting the tail boom, pylons inside the rotor disc, landing gear that cannot carry the mass.

**fixed_wing** — aircraft, VTOL, aerodyne dropships.
- Skeleton: root → fuselage → control surfaces (ailerons, elevators, rudder), VTOL nacelles (tilt), gear, bay doors.
- Motions: control surface extremes, nacelle tilt full range, gear down, bay doors open.
- Typical errors: nacelles colliding with wings when tilted, gear doors larger than their bays.

**static** — turrets, emplacements, towers.
- Skeleton: root → base → yaw ring → pitch cradle → barrels.
- Motions: full yaw sweep at min and max pitch (two sweeps with a base `pose` on the pitch cradle).
- Typical errors: barrels hitting the base at depression, no ammo feed or power access where the user wants them shown (`concept.md`).
