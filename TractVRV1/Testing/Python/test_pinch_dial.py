import importlib.util
import math
import os
import unittest

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
spec = importlib.util.spec_from_file_location("pinch_dial", os.path.join(_LIB, "pinch_dial.py"))
pd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pd)

FORWARD = (0.0, 0.0, -1.0)


def up_turned_right(deg):
    r = math.radians(deg)
    return (math.sin(r), math.cos(r), 0.0)


def dial_to(dial, angles):
    return sum(dial.update(up_turned_right(a), FORWARD) for a in angles)


class RollTest(unittest.TestCase):
    def test_turn_to_the_right_is_positive(self):
        self.assertAlmostEqual(pd.roll_deg(up_turned_right(0), up_turned_right(30), FORWARD), 30.0, places=6)

    def test_turn_to_the_left_is_negative(self):
        self.assertAlmostEqual(pd.roll_deg(up_turned_right(0), up_turned_right(-30), FORWARD), -30.0, places=6)

    def test_pointing_change_alone_is_no_turn(self):
        self.assertAlmostEqual(pd.roll_deg((0, 1, 0), (0, 1, 0), (0.3, 0.0, -1.0)), 0.0, places=6)


class DialTest(unittest.TestCase):
    def test_no_step_under_the_start_threshold(self):
        dial = pd.PinchDial(up_turned_right(0))
        self.assertEqual(dial_to(dial, range(0, 15)), 0)
        self.assertFalse(dial.active)

    def test_one_step_per_five_degrees_after_the_threshold(self):
        dial = pd.PinchDial(up_turned_right(0))
        self.assertEqual(dial_to(dial, range(0, 41, 2)), 5)
        self.assertTrue(dial.active)

    def test_turning_back_returns_the_slice(self):
        dial = pd.PinchDial(up_turned_right(0))
        moved = dial_to(dial, list(range(0, 41, 2)) + list(range(40, -27, -2)))
        self.assertEqual(moved, -2)
        self.assertTrue(dial.active)

    def test_turn_past_half_a_circle_keeps_counting(self):
        dial = pd.PinchDial(up_turned_right(0))
        self.assertEqual(dial_to(dial, range(0, 241, 10)), int((240 - 15) // 5))


class LineTest(unittest.TestCase):
    def test_samples_start_at_the_hand_and_walk_away_from_the_eye(self):
        samples = pd.line_samples((0, 0, 0), (0, 0, -1), 300, 5)
        self.assertEqual(len(samples), 61)
        self.assertEqual(samples[0], (0, (0.0, 0.0, -1.0)))
        self.assertAlmostEqual(samples[-1][1][2], -301.0)


if __name__ == "__main__":
    unittest.main()
