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




HALF_W, HALF_H = 0.1, 0.05
FIRE = vr_menu.MENU_TAB_FIRE_SEEN_M / 2.0
GROW = vr_menu.MENU_TAB_GROW_SEEN_M / 2.0


REST = vr_menu.MENU_TAB_REST_S


def _cross():
    return vr_menu.TabCross(seenPerLocal=2.0)


def _rest(cross, panel="main", hit=(0.0, 0.0), row=0, start=0.0):
    cross.update(panel, hit, HALF_W, HALF_H, row, start)
    cross.update(panel, hit, HALF_W, HALF_H, row, start + REST)
    return start + REST


class TabCrossTest(unittest.TestCase):
    def test_leaving_the_side_fires_past_half_a_seen_centimetre(self):
        cross = _cross()
        t = _rest(cross)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE * 0.9, 0.0), HALF_W, HALF_H, 0, t)[0])
        self.assertEqual(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t)[0], "right")

    def test_left_side_fires_left(self):
        cross = _cross()
        t = _rest(cross, "sub")
        self.assertEqual(cross.update("sub", (-HALF_W - FIRE, 0.01), HALF_W, HALF_H, 0, t)[0], "left")

    def test_fires_once_until_the_ray_rests_on_the_panel_again(self):
        cross = _cross()
        t = _rest(cross)
        cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t)
        self.assertIsNone(cross.update("main", (HALF_W + 2 * FIRE, 0.0), HALF_W, HALF_H, 0, t)[0])
        t = _rest(cross, hit=(HALF_W - 0.01, 0.0), start=t + 1.0)
        self.assertEqual(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t)[0], "right")

    def test_leaving_through_the_top_never_fires(self):
        cross = _cross()
        t = _rest(cross, hit=(0.05, 0.0))
        cross.update("main", (0.05, HALF_H + 0.01), HALF_W, HALF_H, 0, t)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, HALF_H + 0.01), HALF_W, HALF_H, 0, t)[0])
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t)[0])

    def test_a_ray_that_never_was_on_the_panel_does_not_fire(self):
        cross = _cross()
        self.assertEqual(cross.update("sub", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, 1.0), (None, (1.0, 1.0), None))

    def test_a_new_panel_in_front_needs_the_ray_on_it_first(self):
        cross = _cross()
        t = _rest(cross)
        self.assertIsNone(cross.update("sub", (-HALF_W - FIRE, 0.0), HALF_W, HALF_H, 0, t)[0])

    def test_reset_disarms(self):
        cross = _cross()
        t = _rest(cross)
        cross.reset()
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t)[0])

    def test_an_exit_before_the_rest_fires_nothing_and_reports_the_time_once(self):
        cross = _cross()
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.0)
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.04)
        side, grow, blocked = cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, 0.05)
        self.assertIsNone(side)
        self.assertEqual(blocked[0], "right")
        self.assertAlmostEqual(blocked[1], 0.04)
        self.assertEqual(cross.update("main", (HALF_W + 2 * FIRE, 0.0), HALF_W, HALF_H, 0, 0.5), (None, (1.0, 1.0), None))

    def test_a_blocked_exit_needs_a_new_rest_on_the_panel(self):
        cross = _cross()
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.0)
        cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, 0.05)
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.2)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, 0.25)[0])

    def test_a_new_highlighted_row_restarts_the_clock(self):
        cross = _cross()
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.0)
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 1, 0.08)
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 1, 0.15)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 1, 0.15)[0])
        self.assertEqual(_rest(cross, row=1, start=0.2), 0.2 + REST)
        self.assertEqual(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 1, 0.3)[0], "right")

    def test_a_row_change_after_the_rest_disarms(self):
        cross = _cross()
        t = _rest(cross)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 1, t)[0])

    def test_time_outside_the_panel_restarts_the_clock(self):
        cross = _cross()
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.0)
        cross.update("main", (HALF_W + FIRE / 2.0, 0.0), HALF_W, HALF_H, 0, 0.05)
        cross.update("main", (0.0, 0.0), HALF_W, HALF_H, 0, 0.12)
        self.assertIsNone(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, 0.13)[0])

    def test_the_rest_holds_across_the_margin(self):
        cross = _cross()
        t = _rest(cross)
        cross.update("main", (HALF_W + FIRE / 2.0, 0.0), HALF_W, HALF_H, 0, t + 0.5)
        self.assertEqual(cross.update("main", (HALF_W + FIRE, 0.0), HALF_W, HALF_H, 0, t + 1.0)[0], "right")

    def test_no_tab_grows_before_the_rest(self):
        cross = _cross()
        cross.update("main", (HALF_W - 0.001, 0.0), HALF_W, HALF_H, 0, 0.0)
        self.assertEqual(cross.update("main", (HALF_W - 0.001, 0.0), HALF_W, HALF_H, 0, 0.05)[1], (1.0, 1.0))
        self.assertGreater(cross.update("main", (HALF_W - 0.001, 0.0), HALF_W, HALF_H, 0, REST)[1][1], 1.0)

    def test_the_near_tab_grows_from_three_seen_centimetres_to_the_firing_line(self):
        cross = _cross()
        t = _rest(cross)
        self.assertEqual(cross.update("main", (HALF_W - GROW - 0.001, 0.0), HALF_W, HALF_H, 0, t)[1], (1.0, 1.0))
        left, right = cross.update("main", (HALF_W + FIRE * 0.999, 0.0), HALF_W, HALF_H, 0, t)[1]
        self.assertEqual(left, 1.0)
        self.assertAlmostEqual(right, vr_menu.MENU_TAB_GROW_MAX, places=2)
        t = _rest(cross, hit=(-(HALF_W - GROW / 2.0), 0.0), start=t + 1.0)
        left, right = cross.update("main", (-(HALF_W - GROW / 2.0), 0.0), HALF_W, HALF_H, 0, t)[1]
        self.assertTrue(1.0 < left < vr_menu.MENU_TAB_GROW_MAX)
        self.assertEqual(right, 1.0)


class BackTargetTest(unittest.TestCase):
    def test_another_main_row_closes_the_submenu(self):
        point = vr_menu.MenuPoint("main", 2, False, True)
        self.assertEqual(vr_menu.backTarget(point, "sub", {"main": 5, "sub": 0}), ("main", 2))

    def test_the_row_that_opened_the_submenu_keeps_it_open(self):
        point = vr_menu.MenuPoint("main", 5, False, True)
        self.assertIsNone(vr_menu.backTarget(point, "sub", {"main": 5, "sub": 0}))

    def test_another_submenu_row_closes_a_value_panel(self):
        point = vr_menu.MenuPoint("sub", 1, False, True)
        self.assertEqual(vr_menu.backTarget(point, "detail", {"main": 5, "sub": 3}), ("sub", 1))
        self.assertIsNone(vr_menu.backTarget(vr_menu.MenuPoint("sub", 3, False, True), "detail", {"main": 5, "sub": 3}))

    def test_another_main_row_closes_both_panels(self):
        point = vr_menu.MenuPoint("main", 0, False, True)
        self.assertEqual(vr_menu.backTarget(point, "detail", {"main": 5, "sub": 3}), ("main", 0))

    def test_the_active_panel_titles_and_empty_space_close_nothing(self):
        highlights = {"main": 5, "sub": 3}
        self.assertIsNone(vr_menu.backTarget(vr_menu.MenuPoint("sub", 1, False, True), "sub", highlights))
        self.assertIsNone(vr_menu.backTarget(vr_menu.MenuPoint("main", None, False, True), "sub", highlights))
        self.assertIsNone(vr_menu.backTarget(None, "sub", highlights))


class TabGrowTest(unittest.TestCase):
    def test_a_grown_tab_keeps_its_panel_edge(self):
        tab = vr_menu._Tab(0.09, -1.0, vr_menu.MENU_ROW_M)
        tab.setY(0.01)
        tab.setScale(1.3)
        matrix = tab.fill.GetMatrix()
        edge = matrix.MultiplyPoint((0.09, 0.0, 0.0, 1.0))
        self.assertAlmostEqual(edge[0], 0.09)
        self.assertAlmostEqual(edge[1], 0.01)
        self.assertAlmostEqual(matrix.GetElement(0, 0), 1.3)


class ActiveHitTest(unittest.TestCase):
    def test_a_ray_beside_the_panel_still_gives_its_spot_on_the_panel_plane(self):
        menu = vr_menu.VRMenu()
        menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
        self.assertIsNone(menu.point((0.2, 0.01, 1.0), (0.0, 0.0, -1.0), 1.0))
        self.assertAlmostEqual(menu.activeHit[0], 0.2)
        self.assertAlmostEqual(menu.activeHit[1], 0.01)


class HighlightsTest(unittest.TestCase):
    def test_only_open_panels_give_a_highlight(self):
        menu = vr_menu.VRMenu()
        menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
        menu.main.setHighlight(3)
        self.assertEqual(menu.highlights(), {"main": 3})
        self.assertIsNone(vr_menu.backTarget(vr_menu.MenuPoint("main", 1, False, True), menu.activeName, menu.highlights()))

    def test_an_open_submenu_adds_its_highlight(self):
        menu = vr_menu.VRMenu()
        menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
        menu.openSub("MRI", 1)
        menu.sub.setLabels("MRI", ["a", "b"])
        menu.sub.setHighlight(1)
        self.assertEqual(menu.highlights(), {"main": menu.main.highlight, "sub": 1})

if __name__ == "__main__":
    unittest.main()
