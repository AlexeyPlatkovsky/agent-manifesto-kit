# Body, hands, feet and joints

## Rigid parts or one skin

- Hard or segmented figures: separate closed parts, origin at the joint, rounded ends that stay inside the socket over the whole
  range of the movement.
- Skin that bends: one continuous mesh with loops at shoulders, elbows, hips, knees and wrists. Overlapping limb solids hide pits;
  look at the shoulder and the armpit from the front, side, back and with the arm raised.
- Leave the approved head alone when the body is too large for it: change the body.

## Joints decide pivots

Take pivots from `landmarks_3d` in `trace.json`, not from the centre of a part. Test them:

```sh
blender -b --factory-startup model.blend --python-exit-code 1 --python mesh_report.py -- \
  --origins UpperArm.L=shoulder.L,Forearm.L=elbow.L,Thigh.L=hip.L --trace study/trace.json --tol-mm 10
```

The report says how many axes were tested; two means that the depth was assumed. Then turn each part to both ends of its range and
render it with the outline cameras: gaps at the joint mean a wrong pivot or a socket that is too small.

## Neck seam

Head and body share one loop: same coordinates, order and skin weights. Put the seam below the visible shape of the head. Check the
open edge of each part and a welded test copy, and turn the head: a seam without a gap in the rest pose proves little.

## Hands

- Mitten: palm, one softly rounded block for four fingers, a separate thumb that branches from the palm. No pointed middle finger,
  no oversized or widely spread thumb. Two bend segments for the block and two for the thumb are a useful start.
- Fingers: check order and length of the knuckles, a clear gap between thumb and fingers, and the direction of the palm.
- Check the thumb side on both hands in the pose of the sheet. "Up" depends on the pose, so work in the hand's own axes.
- To turn a welded hand by half a turn: rotate it in the local frame of the arm and reconnect the wrist ring with an offset of half
  its vertices; the old bridge would twist into a bow tie. Turn the bones (head, tail, roll) with it and check normals and weights.
- A grip is proven only with the real handle in it, seen from both sides, with the thumb opposite.

## Feet

- Human: the lower leg meets the heel, the heel stands out behind the ankle, the instep slopes into a low toe box. A heel that is too
  far forward reads as a hoof.
- Animal: paw, hock and true heel are different points; trace each. Many animals stand on their toes with the heel high above the ground.
- The sole lies on Z 0; `mesh_report.py` prints the lowest point.

## Poses

Test the poses the task needs: rest, arms down, reach overhead, grip, squat, head turn; for a creature the ends of its stride, the tail
and the open jaw. A raised arm usually needs the collarbone to move. Held poses do not prove the transitions between them. Keep a
failing pose in the report; do not replace it with a milder one.
