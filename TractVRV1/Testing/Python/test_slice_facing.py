import importlib.util
import math
import os
import unittest

_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib", "slice_facing.py")
_SPEC = importlib.util.spec_from_file_location("slice_facing", _PATH)
sf = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(sf)

UP = (0.0, 0.0, 1.0)
IDENTITY = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def rotation(axis, degrees):
    n = math.sqrt(sum(a * a for a in axis))
    x, y, z = (a / n for a in axis)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    t = 1 - c
    return ((t * x * x + c, t * x * y - s * z, t * x * z + s * y),
            (t * x * y + s * z, t * y * y + c, t * y * z - s * x),
            (t * x * z - s * y, t * y * z + s * x, t * z * z + c))


def compose(a, b):
    return tuple(tuple(sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)) for r in range(3))


def column(m, axis):
    return (m[0][axis], m[1][axis], m[2][axis])


class FacingTest(unittest.TestCase):
    def assertVector(self, actual, expected):
        for a, e in zip(actual, expected):
            self.assertAlmostEqual(a, e, places=6)

    def turned(self, plane, start, head, centre=(0.0, 0.0, 0.0)):
        rot = sf.facingRotation(plane, start, centre, head, UP)
        return compose(rot, start)

    def test_coronal_tilted_ends_vertical_facing_head_superior_up(self):
        start = compose(rotation((0.6, 0.0, 0.8), 70), rotation((0, 0, 1), 30))
        head = (0.3, -2.0, 1.5)
        end = self.turned("Coronal", start, head)
        normal = column(end, 1)
        self.assertAlmostEqual(normal[2], 0.0, places=6)
        toHead = (0.3, -2.0, 0.0)
        length = math.hypot(*toHead)
        side = 1 if sum(a * b for a, b in zip(column(start, 1), head)) >= 0 else -1
        self.assertVector([side * x for x in normal], [x / length for x in toHead])
        self.assertVector(column(end, 2), UP)

    def test_closer_face_stays_toward_head(self):
        start = rotation((0, 0, 1), 30)
        head = (0.0, -2.0, 0.0)
        end = self.turned("Coronal", start, head)
        self.assertVector(column(end, 1), (0.0, 1.0, 0.0))

    def test_sagittal_left_right_axis_is_level(self):
        start = rotation((1.0, 1.0, 0.0), 40)
        end = self.turned("Sagittal", start, (2.0, 1.0, 0.7))
        self.assertAlmostEqual(column(end, 1)[2], 0.0, places=6)
        self.assertVector(column(end, 2), UP)

    def test_axial_keeps_posterior_up_when_it_was_closer_to_up(self):
        start = rotation((1, 0, 0), -60)
        self.assertLess(column(start, 1)[2], 0)
        end = self.turned("Axial", start, (0.0, -2.0, 0.5))
        self.assertVector(column(end, 1), (0.0, 0.0, -1.0))

    def test_axial_keeps_anterior_up_when_it_was_closer_to_up(self):
        start = rotation((1, 0, 0), 60)
        end = self.turned("Axial", start, (0.0, -2.0, 0.5))
        self.assertVector(column(end, 1), UP)

    def test_flat_axial_raises_far_edge_and_keeps_upper_face(self):
        end = self.turned("Axial", IDENTITY, (0.0, -2.0, 1.0))
        self.assertVector(column(end, 1), UP)
        self.assertVector(column(end, 2), (0.0, -1.0, 0.0))

    def test_flat_axial_seen_from_the_front_raises_posterior(self):
        end = self.turned("Axial", IDENTITY, (0.0, 2.0, 1.0))
        self.assertVector(column(end, 1), (0.0, 0.0, -1.0))
        self.assertVector(column(end, 2), (0.0, 1.0, 0.0))

    def test_second_click_flips_to_the_other_side(self):
        head = (0.5, -2.0, 0.8)
        first = self.turned("Coronal", rotation((1, 1, 1), 50), head)
        second = self.turned("Coronal", first, head)
        self.assertVector(column(second, 1), [-x for x in column(first, 1)])
        self.assertVector(column(second, 2), UP)

    def test_other_side_turns_half_about_up_at_any_length(self):
        turn = sf.halfTurn(tuple(2 * u for u in UP))
        self.assertVector(sf.apply(turn, UP), UP)
        side = (1.0, 0.0, 0.0) if abs(UP[0]) < 0.5 else (0.0, 1.0, 0.0)
        self.assertVector(sf.apply(turn, side), [-x for x in side])
        self.assertIsNone(sf.halfTurn((0.0, 0.0, 0.0)))

    def test_rotation_is_proper(self):
        rot = sf.facingRotation("Sagittal", rotation((0.2, 0.9, 0.4), 77), (0, 0, 0), (1.0, -1.0, 0.3), UP)
        det = sum(rot[0][i] * (rot[1][(i + 1) % 3] * rot[2][(i + 2) % 3] - rot[1][(i + 2) % 3] * rot[2][(i + 1) % 3]) for i in range(3))
        self.assertAlmostEqual(det, 1.0, places=6)

    def test_head_straight_above_uses_current_facing(self):
        start = rotation((1, 0, 0), 30)
        rot = sf.facingRotation("Coronal", start, (0, 0, 0), (0.0, 0.0, 3.0), UP)
        self.assertIsNotNone(rot)


class EyeSideTest(unittest.TestCase):
    def test_normal_points_toward_the_eye(self):
        self.assertEqual(sf.eyeSideNormal((0, 0, 0), (0, 0, 2), (0, 0, 5)), (0.0, 0.0, 1.0))
        self.assertEqual(sf.eyeSideNormal((0, 0, 0), (0, 0, 2), (1, 0, -5)), (-0.0, -0.0, -1.0))

    def test_degenerate_normal_gives_no_plane(self):
        self.assertIsNone(sf.eyeSideNormal((0, 0, 0), (0, 0, 0), (0, 0, 5)))


if __name__ == "__main__":
    unittest.main()
