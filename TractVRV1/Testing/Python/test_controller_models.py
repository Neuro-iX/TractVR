import json
import math
import os
import struct
import sys
import shutil
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import controller_models as cm

BINARY = struct.pack("<II", 8, 0x004E4942) + b"\x01\x02\x03\x04\x05\x06\x07\x08"


def writeModel(path):
    body = json.dumps({"nodes": [{"name": "world", "children": [1]}, {"name": "geometry_0", "mesh": 0}]}).encode()
    body += b" " * (-len(body) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", cm.GLB_MAGIC, 2, 20 + len(body) + len(BINARY))
                + struct.pack("<II", len(body), cm.JSON_CHUNK) + body + BINARY)


def rotate(matrix, point):
    return [sum(matrix[col * 4 + row] * point[col] for col in range(3)) for row in range(3)]


def place(matrix, point):
    return [sum(matrix[col * 4 + row] * point[col] for col in range(3)) + matrix[12 + row] for row in range(3)]


class FitMatrixTest(unittest.TestCase):
    def test_positive_pitch_raises_the_front(self):
        front = rotate(cm.fitMatrix((45.0, 0.0, 0.0)), [0.0, 0.0, -1.0])
        self.assertAlmostEqual(front[1], math.sqrt(0.5))
        self.assertAlmostEqual(front[2], -math.sqrt(0.5))

    def test_down_and_back_move_the_model_origin(self):
        self.assertEqual(place(cm.fitMatrix((45.0, 15.0, 40.0)), [0.0, 0.0, 0.0]), [0.0, -0.015, 0.04])

    def test_size_scales_the_model_but_not_the_shift(self):
        matrix = cm.fitMatrix((0.0, 15.0, 40.0, 110.0))
        self.assertAlmostEqual(place(matrix, [0.1, 0.0, 0.0])[0], 0.11)
        self.assertEqual(place(matrix, [0.0, 0.0, 0.0]), [0.0, -0.015, 0.04])


class CorrectInstalledTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        os.makedirs(os.path.join(self.folder, cm.QUEST_FOLDER))
        self.paths = [os.path.join(self.folder, cm.QUEST_FOLDER, f"{hand}.glb") for hand in cm.HANDS]
        for path in self.paths:
            writeModel(path)
        with open(self.paths[0], "rb") as f:
            self.original = f.read()

    def test_tilts_both_hands_and_keeps_the_binary_chunk(self):
        self.assertEqual(cm.correctInstalled(self.folder, (45.0, 15.0, 40.0)), self.paths)
        document, rest = cm._read(self.paths[0])
        self.assertEqual(document["nodes"][0]["matrix"], cm.fitMatrix((45.0, 15.0, 40.0)))
        self.assertEqual(document["nodes"][1], {"name": "geometry_0", "mesh": 0})
        self.assertEqual(rest, BINARY)

    def test_second_run_changes_nothing(self):
        cm.correctInstalled(self.folder, (45.0, 15.0, 40.0))
        self.assertEqual(cm.correctInstalled(self.folder, (45.0, 15.0, 40.0)), [])

    def test_new_angle_starts_from_the_original(self):
        cm.correctInstalled(self.folder, (45.0, 15.0, 40.0))
        cm.correctInstalled(self.folder, (30.0, 15.0, 40.0))
        self.assertEqual(cm._read(self.paths[0])[0]["nodes"][0]["matrix"], cm.fitMatrix((30.0, 15.0, 40.0)))
        with open(cm.originalPath(self.paths[0]), "rb") as f:
            self.assertEqual(f.read(), self.original)

    def test_zero_restores_the_original(self):
        cm.correctInstalled(self.folder, (45.0, 15.0, 40.0))
        cm.correctInstalled(self.folder, cm.NO_FIT)
        with open(self.paths[0], "rb") as f:
            self.assertEqual(f.read(), self.original)

    def test_model_from_the_pitch_only_version_is_refitted(self):
        cm.fitGlb(self.paths[0], self.paths[0] + ".tmp", (45.0, 0.0, 0.0))
        with open(cm.originalPath(self.paths[0]), "wb") as f:
            f.write(self.original)
        document, rest = cm._read(self.paths[0] + ".tmp")
        document["nodes"][0]["extras"] = {"tractvrPitchDeg": 45.0}
        cm._write(self.paths[0], document, rest)
        self.assertEqual(cm.glbFit(self.paths[0]), (45.0, 0.0, 0.0, 100.0))
        self.assertIn(self.paths[0], cm.correctInstalled(self.folder, (45.0, 15.0, 40.0)))

    def test_model_from_the_three_value_version_is_resized(self):
        cm.correctInstalled(self.folder, (45.0, 15.0, 40.0))
        self.assertEqual(cm.glbFit(self.paths[0]), (45.0, 15.0, 40.0, 100.0))
        self.assertEqual(cm.correctInstalled(self.folder, (45.0, 15.0, 40.0, 110.0)), self.paths)

    def test_refuses_a_tilted_model_without_its_original(self):
        cm.correctInstalled(self.folder, (45.0, 15.0, 40.0))
        os.remove(cm.originalPath(self.paths[0]))
        with self.assertRaises(ValueError):
            cm.correctInstalled(self.folder, (30.0, 15.0, 40.0))


if __name__ == "__main__":
    unittest.main()
