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


class KeyStateTest(unittest.TestCase):
    def test_keys_pass_while_not_typing(self):
        s = ih.KeyState()
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x41, False), (None, False))

    def test_typing_swallows_down_and_up(self):
        s = ih.KeyState()
        s.typing = True
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x41, False), ("a", True))
        self.assertEqual(s.key(ih.WM_KEYUP, 0x41, False), (None, True))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x20, False), (None, True))

    def test_shift_passes_and_capitalises(self):
        s = ih.KeyState()
        s.typing = True
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xA0, False), (None, False))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xBD, False), ("_", True))
        self.assertEqual(s.key(ih.WM_KEYUP, 0xA0, False), (None, False))
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0xBD, False), ("-", True))

    def test_ctrl_and_alt_shortcuts_pass_to_the_pc(self):
        s = ih.KeyState()
        s.typing = True
        s.key(ih.WM_KEYDOWN, 0xA4, False)
        self.assertEqual(s.key(ih.WM_SYSKEYDOWN, 0x09, False), (None, False))
        s.key(ih.WM_SYSKEYUP, 0xA4, False)
        self.assertEqual(s.key(ih.WM_KEYDOWN, 0x41, False), ("a", True))


if __name__ == "__main__":
    unittest.main()
