import importlib.util
import math
import os
import random
import unittest

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
spec = importlib.util.spec_from_file_location("pinch_dial", os.path.join(_LIB, "pinch_dial.py"))
pd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pd)

EYE = (0.0, 0.0, 0.0)
CENTRE = (0.0, 0.0, -400.0)


def circle(degrees, radius=20.0, clockwise=True, start=90.0):
    sign = -1.0 if clockwise else 1.0
    points = []
    for k in range(int(abs(degrees)) + 1):
        a = math.radians(start + sign * k)
        points.append((CENTRE[0] + radius * math.cos(a), CENTRE[1] + radius * math.sin(a), CENTRE[2]))
    return points


def dial_through(points):
    dial = pd.CircleDial()
    moved = sum(dial.update(p, EYE) for p in points)
    return dial, moved


class CircleDialTest(unittest.TestCase):
    def test_clockwise_circle_seen_from_the_eyes_goes_forward(self):
        dial, moved = dial_through(circle(360))
        self.assertTrue(dial.active)
        self.assertGreater(moved, 0)

    def test_counterclockwise_circle_goes_back(self):
        dial, moved = dial_through(circle(360, clockwise=False))
        self.assertTrue(dial.active)
        self.assertLess(moved, 0)

    def test_one_step_per_thirty_degrees_after_the_start(self):
        dial, moved = dial_through(circle(2 * 360))
        self.assertEqual(moved, pd.steps_for(dial.turn))
        self.assertAlmostEqual(dial.turn, 720.0, delta=30.0)
        self.assertGreaterEqual(moved, 18)

    def test_a_quarter_circle_does_not_start_the_dial(self):
        dial, moved = dial_through(circle(90))
        self.assertFalse(dial.active)
        self.assertEqual(moved, 0)

    def test_a_straight_move_does_not_start_the_dial(self):
        dial, moved = dial_through([(x, 0.0, -400.0) for x in range(0, 200)])
        self.assertFalse(dial.active)
        self.assertAlmostEqual(dial.turn, 0.0, places=6)

    def test_a_hand_held_still_with_tracking_noise_does_not_start_the_dial(self):
        rng = random.Random(0)
        points = [(rng.uniform(-2, 2), rng.uniform(-2, 2), -400.0 + rng.uniform(-2, 2)) for _ in range(2000)]
        dial, moved = dial_through(points)
        self.assertFalse(dial.active)
        self.assertEqual(moved, 0)

    def test_reversing_the_circle_brings_the_slice_back(self):
        forward = circle(360)
        back = circle(360, clockwise=False, start=90.0 - 360.0)
        dial, moved = dial_through(forward + back)
        self.assertLessEqual(abs(moved), 1)


class LineTest(unittest.TestCase):
    def test_samples_start_at_the_hand_and_walk_away_from_the_eye(self):
        samples = pd.line_samples((0, 0, 0), (0, 0, -1), 300, 5)
        self.assertEqual(len(samples), 61)
        self.assertEqual(samples[0], (0, (0.0, 0.0, -1.0)))
        self.assertAlmostEqual(samples[-1][1][2], -301.0)


if __name__ == "__main__":
    unittest.main()
