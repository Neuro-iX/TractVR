import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib.hang_stack import Heartbeat


class HeartbeatTest(unittest.TestCase):
    def test_load_of_ten_seconds_is_not_captured(self):
        heartbeat = Heartbeat(0.0)
        self.assertFalse(heartbeat.stalled(10.0))

    def test_stall_of_fifteen_seconds_is_captured(self):
        heartbeat = Heartbeat(0.0)
        self.assertTrue(heartbeat.stalled(15.0))

    def test_beat_restarts_the_count(self):
        heartbeat = Heartbeat(0.0)
        heartbeat.beat(10.0)
        self.assertFalse(heartbeat.stalled(20.0))
        self.assertTrue(heartbeat.stalled(25.0))


if __name__ == "__main__":
    unittest.main()
