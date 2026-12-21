import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.modules.setdefault("slicer", types.ModuleType("slicer"))

from TractVRV1Lib import vr_keyboard as kb


class LayoutTest(unittest.TestCase):
    def test_every_key_is_found_at_its_centre(self):
        keys, _, _, _ = kb.layout()
        for label, x, y, _, _ in keys:
            self.assertEqual(kb.keyAt(keys, x, y), label)

    def test_keys_do_not_overlap_and_fit_the_board(self):
        keys, width, height, _ = kb.layout()
        for label, x, y, w, h in keys:
            self.assertLessEqual(abs(x) + w / 2.0, width / 2.0)
            self.assertLessEqual(abs(y) + h / 2.0, height / 2.0)
        self.assertEqual(len({(round(x, 6), round(y, 6)) for _, x, y, _, _ in keys}), len(keys))

    def test_outside_the_keys_hits_nothing(self):
        keys, width, height, fieldY = kb.layout()
        self.assertIsNone(kb.keyAt(keys, 0.0, fieldY))
        self.assertIsNone(kb.keyAt(keys, width, 0.0))

    def test_only_allowed_characters_have_keys(self):
        keys, _, _, _ = kb.layout()
        chars = {label for label, *_ in keys if len(label) == 1}
        self.assertEqual(chars, set("abcdefghijklmnopqrstuvwxyz0123456789-_"))


class NameEditorTest(unittest.TestCase):
    def test_types_with_caps_back_and_clear(self):
        e = kb.NameEditor("Fiber")
        e.press("_")
        e.press(kb.CAPS)
        e.press("a")
        e.press(kb.CAPS)
        e.press("b")
        self.assertEqual(e.text, "Fiber_Ab")
        e.press(kb.BACK)
        self.assertEqual(e.text, "Fiber_A")
        e.press(kb.CLEAR)
        self.assertEqual(e.text, "")
        e.press(kb.BACK)
        self.assertEqual(e.text, "")

    def test_done_and_cancel_return_their_key(self):
        e = kb.NameEditor("x")
        self.assertEqual(e.press(kb.DONE), kb.DONE)
        self.assertEqual(e.press(kb.CANCEL), kb.CANCEL)
        self.assertEqual(e.text, "x")

    def test_name_stops_at_the_limit(self):
        e = kb.NameEditor("a" * kb.NAME_MAX_CHARS)
        e.press("b")
        self.assertEqual(len(e.text), kb.NAME_MAX_CHARS)


class PointTest(unittest.TestCase):
    def test_ray_straight_at_a_key_hovers_it(self):
        board = kb.VRKeyboard()
        board.place(kb.vtk.vtkMatrix4x4(), 0.0)
        label, x, y, _, _ = board.keys[0]
        self.assertEqual(board.point([x, y, 0.3], [0.0, 0.0, -1.0], 1.0), label)
        board.editor = kb.NameEditor("")
        board.press()
        self.assertEqual(board.text(), label)

    def test_press_flashes_the_key_until_the_flash_time_passes(self):
        board = kb.VRKeyboard()
        board.place(kb.vtk.vtkMatrix4x4(), 0.0)
        board.editor = kb.NameEditor("")
        label, x, y, _, _ = board.keys[5]
        board.point([x, y, 0.3], [0.0, 0.0, -1.0], 1.0)
        now = [100.0]
        original = kb.time.monotonic
        kb.time.monotonic = lambda: now[0]
        try:
            board.press()
            self.assertEqual(board.flashed, label)
            self.assertEqual(tuple(board.keyBoxes[label].GetProperty().GetColor()), tuple(kb.FLASH_COLOR))
            self.assertFalse(board.hoverBar.GetVisibility())
            now[0] += kb.FLASH_S / 2.0
            board.point([x, y, 0.3], [0.0, 0.0, -1.0], 1.0)
            self.assertEqual(board.flashed, label)
            now[0] += kb.FLASH_S
            board.point([x, y, 0.3], [0.0, 0.0, -1.0], 1.0)
            self.assertIsNone(board.flashed)
            self.assertEqual(tuple(board.keyBoxes[label].GetProperty().GetColor()), tuple(kb.KEY_COLOR))
        finally:
            kb.time.monotonic = original

    def test_press_with_no_key_hovered_types_nothing(self):
        board = kb.VRKeyboard()
        board.place(kb.vtk.vtkMatrix4x4(), 0.0)
        board.editor = kb.NameEditor("ab")
        board.point([0.0, 0.0, 0.3], [0.0, 0.0, 1.0], 1.0)
        self.assertIsNone(board.press())
        self.assertEqual(board.text(), "ab")
        self.assertIsNone(board.flashed)

    def test_ray_pointing_away_hovers_nothing(self):
        board = kb.VRKeyboard()
        board.place(kb.vtk.vtkMatrix4x4(), 0.0)
        self.assertIsNone(board.point([0.0, 0.0, 0.3], [0.0, 0.0, 1.0], 1.0))


class TypedKeyTest(unittest.TestCase):
    def setUp(self):
        import vtk
        self.board = kb.VRKeyboard()
        self.board.open(vtk.vtkRenderer(), "ab")

    def tearDown(self):
        self.board.close()

    def test_typed_keys_edit_the_name_and_flash_their_key(self):
        self.assertIsNone(self.board.press("Q"))
        self.assertEqual(self.board.flashed, "q")
        self.board.press("_")
        self.board.press(kb.BACK)
        self.assertEqual(self.board.text(), "abQ")
        self.assertEqual(self.board.press(kb.DONE), kb.DONE)

    def test_typed_key_ignores_the_ray_hover(self):
        self.board.hovered = "z"
        self.board.press("y")
        self.assertEqual(self.board.text(), "aby")


class FieldOnlyTest(unittest.TestCase):
    def setUp(self):
        import vtk
        self.vtk = vtk
        self.board = kb.VRKeyboard()
        self.board.open(vtk.vtkRenderer(), "ab")
        self.pose = vtk.vtkMatrix4x4()
        self.board.placeAbove(self.pose, 0.1)

    def tearDown(self):
        self.board.close()

    def test_hides_the_keys_and_shows_the_name_with_the_hint(self):
        self.board.showFieldOnly(True)
        self.assertFalse(any(a.GetVisibility() for a in self.board.keyBoxes.values()))
        self.assertFalse(self.board.background.GetVisibility())
        self.assertTrue(self.board.field.GetVisibility() and self.board.hint.GetVisibility())
        self.board.showFieldOnly(False)
        self.assertTrue(all(a.GetVisibility() for a in self.board.keyBoxes.values()))
        self.assertFalse(self.board.hint.GetVisibility())

    def test_name_row_sits_just_above_the_menu(self):
        pitch = kb.KEY_M + kb.KEY_GAP_M
        self.board.showFieldOnly(True)
        bottom = self.board.matrix.GetElement(1, 3) + self.board.fieldY - pitch / 2.0 - self.board.fieldHeight / 2.0
        self.assertAlmostEqual(bottom, 0.1)
        self.board.showFieldOnly(False)
        self.assertAlmostEqual(self.board.matrix.GetElement(1, 3) - self.board.height / 2.0, 0.1)

    def test_ray_stays_hidden_and_typed_keys_still_edit(self):
        self.board.showFieldOnly(True)
        self.assertIsNone(self.board.point([0.0, 0.0, 1.0], [0.0, 0.0, -1.0], 1.0))
        self.assertFalse(self.board.ray.GetVisibility())
        self.board.press("c")
        self.assertEqual(self.board.text(), "abc")


if __name__ == "__main__":
    unittest.main()
