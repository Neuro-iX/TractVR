import os
import sys
import unittest

import vtk

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import scene_text


class VisibleTextCountTest(unittest.TestCase):
    def test_counts_only_shown_text_actors(self):
        renderer = vtk.vtkRenderer()
        for visible in (True, True, False):
            text = vtk.vtkTextActor3D()
            text.SetInput("row")
            text.SetVisibility(visible)
            renderer.AddViewProp(text)
        renderer.AddActor(vtk.vtkActor())
        self.assertEqual(scene_text.visibleTextCount(renderer), 2)

    def test_no_renderer_counts_none(self):
        self.assertEqual(scene_text.visibleTextCount(None), 0)


if __name__ == "__main__":
    unittest.main()
