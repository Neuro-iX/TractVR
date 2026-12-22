import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import input_hook as ih


class WheelTest(unittest.TestCase):
    def test_one_notch_each_way(self):
        self.assertEqual(ih.wheelSteps(120 << 16), [ih.WHEEL_UP])
        self.assertEqual(ih.wheelSteps((0x10000 - 120) << 16), [ih.WHEEL_DOWN])

    def test_fast_spin_gives_one_step_per_notch(self):
        self.assertEqual(ih.wheelSteps((0x10000 - 360) << 16), [ih.WHEEL_DOWN] * 3)

    def test_part_notch_gives_nothing(self):
        self.assertEqual(ih.wheelSteps(40 << 16), [])


class KeyForTest(unittest.TestCase):
    def test_letters_follow_shift_and_caps(self):
        self.assertEqual(ih.keyFor(0x41, False, False), "a")
        self.assertEqual(ih.keyFor(0x41, True, False), "A")
        self.assertEqual(ih.keyFor(0x41, False, True), "A")
        self.assertEqual(ih.keyFor(0x41, True, True), "a")

    def test_digits_dash_and_underscore(self):
        self.assertEqual(ih.keyFor(0x37, False, False), "7")
        self.assertEqual(ih.keyFor(0x63, False, False), "3")
        self.assertEqual(ih.keyFor(0xBD, False, False), "-")
        self.assertEqual(ih.keyFor(0xBD, True, False), "_")
        self.assertEqual(ih.keyFor(0x6D, False, False), "-")

    def test_shifted_digit_and_other_keys_type_nothing(self):
        self.assertIsNone(ih.keyFor(0x31, True, False))
        self.assertIsNone(ih.keyFor(0x20, False, False))
        self.assertIsNone(ih.keyFor(0xBE, False, False))

    def test_backspace_enter_escape(self):
        self.assertEqual(ih.keyFor(0x08, False, False), ih.BACK)
        self.assertEqual(ih.keyFor(0x0D, False, False), ih.DONE)
        self.assertEqual(ih.keyFor(0x1B, False, False), ih.CANCEL)

    def test_labels_match_the_vr_keyboard(self):
        import types
        sys.modules.setdefault("slicer", types.ModuleType("slicer"))
        try:
            from TractVRV1Lib import vr_keyboard
        except ImportError:
            self.skipTest("vtk is not installed")
        self.assertEqual((ih.BACK, ih.DONE, ih.CANCEL), (vr_keyboard.BACK, vr_keyboard.DONE, vr_keyboard.CANCEL))


def state(mode, typing=False):
    s = ih.KeyState()
    s.command(ih.MODE_PREFIX + mode)
    s.typing = typing
    return s


class WatchModeTest(unittest.TestCase):
    def test_pause_and_f12_toggle_once_per_press(self):
        s = state(ih.WATCH)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x13, False), ([ih.TOGGLE], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x13, False), ([], True))
        self.assertEqual(s.key(ih.WM_KEYUP, 0x13, False), ([], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x7B, False), ([ih.TOGGLE], True))

    def test_other_keys_and_the_mouse_pass_to_the_pc(self):
        s = state(ih.WATCH)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x57, False), ([], False))
        self.assertEqual(s.mouse(ih.WM_LBUTTONDOWN), ([], False))
        self.assertEqual(s.mouse(ih.WM_MOUSEMOVE), ([], False))

    def test_off_takes_nothing(self):
        s = state(ih.OFF)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x13, False), ([], False))


class FullModeTest(unittest.TestCase):
    def test_keys_report_down_and_up_once_and_are_swallowed(self):
        s = state(ih.FULL)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x57, False), (["down w"], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x57, False), ([], True))
        self.assertEqual(s.key(ih.WM_KEYUP, 0x57, False), (["up w"], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x21, False), (["down pageup"], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xBB, False), (["down plus"], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x6D, False), (["down minus"], True))

    def test_ctrl_is_reported_and_passes(self):
        s = state(ih.FULL)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xA2, False), (["down ctrl"], False))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x5A, False), (["down z"], True))

    def test_alt_and_windows_shortcuts_pass_to_the_pc(self):
        s = state(ih.FULL)
        s.key(ih.WM_SYSKEYDOWN, 0xA4, False)
        self.assertEqual(s.key(ih.WM_SYSKEYDOWN, 0x09, False), ([], False))

    def test_typing_turns_keys_into_characters(self):
        s = state(ih.FULL, typing=True)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x41, False), (["key a"], True))
        self.assertEqual(s.key(ih.WM_KEYUP, 0x41, False), (["up a"], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x20, False), ([], True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x0D, False), (["key " + ih.DONE], True))

    def test_shift_capitalises_while_typing(self):
        s = state(ih.FULL, typing=True)
        s.key(ih.WM_KEYDOWN, 0xA0, False)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xBD, False), (["key _"], True))

    def test_pause_still_toggles(self):
        s = state(ih.FULL, typing=True)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x13, False), ([ih.TOGGLE], True))

    def test_mouse_buttons_wheel_and_moves_are_swallowed(self):
        s = state(ih.FULL)
        self.assertEqual(s.mouse(ih.WM_LBUTTONDOWN), ([ih.LEFT_CLICK], True))
        self.assertEqual(s.mouse(ih.WM_LBUTTONUP), ([], True))
        self.assertEqual(s.mouse(ih.WM_RBUTTONDOWN), ([ih.RIGHT_CLICK], True))
        self.assertEqual(s.mouse(ih.WM_MBUTTONDOWN), ([ih.MIDDLE_CLICK], True))
        self.assertEqual(s.mouse(ih.WM_MOUSEWHEEL, 120 << 16), ([ih.WHEEL_UP], True))
        self.assertEqual(s.mouse(ih.WM_MOUSEMOVE), ([], True))


class CommandTest(unittest.TestCase):
    def test_mode_and_typing_lines(self):
        s = ih.KeyState()
        self.assertEqual(s.command("mode full\n"), ih.FULL)
        self.assertIsNone(s.command("mode sideways"))
        self.assertEqual(s.mode, ih.FULL)
        s.command("typing 1")
        self.assertTrue(s.typing)
        s.command("typing 0")
        self.assertFalse(s.typing)


class SilenceTest(unittest.TestCase):
    def test_full_mode_lets_go_when_slicer_goes_silent(self):
        s = ih.KeyState()
        s.command("mode full", now=10.0)
        self.assertIsNone(s.checkSilence(10.0 + ih.SILENT_RELEASE_S - 0.1))
        self.assertEqual(s.checkSilence(10.0 + ih.SILENT_RELEASE_S + 0.1), ih.RELEASED)
        self.assertEqual(s.mode, ih.OFF)
        self.assertEqual(s.mouse(ih.WM_MOUSEMOVE), ([], False))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x57, False), ([], False))

    def test_takes_back_the_wanted_mode_on_the_next_beat(self):
        s = ih.KeyState()
        s.command("mode full", now=10.0)
        s.checkSilence(20.0)
        s.command(ih.ALIVE, now=21.0)
        self.assertEqual(s.checkSilence(21.1), ih.RESUMED)
        self.assertEqual(s.mode, ih.FULL)

    def test_off_stays_off(self):
        s = ih.KeyState()
        s.command("mode off", now=10.0)
        self.assertIsNone(s.checkSilence(30.0))
        s.command(ih.ALIVE, now=31.0)
        self.assertIsNone(s.checkSilence(31.0))
        self.assertEqual(s.mode, ih.OFF)


if __name__ == "__main__":
    unittest.main()
