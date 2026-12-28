# Rig, library clips and movement

Contents: [Pivots and weights](#pivots-and-weights) · [Bone names](#bone-names) · [Moving clips](#moving-clips) ·
[Cape and tabard](#cape-and-tabard)

The worked example is the knight of `modeling.md`.

## Pivots and weights

Place the joints by the body inside the armour. The head turns above the neck; the head of the upper arm lies inside the
upper part of the pauldron. Fix its position relative to the clavicle and the outer plate. Raise or lower a test arm with
the pauldron hidden. After moving a pivot update the bind pose and bake the dependent clips again.

Pauldron variants that worked:

- a rigid weight on the clavicle;
- its own bone with the same centre and a part of the local rotation of `Arm`. An early build used a share of 0.4, through a
  Copy Rotation constraint.

Bake the effect of Blender constraints when exporting GLB, if the result depends on them. In the exported movement check that
the centre of the pauldron bone and the shoulder joint coincide.

Rigid plates and gauntlets normally get weight 1.0 on one bone. On the torso change the weights of Spine, Spine1 and Spine2
smoothly with height. A universal smooth skin on armour bends the corners of the plates and can stretch a skirt between the legs.

## Bone names

A retargeter needs the right names and parents. The knight's trunk is Hips → Spine → Spine1 → Spine2 → Neck → Head →
HeadTop_End. From Spine2 go Left/RightShoulder → Arm → ForeArm → Hand, from Hips Left/RightUpLeg → Leg → Foot → ToeBase →
Toe_End. The humanoid bones carry the Mixamo prefix `mixamorig:`. Fingers in the geometry need no bones when the task asks for
a fixed grip. Design a full finger rig for the gestures that are required.

Godot replaces the colon: `mixamorig:Hips` arrives as `mixamorig_Hips`, and a clip `Slash/Up` as `Slash_Up` (Godot 4.8). Use
the names of the import in code and attachments, or drop the prefix before export.

## Moving clips

If the project has a local FBX library, look there and in its index first: walk, run, slash and crouch are often already there. The
token file of a clip service, its contents and the source clips are not part of a deliverable. Use sources the user has
authorised, within the task.

1. Match bones by purpose. Take into account the rest matrices of both armatures, the rotation of the objects and different
   bone rolls.
2. Extract the world delta of the source bone's rotation from its bind pose, rebuild the target rotation, and convert it into
   the local basis of the target bone through its already posed parent. Copying quaternion channels directly can turn the hands
   around or push the arms into the body.
3. Scale the movement of the pelvis by the ratio of hip heights.
4. When a T-pose meets a rest pose with lowered arms, check the direction of upper arm, forearm and palm in a real phase of the
   step. The first knight needed an explicit correction from the T-pose to the anatomical direction of the arm in the bind pose.

Then check the result:

- **In-place loops, if ordered:** remove the horizontal travel of the pelvis, keep the sway and the vertical part. With root
  motion keep the trajectory as the engine needs it.
- **Loops:** compare first and last frame, the speed at the seam, the movement of the foot relative to the pelvis, and the
  support by the geometry of the sole. Allow for the flight phase of a run when calibrating the support.
- **A strike or a held pose** has no general duty to close as a loop.

## Cape and tabard

The knight's chain Spine2 → Cape1 → Cape2 → Cape3 passes through the upper attachment and the real folds of the sections.
TabardFront and TabardBack start at the belt and have Hips as parent. A rigid panel on the chest bone went horizontal in a deep
crouch; a skirt weighted to both legs stretched in a lunge. Own bones give control points. An ordinary Mixamo FBX has no such
channels: without extra movement the panels keep inheriting the pose of their parents.

For clips that are known in advance:

1. Transfer the main movement. For every frame compute the position of the attachments, the long direction of the body, the
   knees, the feet and the approximate level of the floor.
2. Along the chain, choose for every section the angle with the smallest deviation at which the panel passes behind or in front of
   the body volumes concerned. Test several points along the section. Compute the front and the back panel separately. Update the
   matrices after setting the parent.
3. Convert the orientations into local rotations, keep the sign of the quaternions continuous, smooth abrupt starts of the
   correction, and test the clearances again after smoothing. Save keys on the extra bones in every exported track.
4. Check at least a step with the leg forward, the extreme turn of the shoulders in a strike, and the lowest pose. Measure the height
   of the lowest point of the cape against the lower sole, and the largest rotation between frames. Look separately at
   penetration on the sides and at the knees. Clearance of the hem alone does not prove that nothing intersects.

New clips and the transitions of the engine need their own secondary pass, a simulation in the game, or a new baked correction.
The round with the knight covered 128 whole frames of three local actions, and its deep crouch was an almost still hold. That
result holds for those clips and poses only.
