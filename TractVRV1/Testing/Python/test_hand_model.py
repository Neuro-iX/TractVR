import json
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import hand_model

QUEST = {"interaction_profile": "/interaction_profiles/oculus/touch_controller",
         "asset_paths": {"left_controller": "meta_quest_touch_plus/left.glb", "right_controller": "meta_quest_touch_plus/right.glb"}}


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mapping = os.path.join(self.tmp.name, hand_model.MAPPING_FILE)
        with open(self.mapping, "w") as f:
            json.dump([QUEST], f)

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        with open(self.mapping) as f:
            return json.load(f)

    def test_adds_the_hand_entry_and_keeps_the_remotes(self):
        hand_model.install(self.tmp.name)
        self.assertEqual(self.read(), [QUEST, hand_model.handEntry()])
        self.assertTrue(os.path.isfile(os.path.join(self.tmp.name, hand_model.HAND_FOLDER, hand_model.HAND_FILE)))

    def test_keeps_the_original_once(self):
        hand_model.install(self.tmp.name)
        with open(self.mapping + hand_model.BACKUP_SUFFIX) as f:
            self.assertEqual(json.load(f), [QUEST])

    def test_second_install_changes_nothing(self):
        hand_model.install(self.tmp.name)
        self.assertEqual(hand_model.install(self.tmp.name), [])
        self.assertEqual(len(self.read()), 2)


class GlbTest(unittest.TestCase):
    def test_chunks_are_aligned_and_sized(self):
        data = hand_model.triangleGlb()
        magic, version, total = struct.unpack_from("<III", data, 0)
        jsonLength, _ = struct.unpack_from("<II", data, 12)
        binLength, binKind = struct.unpack_from("<II", data, 20 + jsonLength)
        self.assertEqual((magic, version, total), (0x46546C67, 2, len(data)))
        self.assertEqual(jsonLength % 4, 0)
        self.assertEqual(binKind, hand_model.BIN_CHUNK)
        self.assertEqual(20 + jsonLength + 8 + binLength, len(data))

    def test_has_the_texture_parts_vtk_openxr_reads(self):
        data = hand_model.triangleGlb()
        jsonLength, _ = struct.unpack_from("<II", data, 12)
        document = json.loads(data[20:20 + jsonLength])
        binary = data[20 + jsonLength + 8:]
        primitive = document["meshes"][0]["primitives"][0]
        coords = document["accessors"][primitive["attributes"]["TEXCOORD_0"]]
        self.assertEqual((coords["count"], coords["type"], coords["componentType"]), (3, "VEC2", 5126))
        texture = document["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        image = document["images"][document["textures"][texture]["source"]]
        view = document["bufferViews"][image["bufferView"]]
        png = binary[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        self.assertEqual(image["mimeType"], "image/png")
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
