import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import input_source as src

FWD = (0.0, 0.0, -1.0)
BOTH_HANDS = {"left": src.HANDS, "right": src.HANDS}
BOTH_REMOTES = {"left": src.REMOTES, "right": src.REMOTES}


class EventTest(unittest.TestCase):
    def test_starts_in_hands_mode(self):
        self.assertEqual(src.InputSources().mode, BOTH_HANDS)

    def test_one_remote_button_switches_both_hands(self):
        s = src.InputSources()
        self.assertTrue(s.onEvent("RightGripClickEvent", 0.0))
        self.assertEqual(s.mode, BOTH_REMOTES)

    def test_a_pinch_soon_after_a_remote_press_keeps_remotes(self):
        s = src.InputSources()
        s.onEvent("LeftTriggerClickEvent", 0.0)
        self.assertFalse(s.onEvent("RightSystemClickEvent", 4.9))
        self.assertEqual(s.mode, BOTH_REMOTES)

    def test_a_pinch_after_5_s_without_remote_press_switches_both_to_hands(self):
        s = src.InputSources()
        s.onEvent("RightButton1ClickEvent", 0.0)
        self.assertTrue(s.onEvent("RightSystemClickEvent", 5.0))
        self.assertEqual(s.mode, BOTH_HANDS)

    def test_each_remote_press_restarts_the_pinch_wait(self):
        s = src.InputSources()
        s.onEvent("RightButton1ClickEvent", 0.0)
        s.onEvent("LeftThumbstickEvent", 3.0)
        self.assertFalse(s.onEvent("RightSystemClickEvent", 7.0))
        self.assertTrue(s.onEvent("RightSystemClickEvent", 8.0))

    def test_left_menu_click_is_ambiguous(self):
        s = src.InputSources()
        s.onEvent("LeftGripClickEvent", 0.0)
        self.assertFalse(s.onEvent("LeftMenuClickEvent", 9.0))
        self.assertEqual(s.mode, BOTH_REMOTES)
        s = src.InputSources()
        self.assertFalse(s.onEvent("LeftMenuClickEvent", 0.0))
        self.assertEqual(s.mode, BOTH_HANDS)

    def test_repeat_event_reports_no_change(self):
        s = src.InputSources()
        s.onEvent("LeftThumbstickEvent", 0.0)
        self.assertFalse(s.onEvent("RightTriggerClickEvent", 0.1))


class StillnessTest(unittest.TestCase):
    def remotes(self, *names):
        s = src.InputSources()
        for name in names or ("RightGripClickEvent",):
            s.onEvent(name, 0.0)
        return s

    def test_still_for_5_s_goes_to_hands(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        self.assertFalse(s.onPose("right", (1, 0, 0), FWD, 4.9))
        self.assertTrue(s.onPose("right", (1, 1, 0), FWD, 5.0))
        self.assertEqual(s.mode, BOTH_HANDS)

    def test_a_move_restarts_the_wait(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        s.onPose("right", (6, 0, 0), FWD, 3.0)
        self.assertFalse(s.onPose("right", (6, 0, 0), FWD, 7.0))
        self.assertTrue(s.onPose("right", (6, 0, 0), FWD, 8.0))

    def test_a_turn_restarts_the_wait(self):
        s = self.remotes()
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        s.onPose("right", (0, 0, 0), (0.0, 0.1, -1.0), 3.0)
        self.assertFalse(s.onPose("right", (0, 0, 0), (0.0, 0.1, -1.0), 7.0))

    def test_a_moving_bare_hand_on_the_other_side_does_not_hold_remotes(self):
        s = self.remotes()
        self.assertEqual(s.watchedSides(), ("right",))
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        self.assertTrue(s.onPose("right", (0, 0, 0), FWD, 5.0))

    def test_both_used_remotes_must_rest(self):
        s = self.remotes("RightGripClickEvent", "LeftTriggerClickEvent")
        s.onPose("right", (0, 0, 0), FWD, 0.0)
        s.onPose("left", (0, 0, 0), FWD, 0.0)
        s.onPose("left", (50, 0, 0), FWD, 2.0)
        self.assertFalse(s.onPose("right", (0, 0, 0), FWD, 5.0))
        self.assertEqual(s.mode, BOTH_REMOTES)
        self.assertTrue(s.onPose("left", (50, 0, 0), FWD, 7.0))

    def test_hands_mode_ignores_poses(self):
        s = src.InputSources()
        s.onPose("left", (0, 0, 0), FWD, 0.0)
        self.assertFalse(s.onPose("left", (0, 0, 0), FWD, 9.0))

    def test_checks_only_in_remotes_mode_and_twice_a_second(self):
        s = src.InputSources()
        self.assertFalse(s.checkDue(0.0))
        s.onEvent("LeftGripClickEvent", 0.0)
        self.assertTrue(s.checkDue(0.0))
        self.assertFalse(s.checkDue(0.4))
        self.assertTrue(s.checkDue(0.5))


if __name__ == "__main__":
    unittest.main()
