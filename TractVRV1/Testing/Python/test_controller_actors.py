import os
import sys
import tempfile
import unittest

import vtk

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import controller_actors as ca
from TractVRV1Lib import hand_model


def pose(x):
    m = vtk.vtkMatrix4x4()
    m.SetElement(0, 3, x)
    return m


class ControllerActorsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, ca.REMOTE_FOLDER))
        for side in ("left", "right"):
            with open(ca.remoteModelPath(self.tmp.name, side), "wb") as f:
                f.write(hand_model.triangleGlb())
        self.actors = ca.ControllerActors()
        self.assertTrue(self.actors.build(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def visible(self):
        return {side: [k for k, a in kinds.items() if a.GetVisibility()] for side, kinds in self.actors.actors.items()}

    def test_each_hand_draws_the_model_of_its_mode(self):
        self.actors.update({"left": ca.HANDS, "right": ca.REMOTES}, {"left": pose(1), "right": pose(2)}, 1000.0)
        self.assertEqual(self.visible(), {"left": [ca.HANDS], "right": [ca.REMOTES]})

    def test_remote_follows_the_pose_at_world_scale(self):
        self.actors.update({"left": None, "right": ca.REMOTES}, {"right": pose(250)}, 1000.0)
        matrix = self.actors.actors["right"][ca.REMOTES].GetUserMatrix()
        self.assertEqual((matrix.GetElement(0, 3), matrix.GetElement(0, 0)), (250, 1000.0))

    def test_hidden_or_untracked_hands_draw_nothing(self):
        self.actors.update(ca.wantedKinds({"left": ca.HANDS, "right": ca.REMOTES}, True), {"left": pose(1), "right": pose(2)}, 1.0)
        self.actors.update({"left": ca.HANDS, "right": ca.HANDS}, {}, 1.0)
        self.assertEqual(self.visible(), {"left": [], "right": []})

    def test_remote_model_has_its_texture(self):
        self.assertIsNotNone(self.actors.actors["left"][ca.REMOTES].GetTexture())

    def test_remote_texture_rows_are_flipped_to_vtk_image_order(self):
        path = ca.remoteModelPath(self.tmp.name, "right")
        reader = vtk.vtkGLTFReader()
        reader.SetFileName(path)
        merge = vtk.vtkCompositeDataGeometryFilter()
        merge.SetInputConnection(reader.GetOutputPort())
        merge.Update()
        raw = merge.GetOutput().GetPointData().GetTCoords()
        drawn = ca._readGlb(path)[0].GetPointData().GetTCoords()
        self.assertGreater(raw.GetNumberOfTuples(), 0)
        for i in range(raw.GetNumberOfTuples()):
            u, v = raw.GetTuple2(i)
            self.assertAlmostEqual(drawn.GetTuple2(i)[0], u)
            self.assertAlmostEqual(drawn.GetTuple2(i)[1], 1.0 - v)

    def test_rebuild_while_attached_swaps_the_drawn_actors(self):
        renderer = vtk.vtkRenderer()
        self.actors.attach(renderer)
        self.actors.build(self.tmp.name)
        drawn = {renderer.GetViewProps().GetItemAsObject(i) for i in range(renderer.GetViewProps().GetNumberOfItems())}
        self.assertEqual(drawn, {a for kinds in self.actors.actors.values() for a in kinds.values()})

    def test_missing_remote_files_report_false(self):
        self.assertFalse(ca.ControllerActors().build(tempfile.gettempdir()))


if __name__ == "__main__":
    unittest.main()
