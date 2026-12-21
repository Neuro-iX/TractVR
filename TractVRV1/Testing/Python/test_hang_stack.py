import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib.hang_stack import StallRun


def feed(run, samples):
    return [run.sustained(dumps, at) for at, dumps in samples]


class StallRunTest(unittest.TestCase):
    def test_load_of_ten_seconds_is_not_captured(self):
        self.assertFalse(any(feed(StallRun(), [(0, 0), (5, 1), (10, 2), (11, 2), (20, 2)])))

    def test_stall_of_fifteen_seconds_is_captured(self):
        self.assertEqual(feed(StallRun(), [(5, 1), (10, 2), (15, 3)]), [False, False, True])

    def test_short_stalls_apart_do_not_add_up(self):
        self.assertFalse(any(feed(StallRun(), [(5, 1), (10, 2), (30, 2), (35, 3), (40, 4)])))

    def test_late_poll_counts_every_new_dump(self):
        self.assertEqual(feed(StallRun(), [(5, 1), (12, 3)]), [False, True])


if __name__ == "__main__":
    unittest.main()
