import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import vr_menu


def _openSaveDetail(menu, **kwargs):
    menu.open(vr_menu.vtk.vtkRenderer())
    menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
    menu.openSub("Save fiber bundle", 0)
    menu.sub.setLabels("Save fiber bundle", ["Folder", "Name", "Save"])
    menu.openDetail("Save in: Documents", ["a", "b", "c"], **kwargs)


class MainTabTest(unittest.TestCase):
    def test_row_without_a_tab_hides_it(self):
        menu = vr_menu.VRMenu()
        menu.open(vr_menu.vtk.vtkRenderer())
        menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
        menu.setRightTabs({"Mouse and keyboard": None}, [])
        menu.main.setHighlight(vr_menu.MENU_MAIN_ROWS.index("Mouse and keyboard"))
        menu.move(0, False)
        self.assertFalse(menu.main.rightTab.visible())
        menu.move(1, False)
        self.assertTrue(menu.main.rightTab.visible())


class ExplorerMarksTest(unittest.TestCase):
    def test_explorer_detail_shows_contour_icons_and_word(self):
        menu = vr_menu.VRMenu()
        _openSaveDetail(menu, explorerWord="choose", leftTab=vr_menu.MENU_TAB_OPENS)
        marks = menu.detail.explorer
        self.assertTrue(marks.visible())
        self.assertTrue(all(actor.GetVisibility() for actor in marks.actors))
        self.assertEqual(marks.pickWord.GetInput(), "choose")
        self.assertEqual(tuple(menu.detail.leftTab.color()), tuple(vr_menu.MENU_TAB_OPENS))

    def test_contour_follows_the_panel_size(self):
        menu = vr_menu.VRMenu()
        _openSaveDetail(menu, explorerWord="load")
        bounds = menu.detail.explorer.contour.GetMapper().GetInput().GetBounds()
        self.assertAlmostEqual(bounds[1] - bounds[0], menu.detail.width)
        self.assertAlmostEqual(bounds[3] - bounds[2], menu.detail.height)

    def test_icons_stay_right_of_a_full_title(self):
        menu = vr_menu.VRMenu()
        _openSaveDetail(menu, explorerWord="choose")
        marks = menu.detail.explorer
        self.assertGreater(marks.left, menu.detail._left)
        self.assertLessEqual(marks.closeWord.GetPosition()[0] + vr_menu.EXPLORER_CLOSE_WORD_M,
                             menu.detail.width / 2.0)

    def test_no_left_tab_hides_it(self):
        menu = vr_menu.VRMenu()
        _openSaveDetail(menu, explorerWord="choose", leftTab=None)
        self.assertFalse(menu.detail.leftTab.visible())

    def test_closing_hides_the_marks_and_other_details_have_none(self):
        menu = vr_menu.VRMenu()
        _openSaveDetail(menu, explorerWord="choose", leftTab=None)
        menu.closeDetail()
        self.assertFalse(menu.detail.explorer.visible())
        _openSaveDetail(menu)
        self.assertFalse(menu.detail.explorer.visible())
        self.assertTrue(menu.detail.leftTab.visible())
        self.assertEqual(tuple(menu.detail.leftTab.color()), tuple(vr_menu.MENU_TAB_BACK))


if __name__ == "__main__":
    unittest.main()
