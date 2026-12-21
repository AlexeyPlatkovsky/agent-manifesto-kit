"""NumPy-only tests of realistic-reference-blender's algorithms.py. No Blender needed."""
import runpy
import sys
import unittest

import numpy as np

helpers = runpy.run_path(sys.argv.pop(1))
resample_profile = helpers["resample_profile"]
reduce_normals = helpers["reduce_normals"]
two_link_joint = helpers["two_link_joint"]
contact_offset = helpers["contact_offset"]


class ResampleProfile(unittest.TestCase):
    def test_equal_arc_steps_keep_both_ends(self):
        # An L of lengths 3 and 1, with a repeated vertex.
        out = resample_profile([(0, 0), (3, 0), (3, 0), (3, 1)], 5)
        np.testing.assert_allclose(out, [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1)])

    def test_rejects_degenerate_input(self):
        for points, count in (([(0, 0)], 3), ([(0, 0), (1, 0)], 1), ([(2, 2), (2, 2)], 3)):
            with self.subTest(points=points, count=count), self.assertRaises(ValueError):
                resample_profile(points, count)


class ReduceNormals(unittest.TestCase):
    def test_filters_and_restores_unit_length(self):
        x, y = (1, .5, .5), (.5, 1, .5)
        out = reduce_normals([[x, y], [x, y]], 2)
        self.assertEqual(out.shape, (1, 1, 3))
        np.testing.assert_allclose(out[0, 0] * 2 - 1, (2 ** -.5, 2 ** -.5, 0), atol=1e-6)

    def test_cancelling_normals_fall_back_to_flat(self):
        x, minus_x = (1, .5, .5), (0, .5, .5)
        out = reduce_normals([[x, minus_x], [x, minus_x]], 2)
        np.testing.assert_allclose(out[0, 0], (.5, .5, 1))

    def test_rejects_bad_shapes_and_factors(self):
        for data, factor in ((np.zeros((3, 4, 3)), 2), (np.zeros((4, 4, 4)), 2), (np.zeros((4, 4, 3)), 0)):
            with self.subTest(shape=data.shape, factor=factor), self.assertRaises(ValueError):
                reduce_normals(data, factor)


class TwoLinkJoint(unittest.TestCase):
    def test_reachable_target_keeps_lengths_and_bends_towards_the_pole(self):
        base, target = np.array((0., 0, 0)), np.array((6., 0, 0))
        joint = two_link_joint(base, target, (3, 0, 10), 5, 5)
        np.testing.assert_allclose(joint, (3, 0, 4))
        unequal = two_link_joint(base, target, (0, -1, 0), 5, 3)
        self.assertAlmostEqual(np.linalg.norm(unequal - base), 5)
        self.assertAlmostEqual(np.linalg.norm(unequal - target), 3)
        self.assertLess(unequal[1], 0)

    def test_fully_stretched_chain_is_straight(self):
        np.testing.assert_allclose(two_link_joint((0, 0, 0), (0, 0, 5), (1, 0, 0), 3, 2), (0, 0, 3))

    def test_rejects_unreachable_targets_and_useless_poles(self):
        cases = {
            "too far": ((0, 0, 0), (11, 0, 0), (0, 1, 0), 5, 5),
            "too close": ((0, 0, 0), (1, 0, 0), (0, 1, 0), 5, 2),
            "coincident": ((0, 0, 0), (0, 0, 0), (0, 1, 0), 5, 5),
            "zero length": ((0, 0, 0), (5, 0, 0), (0, 1, 0), 0, 5),
            "pole on axis": ((0, 0, 0), (6, 0, 0), (9, 0, 0), 5, 5),
        }
        for label, args in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                two_link_joint(*args)


class ContactOffset(unittest.TestCase):
    travel = np.array((0., 2, 0))
    lift = np.array((0., 0, .5))

    def test_planted_foot_does_not_slide_in_the_world(self):
        # Root travel plus the returned offset is the world position of the contact.
        for phase in np.linspace(0, .6, 13):
            offset, planted = contact_offset(phase, .6, self.travel, self.lift)
            self.assertTrue(planted)
            np.testing.assert_allclose(offset + phase * self.travel, .3 * self.travel, atol=1e-12)

    def test_swing_lifts_and_closes_the_loop(self):
        offset, planted = contact_offset(.8, .6, self.travel, self.lift)
        self.assertFalse(planted)
        self.assertAlmostEqual(offset[2], .5)
        start, _ = contact_offset(0, .6, self.travel, self.lift)
        end, _ = contact_offset(1 - 1e-9, .6, self.travel, self.lift)
        np.testing.assert_allclose(end, start, atol=1e-6)
        np.testing.assert_allclose(contact_offset(2.25, .6, self.travel, self.lift)[0],
                                   contact_offset(.25, .6, self.travel, self.lift)[0])

    def test_rejects_stance_outside_the_cycle(self):
        for stance in (0, 1, -.1, 1.5):
            with self.subTest(stance=stance), self.assertRaises(ValueError):
                contact_offset(0, stance, self.travel, self.lift)


if __name__ == "__main__":
    unittest.main()
