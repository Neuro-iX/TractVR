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



class BackDwellTest(unittest.TestCase):
    def test_resting_on_a_main_row_while_a_submenu_is_open_goes_back_after_the_dwell(self):
        dwell = vr_menu.BackDwell()
        self.assertIsNone(dwell.update("main", 2, "sub", 0.0))
        self.assertIsNone(dwell.update("main", 2, "sub", vr_menu.MENU_BACK_DWELL_S - 0.01))
        self.assertEqual(dwell.update("main", 2, "sub", vr_menu.MENU_BACK_DWELL_S), ("main", 2))

    def test_a_ray_sweeping_across_rows_does_not_go_back(self):
        dwell = vr_menu.BackDwell()
        for k in range(10):
            self.assertIsNone(dwell.update("main", k % 5, "sub", k * 0.1))

    def test_leaving_the_panel_restarts_the_dwell(self):
        dwell = vr_menu.BackDwell()
        dwell.update("main", 2, "sub", 0.0)
        dwell.update(None, None, "sub", 0.2)
        self.assertIsNone(dwell.update("main", 2, "sub", 0.4))
        self.assertEqual(dwell.update("main", 2, "sub", 0.7), ("main", 2))

    def test_a_value_panel_goes_back_to_its_submenu(self):
        dwell = vr_menu.BackDwell()
        dwell.update("sub", 1, "detail", 0.0)
        self.assertEqual(dwell.update("sub", 1, "detail", 0.3), ("sub", 1))

    def test_the_active_panel_and_titles_never_go_back(self):
        dwell = vr_menu.BackDwell()
        for now in (0.0, 1.0):
            self.assertIsNone(dwell.update("sub", 1, "sub", now))
            self.assertIsNone(dwell.update("main", 1, "main", now))
            self.assertIsNone(dwell.update("main", None, "sub", now))

    def test_going_back_fires_once(self):
        dwell = vr_menu.BackDwell()
        dwell.update("main", 2, "sub", 0.0)
        dwell.update("main", 2, "sub", 0.3)
        self.assertIsNone(dwell.update("main", 2, "sub", 0.4))

if __name__ == "__main__":
    unittest.main()
