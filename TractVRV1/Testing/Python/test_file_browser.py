import importlib.util
import os
import tempfile
import unittest

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "TractVRV1Lib")
_spec = importlib.util.spec_from_file_location("file_browser", os.path.join(_LIB, "file_browser.py"))
file_browser = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(file_browser)


def _touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").close()


class FileBrowserTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.drives = [os.path.splitdrive(self.root)[0].upper() + "\\" if os.name == "nt" else "/"]
        _touch(os.path.join(self.root, "b_bundle.VTK"))
        _touch(os.path.join(self.root, "a_bundle.vtp"))
        _touch(os.path.join(self.root, "notes.txt"))
        _touch(os.path.join(self.root, ".hidden.vtk"))
        _touch(os.path.join(self.root, "Zeta", "x.vtk"))
        _touch(os.path.join(self.root, "alpha", "y.vtk"))
        _touch(os.path.join(self.root, "subj01", "mri", "T1.mgz"))

    def tearDown(self):
        self.tmp.cleanup()

    def _labels(self, browser):
        return [e.label for e in browser.entries]

    def test_bundle_mode_lists_folders_then_fiber_files_only(self):
        b = file_browser.FileBrowser("bundle", self.drives, None, self.root)
        self.assertEqual(self._labels(b), ["alpha", "subj01", "Zeta", "a_bundle.vtp", "b_bundle.VTK"])
        self.assertEqual([e.kind for e in b.entries], ["folder"] * 3 + ["file"] * 2)

    def test_subject_mode_marks_freesurfer_folders_and_hides_files(self):
        b = file_browser.FileBrowser("subject", self.drives, None, self.root)
        self.assertEqual([(e.label, e.kind) for e in b.entries],
                         [("alpha", "folder"), ("subj01", "subject"), ("Zeta", "folder")])

    def test_up_returns_to_parent_then_to_this_pc(self):
        b = file_browser.FileBrowser("bundle", self.drives, None, os.path.join(self.root, "alpha"))
        self.assertTrue(b.up())
        self.assertEqual(b.folder, self.root)
        while b.folder != file_browser.ROOT:
            self.assertTrue(b.up())
        self.assertFalse(b.up())
        self.assertEqual(b.title(), "This PC")

    def test_this_pc_lists_drives_and_home(self):
        b = file_browser.FileBrowser("bundle", self.drives, self.root)
        self.assertEqual([e.path for e in b.entries], self.drives + [self.root])

    def test_network_start_folder_falls_back_to_this_pc(self):
        b = file_browser.FileBrowser("bundle", self.drives, None, "\\\\server\\share")
        self.assertEqual(b.folder, file_browser.ROOT)

    def test_unc_paths_are_never_allowed(self):
        self.assertFalse(file_browser.isAllowed("\\\\encrier\\Groupes", self.drives))
        self.assertFalse(file_browser.isAllowed("//wsl.localhost/Ubuntu", self.drives))

    def test_save_mode_pins_shortcuts_then_save_here(self):
        b = file_browser.FileBrowser("save", self.drives, None, self.root, [os.path.join(self.root, "alpha")])
        self.assertEqual([e.kind for e in b.entries[:2]], ["shortcut", "here"])
        self.assertEqual(b.pinnedCount(), 2)
        self.assertEqual(b.entries[1].path, self.root)
        self.assertNotIn("file", [e.kind for e in b.entries])

    def test_save_mode_at_this_pc_has_no_save_here(self):
        b = file_browser.FileBrowser("save", self.drives, None, None, ["C:\\keep"])
        self.assertEqual([e.kind for e in b.entries[:1]], ["shortcut"])
        self.assertNotIn("here", [e.kind for e in b.entries])

    def test_missing_folder_reports_error_and_empty_list(self):
        b = file_browser.FileBrowser("bundle", self.drives, None, self.root)
        b.open(os.path.join(self.root, "gone"))
        self.assertEqual(b.entries, [])
        self.assertIsNotNone(b.error)


if __name__ == "__main__":
    unittest.main()
