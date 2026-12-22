import os
import sys
import unittest

import numpy

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import menu_page, scene_text, vr_menu


class FakePainter:
    def __init__(self):
        self.painted = []

    def paint(self, row, widthPx, heightPx):
        self.painted.append(row)
        value = 0 if not row.text else int(row.text.split()[-1]) % 250 + 1 if row.text.split()[-1].isdigit() else 255
        return numpy.full((heightPx, widthPx, 4), value, dtype=numpy.uint8)


def _panel(rows, visible, pinned=0, painter=None):
    panel = vr_menu._Panel(0.2, visible, painter or FakePainter())
    panel.onPaint = lambda name, ms: panel.paints.append(name)
    panel.paints = []
    panel.setLabels("Title", [f"row {i}" for i in range(rows)], pinned=pinned)
    return panel


def _slotValue(page, slot):
    return int(page.pixels(slot).max())


def _windowSlot(panel):
    return panel.page.segments[1][0]


class SplitValueTest(unittest.TestCase):
    def test_label_and_value_split_on_the_first_colon(self):
        self.assertEqual(menu_page.splitValue("   MRI: axial 12"), ("   MRI", "axial 12"))

    def test_text_without_a_value_stays_whole(self):
        self.assertEqual(menu_page.splitValue("   Load"), ("   Load", ""))
        self.assertEqual(menu_page.splitValue("   Stop session: "), ("   Stop session: ", ""))


class RowRepaintTest(unittest.TestCase):
    def test_same_labels_paint_nothing_and_one_change_paints_one_row(self):
        painter = FakePainter()
        panel = _panel(5, 6, painter=painter)
        self.assertEqual(panel.paints, ["Menu page: full paint"])
        painter.painted.clear()
        panel.setLabels("Title", [f"row {i}" for i in range(5)])
        self.assertEqual(painter.painted, [])
        panel.setLabels("Title", ["row 0", "row 1", "row 7", "row 3", "row 4"])
        self.assertEqual([row.text for row in painter.painted], ["row 7"])
        self.assertEqual(panel.paints[-1], "Menu page: row repaint")

    def test_moving_the_highlight_paints_nothing(self):
        painter = FakePainter()
        panel = _panel(5, 6, painter=painter)
        painter.painted.clear()
        for row in range(5):
            panel.setHighlight(row)
        self.assertEqual(painter.painted, [])


class ScrollTest(unittest.TestCase):
    def test_rows_paint_once_when_first_shown_and_scrolling_back_paints_nothing(self):
        painter = FakePainter()
        panel = _panel(43, 12, pinned=1, painter=painter)
        self.assertEqual(len(painter.painted), 1 + 12)
        painter.painted.clear()
        tops = []
        for row in range(43):
            panel.setHighlight(row)
            tops.append(_windowSlot(panel))
        self.assertEqual(sorted(row.text for row in painter.painted), sorted(f"row {i}" for i in range(12, 43)))
        painter.painted.clear()
        for row in reversed(range(43)):
            panel.setHighlight(row)
        self.assertEqual(painter.painted, [])
        self.assertEqual(len(set(tops)), 43 - 11 - 1 + 1)

    def test_window_shows_the_rows_it_names(self):
        panel = _panel(43, 12, pinned=1)
        panel.setHighlight(30)
        self.assertEqual(_slotValue(panel.page, _windowSlot(panel)), panel.first % 250 + 1)

    def test_window_quads_cover_the_window_across_tiles(self):
        panel = _panel(43, 12, pinned=1)
        panel.setHighlight(30)
        cells = sum(tile.quads.GetNumberOfCells() for tile in panel.page.tiles)
        heights = []
        for tile in panel.page.tiles:
            points = tile.points
            for k in range(0, points.GetNumberOfPoints(), 4):
                heights.append(points.GetPoint(k + 3)[1] - points.GetPoint(k)[1])
        self.assertGreater(cells, 2)
        self.assertAlmostEqual(sum(heights), 13 * vr_menu.MENU_ROW_M)

    def test_long_list_moves_the_band_and_paints_each_row_once(self):
        painter = FakePainter()
        panel = _panel(200, 12, painter=painter)
        painter.painted.clear()
        for row in range(150):
            panel.setHighlight(row)
        texts = [row.text for row in painter.painted]
        self.assertGreater(panel._bandStart, 0)
        self.assertEqual(len(texts), len(set(texts)))
        self.assertEqual(sorted(texts), sorted(f"row {i}" for i in range(12, 150)))
        window = panel.page.segments[1]
        for k in range(window[1]):
            self.assertEqual(_slotValue(panel.page, window[0] + k), (panel.first + k) % 250 + 1)


class ExplorerTitleTest(unittest.TestCase):
    def test_title_row_carries_the_words_and_stops_before_the_icons(self):
        menu = vr_menu.VRMenu(FakePainter())
        menu.open(vtk_renderer())
        menu.openSub("Load", 0)
        menu.sub.setLabels("Load", ["Fiber bundle: none", "Subject folder: none"])
        menu.openDetail("Load from: Documents", ["a", "b"], explorerWord="load")
        title = menu.detail.page.painted[0]
        self.assertEqual([word.text for word in title.words], ["load", "close"])
        self.assertLessEqual(title.rightPx, menu_page.px(menu.detail.explorer.left + menu.detail.width / 2.0))


def vtk_renderer():
    return vr_menu.vtk.vtkRenderer()


class NoLiveTextTest(unittest.TestCase):
    def test_open_menu_has_no_text_labels(self):
        renderer = vtk_renderer()
        menu = vr_menu.VRMenu(FakePainter())
        menu.open(renderer)
        menu.main.setLabels("Menu", list(vr_menu.MENU_MAIN_ROWS))
        menu.openSub("Fiber features", 0)
        menu.sub.setLabels("Fiber features", ["Thickness: 3 px"])
        menu.openDetail("Thickness", ["   3 px"])
        self.assertEqual(scene_text.visibleTextCount(renderer), 0)


if __name__ == "__main__":
    unittest.main()
