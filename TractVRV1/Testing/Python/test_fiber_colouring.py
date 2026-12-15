import importlib.util
import os
import unittest

import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
spec = importlib.util.spec_from_file_location("fiber_colouring", os.path.join(_LIB, "fiber_colouring.py"))
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)


def bundle(tracks, shuffle=False):
    points = np.concatenate(tracks)
    ids = np.arange(len(points))
    if shuffle:
        ids = np.random.default_rng(0).permutation(len(points))
    stored = np.zeros_like(points)
    stored[ids] = points
    vtkPoints = vtk.vtkPoints()
    for p in stored:
        vtkPoints.InsertNextPoint(*p)
    lines = vtk.vtkCellArray()
    k = 0
    for track in tracks:
        lines.InsertNextCell(len(track))
        for _ in track:
            lines.InsertCellPoint(int(ids[k]))
            k += 1
    polyData = vtk.vtkPolyData()
    polyData.SetPoints(vtkPoints)
    polyData.SetLines(lines)
    return polyData


def sBundle(radii, angles, points=60):
    t = np.linspace(0.0, 1.0, points)
    centre = np.stack([t * 80.0, 15.0 * np.sin(t * 2 * np.pi), np.zeros_like(t)], 1)
    tangent = np.gradient(centre, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.stack([-tangent[:, 1], tangent[:, 0], np.zeros_like(t)], 1)
    binormal = np.cross(tangent, normal)
    return [centre + r * (np.cos(a) * normal + np.sin(a) * binormal) for r, a in zip(radii, angles)]


def perFiber(polyData):
    values = vtk_to_numpy(polyData.GetPointData().GetArray(fc.ARRAY_NAME))
    fibers = fc.Fibers(polyData)
    out = []
    for f in range(fibers.count):
        ids = fibers.conn[fibers.offsets[f]:fibers.offsets[f + 1]]
        out.append(set(values[ids].tolist()))
    return out


class OneColourPerFiberTest(unittest.TestCase):
    def test_every_scheme_gives_each_fiber_one_value_even_with_shuffled_point_ids(self):
        rng = np.random.default_rng(1)
        tracks = sBundle(rng.uniform(0, 5, 40), rng.uniform(0, 2 * np.pi, 40))
        for scheme in fc.SCHEMES[1:]:
            polyData = bundle(tracks, shuffle=True)
            values, table = fc.colourPolyData(scheme, polyData)
            stored = perFiber(polyData)
            self.assertTrue(all(len(s) == 1 for s in stored), scheme)
            self.assertEqual([s.pop() for s in stored], values.tolist(), scheme)
            self.assertLess(values.max(), len(table), scheme)


class RadialTest(unittest.TestCase):
    def test_core_fibers_rank_below_edge_fibers_along_an_s_bend(self):
        rng = np.random.default_rng(2)
        radii = np.concatenate([rng.uniform(0, 1.5, 200), rng.uniform(5, 7, 60)])
        tracks = sBundle(radii, rng.uniform(0, 2 * np.pi, len(radii)))
        values, _ = fc.colourPolyData("Radial", bundle(tracks))
        self.assertLess(values[:200].max(), values[200:].min())

    def test_core_ranks_lowest_when_a_one_sided_fan_pulls_the_centroid_away(self):
        rng = np.random.default_rng(5)
        radii = np.concatenate([rng.uniform(0, 1.0, 200), rng.uniform(3, 15, 80)])
        angles = np.concatenate([rng.uniform(0, 2 * np.pi, 200), rng.uniform(-0.3, 0.3, 80)])
        values, _ = fc.colourPolyData("Radial", bundle(sBundle(radii, angles)))
        self.assertLess(values[:200].max(), values[200:].min())

    def test_ramp_runs_from_medium_blue_to_light_violet(self):
        table = fc.rampTable()
        np.testing.assert_allclose(table[0], (0.20, 0.40, 1.00))
        np.testing.assert_allclose(table[-1], (0.85, 0.65, 1.00))
        self.assertEqual(len(table), 256)


class LengthTest(unittest.TestCase):
    def test_longer_fiber_gets_higher_bin(self):
        tracks = [np.stack([np.linspace(0, n, n + 1), np.full(n + 1, y), np.zeros(n + 1)], 1)
                  for y, n in enumerate((30, 10, 50, 20))]
        values, _ = fc.colourPolyData("Length", bundle(tracks))
        self.assertEqual(list(np.argsort(values)), [1, 3, 0, 2])
        self.assertEqual(values.max(), 255)


class DistinctTest(unittest.TestCase):
    def test_neighbours_in_file_order_get_different_colours(self):
        rng = np.random.default_rng(3)
        tracks = sBundle(rng.uniform(0, 5, 300), rng.uniform(0, 2 * np.pi, 300))
        values, table = fc.colourPolyData("Distinct", bundle(tracks))
        colours = table[values]
        self.assertTrue((np.abs(np.diff(colours, axis=0)).sum(1) > 0.2).all())


class ClustersTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(4)
        line = lambda y, z, flip=False: (lambda p: p[::-1] if flip else p)(
            np.stack([np.linspace(0, 60, 30), np.full(30, y), np.full(30, z)], 1))
        self.tracks = ([line(rng.uniform(0, 2), rng.uniform(0, 2), i % 2 == 0) for i in range(40)]
                       + [line(40 + rng.uniform(0, 2), rng.uniform(0, 2)) for _ in range(25)]
                       + [line(0, 90)])

    def test_separate_groups_get_their_own_colour_and_strays_are_grey(self):
        values, table = fc.colourPolyData("Clusters", bundle(self.tracks))
        self.assertEqual(set(values[:40]), {1})
        self.assertEqual(set(values[40:65]), {2})
        self.assertEqual(values[65], 0)
        np.testing.assert_allclose(table[0], fc.CLUSTER_GREY)

    def test_fibers_outside_the_sample_join_their_group(self):
        old = fc.CLUSTER_SAMPLE
        fc.CLUSTER_SAMPLE = 10
        try:
            values, _ = fc.colourPolyData("Clusters", bundle(self.tracks))
        finally:
            fc.CLUSTER_SAMPLE = old
        self.assertEqual(len(set(values[:40])), 1)
        self.assertEqual(len(set(values[40:65])), 1)
        self.assertNotEqual(values[0], values[40])


class EmptyTest(unittest.TestCase):
    def test_empty_bundle_is_left_alone(self):
        polyData = vtk.vtkPolyData()
        polyData.SetPoints(vtk.vtkPoints())
        values, _ = fc.colourPolyData("Radial", polyData)
        self.assertEqual(len(values), 0)


if __name__ == "__main__":
    unittest.main()
