import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import vr_wrappers


class WrapperFolderTest(unittest.TestCase):
    def test_finds_the_extension_vtkmodules_from_its_loadable_modules_path(self):
        with tempfile.TemporaryDirectory() as root:
            ext = os.path.join(root, "SlicerVirtualReality")
            loadable = os.path.join(ext, "lib", "Slicer-5.12", "qt-loadable-modules")
            wrappers = os.path.join(ext, "bin", "Python", "vtkmodules")
            os.makedirs(loadable)
            os.makedirs(wrappers)
            self.assertEqual(vr_wrappers.wrapperFolder([root, loadable]), os.path.normpath(wrappers))

    def test_no_extension_gives_none(self):
        self.assertIsNone(vr_wrappers.wrapperFolder([tempfile.gettempdir()]))


if __name__ == "__main__":
    unittest.main()
