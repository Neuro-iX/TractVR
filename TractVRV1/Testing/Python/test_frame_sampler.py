import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import frame_sampler as fs

WAIT = ["ntdll.dll+0x1  NtWaitForSingleObject+0x14", "LibOVRRT64_1.dll+0x2  xrWaitFrame+0x10",
        "vtkRenderingOpenXR-9.4.dll+0x3  vtkOpenXRManager::WaitAndBeginFrame+0x5"]
RENDER = ["nvoglv64.dll+0x9  DrvValidateVersion+0x1", "vtkRenderingOpenXR-9.4.dll+0x4  vtkOpenXRRenderWindow::Render+0x8"]


class LeafTest(unittest.TestCase):
    def test_skips_system_frames(self):
        self.assertEqual(fs.leaf(WAIT), "LibOVRRT64_1.dll!xrWaitFrame")

    def test_frame_without_symbol_names_the_module(self):
        self.assertEqual(fs.leaf(["somelib.dll+0x10"]), "somelib.dll!somelib.dll")

    def test_empty_stack(self):
        self.assertEqual(fs.leaf([]), "no stack")


class ReportTest(unittest.TestCase):
    def test_shares_add_up_per_sample(self):
        leaves, modules, symbols = fs.tally([WAIT, WAIT, WAIT, RENDER])
        self.assertEqual(leaves["LibOVRRT64_1.dll!xrWaitFrame"], 3)
        self.assertEqual(modules["vtkRenderingOpenXR-9.4.dll"], 4)
        self.assertEqual(symbols["vtkRenderingOpenXR-9.4.dll!vtkOpenXRRenderWindow::Render"], 1)

    def test_report_gives_time_per_second(self):
        text = fs.report([WAIT, WAIT, WAIT, RENDER], 10.0, "room")
        self.assertIn(" 75.0%     750 ms/s  LibOVRRT64_1.dll!xrWaitFrame", text)


class ModulePathTest(unittest.TestCase):
    def test_outermost_first_without_system_or_repeats(self):
        self.assertEqual(fs.modulePath(WAIT), "vtkRenderingOpenXR-9.4.dll > LibOVRRT64_1.dll")

    def test_report_lists_paths(self):
        self.assertIn("vtkRenderingOpenXR-9.4.dll > nvoglv64.dll", fs.report([RENDER], 1.0, "room"))


if __name__ == "__main__":
    unittest.main()
