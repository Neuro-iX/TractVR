import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import vr_menu

UP = [0.0, 1.0, 0.0]


class MenuCentreTest(unittest.TestCase):
    def test_straight_gaze_puts_it_ahead_at_eye_height(self):
        c = vr_menu.menuCentre([1.0, 1.6, 2.0], [0, 0, -1], UP, UP, 0.7)
        for got, want in zip(c, [1.0, 1.6, 1.3]):
            self.assertAlmostEqual(got, want)

    def test_tilted_gaze_keeps_eye_height(self):
        look = [0.0, -0.5, -0.866]
        c = vr_menu.menuCentre([0, 1.6, 0], look, [0, 0.866, -0.5], UP, 0.7)
        self.assertAlmostEqual(c[1], 1.6)
        self.assertAlmostEqual(c[2], -0.7)

    def test_looking_straight_down_uses_the_head_top(self):
        c = vr_menu.menuCentre([0, 1.6, 0], [0, -1, 0], [0, 0, -1], UP, 0.7)
        self.assertAlmostEqual(c[1], 1.6)
        self.assertAlmostEqual(c[2], -0.7)

    def test_looking_straight_up_uses_the_back_of_the_head(self):
        c = vr_menu.menuCentre([0, 1.6, 0], [0, 1, 0], [0, 0, 1], UP, 0.7)
        self.assertAlmostEqual(c[2], -0.7)


if __name__ == "__main__":
    unittest.main()
