import importlib.util
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
sys.modules.setdefault("slicer", types.ModuleType("slicer"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_LIB, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


anatomy = _load("anatomy")
vr_menu = _load("vr_menu")

KEYS = ["a", "b", "c"]


class ToggledTest(unittest.TestCase):
    def test_deselecting_last_shown_switches_to_none(self):
        mode, few = anatomy._toggled("Some", {"b"}, KEYS, "b")
        self.assertEqual(mode, "None")
        self.assertEqual(anatomy._shown(mode, few, KEYS), set())

    def test_selecting_last_hidden_switches_to_all(self):
        mode, few = anatomy._toggled("Some", {"a", "b"}, KEYS, "c")
        self.assertEqual(mode, "All")

    def test_partial_selection_stays_some(self):
        self.assertEqual(anatomy._toggled("Some", {"a"}, KEYS, "b"), ("Some", {"a", "b"}))

    def test_from_all_hides_one(self):
        self.assertEqual(anatomy._toggled("All", set(), KEYS, "a"), ("Some", {"b", "c"}))

    def test_from_none_shows_one(self):
        self.assertEqual(anatomy._toggled("None", set(), KEYS, "a"), ("Some", {"a"}))

    def test_selected_keys_missing_from_data_are_ignored(self):
        mode, _ = anatomy._toggled("Some", {"b", "gone"}, KEYS, "b")
        self.assertEqual(mode, "None")

    def test_single_key_from_all_switches_to_none(self):
        self.assertEqual(anatomy._toggled("All", set(), ["a"], "a")[0], "None")


def _top_left(panel):
    m = panel.matrix
    x, y = -panel.width / 2.0, panel.height / 2.0
    return (m.GetElement(0, 0) * x + m.GetElement(0, 1) * y + m.GetElement(0, 3),
            m.GetElement(1, 0) * x + m.GetElement(1, 1) * y + m.GetElement(1, 3))


def _top_right(panel):
    m = panel.matrix
    x, y = panel.width / 2.0, panel.height / 2.0
    return (m.GetElement(0, 0) * x + m.GetElement(0, 1) * y + m.GetElement(0, 3),
            m.GetElement(1, 0) * x + m.GetElement(1, 1) * y + m.GetElement(1, 3))


class SubmenuAlignmentTest(unittest.TestCase):
    def assertAligned(self, menu):
        mainX, mainY = _top_right(menu.main)
        subX, subY = _top_left(menu.sub)
        self.assertAlmostEqual(subY, mainY, places=9)
        self.assertAlmostEqual(subX, mainX + vr_menu.MENU_SUB_GAP_M, places=9)

    def _open(self, menu, name, rows):
        menu.openSub(name, 0)
        menu.sub.setLabels(name, [f"row {i}" for i in range(rows)])
        menu.setRightTabs({}, [None] * rows)

    def test_first_open_aligns_tops(self):
        menu = vr_menu.VRMenu()
        self._open(menu, "Structures", 20)
        self.assertAligned(menu)

    def test_reopen_after_row_count_change_aligns_tops(self):
        menu = vr_menu.VRMenu()
        self._open(menu, "Surfaces", 5)
        menu.closeSub()
        self._open(menu, "Surfaces", 2)
        self.assertAligned(menu)


if __name__ == "__main__":
    unittest.main()
