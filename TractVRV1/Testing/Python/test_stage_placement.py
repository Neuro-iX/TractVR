import math
import os
import sys
import unittest

import vtk

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import stage_placement as sp


def _matrix(scale, yawDeg, head):
    t = vtk.vtkTransform()
    t.Translate(*head)
    t.RotateY(yawDeg)
    m = vtk.vtkMatrix4x4()
    m.DeepCopy(t.GetMatrix())
    p = vtk.vtkTransform()
    p.Scale(scale, scale, scale)
    physicalToWorld = vtk.vtkMatrix4x4()
    physicalToWorld.DeepCopy(p.GetMatrix())
    return physicalToWorld, m


def _physical(placed, world):
    inverse = vtk.vtkMatrix4x4()
    vtk.vtkMatrix4x4.Invert(placed, inverse)
    return inverse.MultiplyPoint((*world, 1.0))[:3]


class StartDistanceTest(unittest.TestCase):
    def check(self, yawDeg):
        scale = 1000.0
        physicalToWorld, head = _matrix(scale, yawDeg, (200.0, 1600.0, -300.0))
        pivot = (40.0, 20.0, 10.0)
        stage, tableLocal, placed = sp.stagePlacement(physicalToWorld, head, pivot, 60.0)
        headPhysical = [head.GetElement(r, 3) / scale for r in range(3)]
        pivotPhysical = _physical(placed, pivot)
        flat = math.hypot(pivotPhysical[0] - headPhysical[0], pivotPhysical[2] - headPhysical[2])
        self.assertAlmostEqual(flat, 1.5, places=6)
        table = stage.MultiplyPoint((*tableLocal, 1.0))[:3]
        self.assertAlmostEqual(table[0], pivotPhysical[0], places=6)
        self.assertAlmostEqual(table[2], pivotPhysical[2], places=6)
        self.assertGreater(pivotPhysical[1], table[1])

    def test_bundle_starts_1_5_m_ahead_above_the_steps(self):
        self.check(0.0)

    def test_any_heading(self):
        self.check(70.0)

    def test_steps_keep_their_place_in_the_stage(self):
        _, tableLocal, _ = sp.stagePlacement(*_matrix(1000.0, 0.0, (0.0, 1600.0, 0.0)), (0.0, 0.0, 0.0), 60.0)
        self.assertEqual((tableLocal[0], tableLocal[2]), (0.0, -sp.TABLE_DISTANCE_M))


class ZoomShiftTest(unittest.TestCase):
    def test_room_zoom_follows_the_gaze_with_height(self):
        shift = sp.zoomShift((1000.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, -3.0, -4.0), 0.8, False)
        for got, want in zip(shift, (0.0, -120.0, -160.0)):
            self.assertAlmostEqual(got, want)

    def test_passthrough_zoom_heads_for_the_bundle(self):
        shift = sp.zoomShift((1000.0, 500.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, -1.0), 0.8, True)
        for got, want in zip(shift, (200.0, 100.0, 0.0)):
            self.assertAlmostEqual(got, want)


if __name__ == "__main__":
    unittest.main()
