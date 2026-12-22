import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import input_hook as ih
from TractVRV1Lib import keyboard_mouse as km


class HeldAxesTest(unittest.TestCase):
    def test_wasd_fly_and_arrows_turn(self):
        fly, turn, roll = km.heldAxes({"w", "d", "left"}, menuOpen=False)
        self.assertEqual(fly, (1.0, 1.0))
        self.assertEqual(turn, (-1.0, 0.0))
        self.assertIsNone(roll)

    def test_opposite_keys_cancel(self):
        fly, turn, _ = km.heldAxes({"w", "s", "up", "down"}, menuOpen=False)
        self.assertEqual(fly, (0.0, 0.0))
        self.assertEqual(turn, (0.0, 0.0))

    def test_q_and_e_roll_with_the_menu_closed_only(self):
        _, turn, roll = km.heldAxes({"e", "up"}, menuOpen=False)
        self.assertEqual((turn, roll), ((1.0, 0.0), True))
        _, turn, roll = km.heldAxes({"q", "up"}, menuOpen=True)
        self.assertEqual((turn, roll), ((0.0, 1.0), None))


class EventActionTest(unittest.TestCase):
    def act(self, line, held=(), menuOpen=False):
        return km.eventAction(line, set(held), menuOpen)

    def test_keys_with_the_menu_closed(self):
        self.assertEqual(self.act("down m"), (km.MENU, None))
        self.assertEqual(self.act("down space"), (km.VOICE_TOGGLE, None))
        self.assertEqual(self.act("up space"), (None, None))
        self.assertEqual(self.act("down pageup"), (km.SLICE_ON, 1))
        self.assertEqual(self.act("up pagedown"), (km.SLICE_OFF, -1))
        self.assertEqual(self.act("down plus"), (km.GROW, None))
        self.assertEqual(self.act("down minus"), (km.SHRINK, None))
        self.assertEqual(self.act("down t"), (km.CYCLE_TOOL, None))
        self.assertEqual(self.act("down c"), (km.RECENTRE, None))
        self.assertEqual(self.act("down f"), (km.FACE, None))
        self.assertEqual(self.act("down enter"), (None, None))
        self.assertEqual(self.act("down esc"), (None, None))

    def test_ctrl_z_undoes_and_z_alone_does_nothing(self):
        self.assertEqual(self.act("down z", {"ctrl"}), (km.UNDO, None))
        self.assertEqual(self.act("down z"), (None, None))

    def test_mouse_with_the_menu_closed(self):
        self.assertEqual(self.act(ih.LEFT_CLICK), (km.UPDATE_FIBER, None))
        self.assertEqual(self.act(ih.RIGHT_CLICK), (km.SELECTION, None))
        self.assertEqual(self.act(ih.WHEEL_UP), (km.SLICE_UP, None))
        self.assertEqual(self.act(ih.WHEEL_DOWN), (km.SLICE_DOWN, None))
        self.assertEqual(self.act(ih.MIDDLE_CLICK), (km.CENTRE_TOOL, None))

    def test_menu_open(self):
        self.assertEqual(self.act(ih.LEFT_CLICK, menuOpen=True), (km.PICK, None))
        self.assertEqual(self.act(ih.RIGHT_CLICK, menuOpen=True), (km.BACK, None))
        self.assertEqual(self.act(ih.WHEEL_UP, menuOpen=True), (km.MENU_UP, None))
        self.assertEqual(self.act("down enter", menuOpen=True), (km.PICK, None))
        self.assertEqual(self.act("down esc", menuOpen=True), (km.CLOSE_MENU, None))
        self.assertEqual(self.act("down t", menuOpen=True), (km.CYCLE_TOOL, None))

    def test_toggle_and_typing(self):
        self.assertEqual(self.act(ih.TOGGLE), (km.SWITCH, None))
        self.assertEqual(self.act("key A"), (km.TYPE, "A"))


class HeldTrackingTest(unittest.TestCase):
    def test_down_adds_and_up_removes(self):
        held = set()
        km.trackHeld(held, "down w")
        km.trackHeld(held, "down ctrl")
        km.trackHeld(held, "up w")
        self.assertEqual(held, {"ctrl"})


class MoveTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(km.parseMove("move 3 -4"), (3, -4))
        self.assertIsNone(km.parseMove("move x"))
        self.assertIsNone(km.parseMove("down w"))

    def test_forward_moves_away_one_to_one_and_clamps(self):
        pixels = round(10.0 / km.MOUSE_MM_PER_PIXEL)
        distance, lateral = km.moveTool(40.0, 0.0, 0, -pixels, 10, 200)
        self.assertAlmostEqual(distance, 50.0, delta=0.05)
        self.assertEqual(km.moveTool(195.0, 0.0, 0, -pixels, 10, 200)[0], 200)
        self.assertEqual(km.moveTool(12.0, 0.0, 0, pixels, 10, 200)[0], 10)

    def test_sideways_clamps_at_twenty_centimetres(self):
        pixels = round(300.0 / km.MOUSE_MM_PER_PIXEL)
        self.assertEqual(km.moveTool(40.0, 0.0, pixels, 0, 10, 200)[1], km.LATERAL_MAX_MM)
        self.assertEqual(km.moveTool(40.0, 0.0, -pixels, 0, 10, 200)[1], -km.LATERAL_MAX_MM)


class KeyRowsTest(unittest.TestCase):
    def test_two_groups(self):
        headers = [text for text, header in km.KEY_ROWS if header]
        self.assertEqual(headers, ["Menu closed", "Menu open"])



class HookModeTest(unittest.TestCase):
    def test_full_while_headset_frames_flow(self):
        self.assertEqual(km.hookMode(sessionReady=True, passthrough=True, kmMode=True, framesFlowing=True), ih.FULL)
        self.assertEqual(km.hookMode(sessionReady=True, passthrough=True, kmMode=False, framesFlowing=True), ih.WATCH)

    def test_off_when_headset_frames_stop(self):
        self.assertEqual(km.hookMode(sessionReady=True, passthrough=True, kmMode=True, framesFlowing=False), ih.OFF)

    def test_off_without_session_or_passthrough(self):
        self.assertEqual(km.hookMode(sessionReady=False, passthrough=True, kmMode=True, framesFlowing=True), ih.OFF)
        self.assertEqual(km.hookMode(sessionReady=True, passthrough=False, kmMode=True, framesFlowing=True), ih.OFF)


if __name__ == "__main__":
    unittest.main()
