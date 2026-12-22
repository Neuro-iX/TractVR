import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import input_source as src

FWD = (0.0, 0.0, -1.0)


class EventTest(unittest.TestCase):
    def test_starts_in_hands_mode(self):
        self.assertEqual(src.InputSources().mode, {"left": src.HANDS, "right": src.HANDS})

    def test_remote_button_switches_only_its_hand(self):
        s = src.InputSources()
        self.assertEqual(s.onEvent("RightGripClickEvent"), "right")
        self.assertEqual(s.mode, {"left": src.HANDS, "right": src.REMOTES})

    def test_right_pinch_switches_back_at_once(self):
        s = src.InputSources()
        s.onEvent("RightButton1ClickEvent")
        self.assertEqual(s.onEvent("RightSystemClickEvent"), "right")
        self.assertEqual(s.mode["right"], src.HANDS)

    def test_left_menu_click_is_ambiguous(self):
        s = src.InputSources()
        s.onEvent("LeftGripClickEvent")
        self.assertIsNone(s.onEvent("LeftMenuClickEvent"))
        self.assertEqual(s.mode["left"], src.REMOTES)

    def test_repeat_event_reports_no_change(self):
        s = src.InputSources()
        s.onEvent("LeftThumbstickEvent")
        self.assertIsNone(s.onEvent("LeftTriggerEvent"))


class StillnessTest(unittest.TestCase):
    def remotes(self):
        s = src.InputSources()
        s.onEvent("RightGripClickEvent")
        return s

    def test_still_for_5_s_goes_to_hands(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        self.assertIsNone(s.onPose("right", (1, 0, 0), FWD, 4.9))
        self.assertEqual(s.onPose("right", (1, 1, 0), FWD, 5.0), "right")

    def test_a_move_restarts_the_wait(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        s.onPose("right", (6, 0, 0), FWD, 3.0)
        self.assertIsNone(s.onPose("right", (6, 0, 0), FWD, 7.0))
        self.assertEqual(s.onPose("right", (6, 0, 0), FWD, 8.0), "right")

    def test_a_turn_restarts_the_wait(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        s.onPose("right", (0, 0, 0), (0.0, 0.1, -1.0), 3.0)
        self.assertIsNone(s.onPose("right", (0, 0, 0), (0.0, 0.1, -1.0), 7.0))

    def test_hands_mode_ignores_poses(self):
        s = src.InputSources()
        s.onPose("left", (0, 0, 0), FWD, 0.0)
        self.assertIsNone(s.onPose("left", (0, 0, 0), FWD, 9.0))

    def test_checks_only_while_a_hand_holds_remotes_and_twice_a_second(self):
        s = src.InputSources()
        self.assertFalse(s.checkDue(0.0))
        s.onEvent("LeftGripClickEvent")
        self.assertTrue(s.checkDue(0.0))
        self.assertFalse(s.checkDue(0.4))
        self.assertTrue(s.checkDue(0.5))


if __name__ == "__main__":
    unittest.main()
