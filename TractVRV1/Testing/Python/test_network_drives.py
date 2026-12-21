import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import network_drives as nd


class SilentDrivesTest(unittest.TestCase):
    def test_reports_only_the_drive_that_does_not_answer(self):
        release = threading.Event()
        self.addCleanup(release.set)

        def probe(drive):
            if drive == "S:\\":
                release.wait(10.0)
            return True

        started = time.monotonic()
        self.assertEqual(nd.silentDrives(["C:\\", "S:\\"], 0.3, probe), ["S:\\"])
        self.assertLess(time.monotonic() - started, 2.0)

    def test_no_drives_waits_for_nothing(self):
        self.assertEqual(nd.silentDrives([], 5.0), [])


if __name__ == "__main__":
    unittest.main()
