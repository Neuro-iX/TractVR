import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import vr_menu


def _panel(rows, visible, pinned=0):
    panel = vr_menu._Panel(0.2, visible)
    panel.setLabels("Title", [f"row {i}" for i in range(rows)], pinned=pinned)
    return panel


def _rowCentre(panel, slot):
    return panel.height / 2.0 - (slot + 1.5) * vr_menu.MENU_ROW_M


class PanelPointTest(unittest.TestCase):
    def test_ray_on_a_row_names_its_item(self):
        panel = _panel(5, 5)
        self.assertEqual(panel.pointAt(0.0, _rowCentre(panel, 3))[0], 3)

    def test_ray_on_the_title_names_no_item(self):
        panel = _panel(5, 5)
        self.assertIsNone(panel.pointAt(0.0, panel.height / 2.0 - vr_menu.MENU_ROW_M / 2.0)[0])

    def test_scrolled_list_maps_slots_past_the_pinned_rows(self):
        panel = _panel(10, 4, pinned=1)
        panel.setHighlight(8)
        self.assertEqual([panel.pointAt(0.0, _rowCentre(panel, s))[0] for s in range(4)], [0, 6, 7, 8])

    def test_left_edge_is_the_back_tab(self):
        panel = _panel(5, 5)
        self.assertTrue(panel.pointAt(-0.099, _rowCentre(panel, 1))[1])
        self.assertFalse(panel.pointAt(0.0, _rowCentre(panel, 1))[1])

    def test_upper_half_of_a_row_is_up(self):
        panel = _panel(5, 5)
        y = _rowCentre(panel, 2)
        self.assertTrue(panel.pointAt(0.0, y + 0.002)[2])
        self.assertFalse(panel.pointAt(0.0, y - 0.002)[2])

    def test_scroll_edges_only_where_rows_hide(self):
        panel = _panel(10, 4)
        self.assertEqual(panel.scrollEdge(3), 1)
        self.assertEqual(panel.scrollEdge(0), 0)
        panel.setHighlight(9)
        self.assertEqual(panel.scrollEdge(6), -1)
        self.assertEqual(panel.scrollEdge(9), 0)


if __name__ == "__main__":
    unittest.main()
