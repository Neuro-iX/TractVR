import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import hand_menu

ACTIONS = {
    "default_bindings": [{"binding_url": "vtk_openxr_binding_oculus_touch_controller.json", "controller_type": "oculus_touch"}],
    "actions": [{"name": "left_menu_click", "type": "boolean"}, {"name": "right_trigger_click", "type": "boolean"}],
}


class HandMenuTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = os.path.join(self.tmp.name, "share", "Slicer-5.12", "qt-loadable-modules", "VirtualReality", "xr_actions")
        os.makedirs(self.folder)
        self.actionsPath = os.path.join(self.folder, hand_menu.ACTIONS_FILE)
        with open(self.actionsPath, "w") as f:
            json.dump(ACTIONS, f)

    def tearDown(self):
        self.tmp.cleanup()

    def readActions(self):
        with open(self.actionsPath) as f:
            return json.load(f)

    def test_finds_the_folder_from_the_module_path(self):
        modulePath = os.path.join(self.tmp.name, "lib", "Slicer-5.12", "qt-loadable-modules", "qSlicerVirtualRealityModule.dll")
        self.assertEqual(hand_menu.xrActionsFolder(modulePath), self.folder)

    def test_install_adds_the_hand_binding_and_keeps_the_controllers(self):
        self.assertTrue(hand_menu.install(self.folder))
        types = [d["controller_type"] for d in self.readActions()["default_bindings"]]
        self.assertEqual(types, ["oculus_touch", "khr_simple"])
        with open(os.path.join(self.folder, hand_menu.BINDING_FILE)) as f:
            binding = json.load(f)
        sources = [(s["path"], s["inputs"]["click"]["output"]) for s in binding["bindings"]["vtk-actions"]["sources"]
                   if "click" in s["inputs"]]
        self.assertEqual(sources, [("/user/hand/left/input/menu", "left_menu_click"),
                                   ("/user/hand/left/input/select", "left_menu_click"),
                                   ("/user/hand/right/input/select", "right_trigger_click")])

    def test_install_rewrites_an_older_hand_binding(self):
        hand_menu.install(self.folder)
        with open(os.path.join(self.folder, hand_menu.BINDING_FILE), "w") as f:
            json.dump({"interaction_profile": "old"}, f)
        self.assertTrue(hand_menu.install(self.folder))

    def test_hands_drive_the_controller_poses(self):
        hand_menu.install(self.folder)
        with open(os.path.join(self.folder, hand_menu.BINDING_FILE)) as f:
            binding = json.load(f)
        poses = {(s["path"], s["inputs"]["pose"]["output"]) for s in binding["bindings"]["vtk-actions"]["sources"]
                 if "pose" in s["inputs"]}
        self.assertIn(("/user/hand/left/input/aim", "handpose"), poses)
        self.assertIn(("/user/hand/right/input/aim", "handpose"), poses)

    def test_second_install_changes_nothing(self):
        hand_menu.install(self.folder)
        self.assertFalse(hand_menu.install(self.folder))
        self.assertEqual(len(self.readActions()["default_bindings"]), 2)

    def test_original_is_kept_once(self):
        hand_menu.install(self.folder)
        with open(self.actionsPath + hand_menu.BACKUP_SUFFIX) as f:
            self.assertEqual(json.load(f), ACTIONS)

    def test_skips_a_manifest_without_the_menu_action(self):
        with open(self.actionsPath, "w") as f:
            json.dump({"default_bindings": [], "actions": []}, f)
        self.assertFalse(hand_menu.install(self.folder))
        self.assertFalse(os.path.exists(os.path.join(self.folder, hand_menu.BINDING_FILE)))
