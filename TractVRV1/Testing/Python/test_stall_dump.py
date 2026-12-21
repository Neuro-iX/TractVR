import io
import os
import sys
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import stall_dump


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def waitHere(started, release):
    started.set()
    release.wait(5.0)


class StallDumperTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.out = io.StringIO()
        self.dumper = stall_dump.StallDumper(self.out, 5.0, clock=self.clock)

    def test_not_due_before_the_stall_time(self):
        self.clock.now = 4.9
        self.assertFalse(self.dumper.due(self.clock.now))

    def test_due_after_the_stall_time(self):
        self.clock.now = 5.0
        self.assertTrue(self.dumper.due(self.clock.now))

    def test_beat_restarts_the_count(self):
        self.clock.now = 4.0
        self.dumper.beat()
        self.clock.now = 8.0
        self.assertFalse(self.dumper.due(self.clock.now))

    def test_dumps_once_per_stall_period(self):
        self.clock.now = 5.0
        self.dumper.dump(self.clock.now)
        self.clock.now = 9.0
        self.assertFalse(self.dumper.due(self.clock.now))
        self.clock.now = 10.0
        self.assertTrue(self.dumper.due(self.clock.now))

    def test_dump_shows_the_other_threads_stack_and_the_mark(self):
        started, release = threading.Event(), threading.Event()
        thread = threading.Thread(target=waitHere, args=(started, release), name="sleeper")
        thread.start()
        started.wait(5.0)
        try:
            self.dumper.dump(5.0)
        finally:
            release.set()
            thread.join()
        text = self.out.getvalue()
        self.assertIn(stall_dump.STALL_MARK, text)
        self.assertIn("sleeper", text)
        self.assertIn("waitHere", text)


if __name__ == "__main__":
    unittest.main()
