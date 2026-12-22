import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from TractVRV1Lib import start_placement as sp

AHEAD = (0.0, 0.0, -1.0)
LEFT = (-1.0, 0.0, 0.0)


def _run(placement, poses, step=1.0 / 72.0, start=0.0):
    results = []
    t = start
    for position, forward in poses:
        result = placement.sample(position, forward, t)
        if result is not None:
            results.append((round(t, 3), result[0]))
        t += step
    return results, t


class SettleTest(unittest.TestCase):
    def test_a_moving_head_waits_and_a_steady_head_places_once(self):
        placement = sp.StartPlacement()
        placement.arm()
        moving = [((0.0, 0.0, 0.002 * k), AHEAD) for k in range(72)]
        results, t = _run(placement, moving)
        self.assertEqual(results, [])
        results, _ = _run(placement, [((0.0, 0.0, 0.2), AHEAD)] * 72, start=t)
        self.assertEqual([name for _, name in results], ["steady"])
        self.assertFalse(placement.pending)

    def test_a_head_never_steady_is_placed_after_the_limit(self):
        placement = sp.StartPlacement()
        placement.arm()
        poses = [((0.0, 0.0, 0.0), AHEAD if k % 2 else LEFT) for k in range(int(72 * 11))]
        results, _ = _run(placement, poses)
        results = [r for r in results if r[1] != "jump"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][1], "timeout")
        self.assertGreaterEqual(results[0][0], sp.HEAD_SETTLE_MAX_S)


class JumpTest(unittest.TestCase):
    def _placed(self):
        placement = sp.StartPlacement()
        placement.arm()
        _, t = _run(placement, [((0.0, 0.0, 0.0), AHEAD)] * 72)
        self.assertFalse(placement.pending)
        return placement, t

    def test_an_origin_jump_after_placement_places_again(self):
        placement, t = self._placed()
        results, _ = _run(placement, [((0.0, 0.0, 0.0), AHEAD), ((1.2, 0.0, 0.5), LEFT)], start=t)
        self.assertEqual([name for _, name in results], ["jump"])

    def test_a_fast_head_turn_is_not_a_jump(self):
        placement, t = self._placed()
        turn = []
        for k in range(30):
            angle = k * 0.07
            turn.append(((0.0, 0.0, 0.0), (-math.sin(angle), 0.0, -math.cos(angle))))
        results, _ = _run(placement, turn, start=t)
        self.assertEqual(results, [])

    def test_small_turns_between_updates_in_one_frame_are_not_jumps(self):
        placement, t = self._placed()
        poses = [((0.0, 0.0, 0.0), (-math.sin(math.radians(k)), 0.0, -math.cos(math.radians(k)))) for k in range(10)]
        results, _ = _run(placement, poses, step=0.0005, start=t)
        self.assertEqual(results, [])

    def test_putting_the_headset_on_places_again_once_the_head_settles(self):
        placement, t = self._placed()
        lift = [((0.0, 0.01 * k, 0.0), AHEAD) for k in range(50)]
        results, t = _run(placement, lift, start=t)
        self.assertEqual(results, [])
        results, _ = _run(placement, [((0.0, 0.5, 0.0), AHEAD)] * 72, start=t)
        self.assertEqual([name for _, name in results], ["moved"])

    def test_a_small_settled_shift_keeps_the_bundle(self):
        placement, t = self._placed()
        results, _ = _run(placement, [((0.1, 0.0, 0.0), AHEAD)] * 144, start=t)
        self.assertEqual(results, [])

    def test_no_jump_watch_after_the_window(self):
        placement, t = self._placed()
        _run(placement, [((0.0, 0.0, 0.0), AHEAD)], start=t + sp.START_JUMP_WATCH_S + 1.0)
        results, _ = _run(placement, [((2.0, 0.0, 0.0), LEFT)], start=t + sp.START_JUMP_WATCH_S + 2.0)
        self.assertEqual(results, [])
        self.assertFalse(placement.active)


if __name__ == "__main__":
    unittest.main()
