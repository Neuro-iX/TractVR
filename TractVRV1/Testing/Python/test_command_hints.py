import math
import importlib.util
import os
import unittest

import vtk

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
spec = importlib.util.spec_from_file_location("command_hints", os.path.join(_LIB, "command_hints.py"))
ch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ch)

IDLE = ch.HintState(menuOpen=False, browserOpen=False, keyboardOpen=False, tool=False, sliceShown=False)


def buttons(labels, side):
    return {button: text for button, text in labels[side]}


class RemoteLabelTest(unittest.TestCase):
    def test_idle_buttons_have_no_label(self):
        labels = ch.remoteLabels(IDLE)
        self.assertNotIn("B", buttons(labels, "right"))
        self.assertNotIn("trigger", buttons(labels, "right"))
        self.assertNotIn("trigger", buttons(labels, "left"))
        self.assertNotIn("Y", buttons(labels, "left"))

    def test_tool_and_slice_bring_their_labels(self):
        labels = ch.remoteLabels(IDLE._replace(tool=True, sliceShown=True))
        self.assertEqual(buttons(labels, "right")["B"], "apply cut")
        self.assertEqual(buttons(labels, "right")["trigger"], "slice up")
        self.assertEqual(buttons(labels, "left")["trigger"], "slice down")
        self.assertEqual(buttons(labels, "left")["Y"], "grow tool")

    def test_menu_changes_what_the_buttons_say(self):
        labels = ch.remoteLabels(IDLE._replace(menuOpen=True))
        self.assertEqual(buttons(labels, "left")["menu"], "close menu")
        self.assertEqual(buttons(labels, "left")["stick"], "move in menu, right picks")
        self.assertEqual(buttons(labels, "right")["trigger"], "pick row")

    def test_explorer_turns_x_into_close(self):
        labels = ch.remoteLabels(IDLE._replace(menuOpen=True, browserOpen=True, tool=True))
        self.assertEqual(buttons(labels, "left")["X"], "close explorer")
        self.assertEqual(buttons(labels, "left")["stickClick"], "confirm")

    def test_keyboard_turns_a_into_typing(self):
        self.assertEqual(buttons(ch.remoteLabels(IDLE._replace(keyboardOpen=True)), "right")["A"], "type key")

    def test_a_alone_has_no_hint_outside_the_keyboard(self):
        self.assertNotIn("A", buttons(ch.remoteLabels(IDLE), "right"))

    def test_no_side_has_more_labels_than_the_pool(self):
        busy = IDLE._replace(menuOpen=True, browserOpen=True, tool=True, sliceShown=True)
        for side, labels in ch.remoteLabels(busy).items():
            self.assertLessEqual(len(labels), ch.POOL, side)


class HandCardTest(unittest.TestCase):
    def test_circles_show_only_with_a_slice(self):
        self.assertNotIn("Pinch + circles: slice", ch.handCards(IDLE)["right"])
        self.assertIn("Pinch + circles: slice", ch.handCards(IDLE._replace(sliceShown=True))["right"])

    def test_menu_adds_point_and_pinch(self):
        self.assertEqual(ch.handCards(IDLE._replace(menuOpen=True))["right"][0], "Point + pinch: pick row")


class LayoutTest(unittest.TestCase):
    def test_labels_sit_on_the_outer_side(self):
        for side, sign in (("left", -1.0), ("right", 1.0)):
            for item in ch.columnLayout(side, ch.remoteLabels(IDLE)[side]):
                self.assertGreater(sign * item["centre"][0], ch.COLUMN_X_M)
                self.assertGreater(sign * (item["centre"][0] - item["anchor"][0]), 0.0)

    def test_rows_do_not_overlap(self):
        items = ch.columnLayout("right", ch.remoteLabels(IDLE._replace(tool=True, sliceShown=True))["right"])
        ys = [item["centre"][1] for item in items]
        self.assertTrue(all(a - b >= ch.ROW_M - 1e-9 for a, b in zip(ys, ys[1:])))

    def test_a_hint_plane_takes_the_head_axes(self):
        m = vtk.vtkMatrix4x4()
        head = _head(roll=30.0, pitch=-80.0)
        self.assertTrue(ch.viewMatrix([0, 0, -1], head, 2.0, m))
        for r in range(3):
            for c in range(3):
                self.assertAlmostEqual(m.GetElement(r, c), head.GetElement(r, c) * 2.0)


def _head(roll=0.0, pitch=0.0, position=(0.0, 0.0, 0.0)):
    t = vtk.vtkTransform()
    t.Translate(*position)
    t.RotateX(pitch)
    t.RotateZ(roll)
    return t.GetMatrix()


def _axes(matrix):
    return [[matrix.GetElement(r, c) / math.sqrt(sum(matrix.GetElement(k, c) ** 2 for k in range(3))) for r in range(3)]
            for c in range(3)]


class FacingViewTest(unittest.TestCase):
    def assertSameAxes(self, a, b):
        for u, v in zip(_axes(a), _axes(b)):
            for x, y in zip(u, v):
                self.assertAlmostEqual(x, y)

    def test_hand_cards_face_the_view_when_looking_down_with_a_tilted_head(self):
        hints = ch.CommandHints()
        hints.kind = ch.HANDS
        pose = vtk.vtkMatrix4x4()
        pose.SetElement(1, 3, -0.5)
        head = _head(roll=25.0, pitch=-85.0)
        hints.update(IDLE, {"left": pose, "right": pose}, head, 1.0)
        self.assertSameAxes(hints.groups["right"].matrix, head)

    def test_remote_columns_face_the_view_whatever_the_remote_roll(self):
        hints = ch.CommandHints()
        t = vtk.vtkTransform()
        t.Translate(0.1, -0.3, -0.4)
        t.RotateZ(90.0)
        t.RotateX(40.0)
        pose = t.GetMatrix()
        head = _head(roll=-15.0, pitch=-30.0)
        hints.update(IDLE, {"left": pose, "right": pose}, head, 2.0)
        self.assertSameAxes(hints.groups["right"].matrix, head)

    def test_leaders_end_on_their_buttons(self):
        hints = ch.CommandHints()
        t = vtk.vtkTransform()
        t.Translate(0.1, -0.3, -0.4)
        t.RotateZ(90.0)
        pose = t.GetMatrix()
        hints.update(IDLE, {"left": pose, "right": pose}, _head(roll=10.0), 2.0)
        group = hints.groups["right"]
        labels = ch.remoteLabels(IDLE)["right"]
        end = group.leaderData.GetPoints().GetPoint(1)
        world = group.matrix.MultiplyPoint(tuple(end) + (1.0,))
        anchor = [a * 2.0 for a in ch.ANCHORS_M["right"][labels[0][0]]]
        expected = pose.MultiplyPoint(tuple(anchor) + (1.0,))
        for i in range(3):
            self.assertAlmostEqual(world[i], expected[i])


class GroupTest(unittest.TestCase):
    def test_column_shows_one_label_per_button_and_hides_the_rest(self):
        hints = ch.CommandHints()
        pose = vtk.vtkMatrix4x4()
        hints.update(IDLE, {"left": pose, "right": pose}, _head(position=(0, 0, 1)), 1.0)
        right = hints.groups["right"]
        shown = [label for label in right.labels if label.text.GetVisibility()]
        self.assertEqual(len(shown), len(ch.remoteLabels(IDLE)["right"]))
        self.assertTrue(right.leaders.GetVisibility())
        self.assertEqual(right.leaderData.GetNumberOfLines(), len(shown))

    def test_hands_show_cards_without_leaders(self):
        hints = ch.CommandHints()
        hints.kind = ch.HANDS
        pose = vtk.vtkMatrix4x4()
        pose.SetElement(2, 3, -0.4)
        hints.update(IDLE, {"left": pose, "right": pose}, _head(), 1.0)
        right = hints.groups["right"]
        self.assertEqual(sum(1 for label in right.labels if label.text.GetVisibility()), len(ch.handCards(IDLE)["right"]))
        self.assertFalse(right.leaders.GetVisibility())

    def test_missing_pose_hides_that_side(self):
        hints = ch.CommandHints()
        hints.update(IDLE, {"right": vtk.vtkMatrix4x4()}, _head(position=(0, 0, 1)), 1.0)
        self.assertFalse(any(label.text.GetVisibility() for label in hints.groups["left"].labels))


if __name__ == "__main__":
    unittest.main()
