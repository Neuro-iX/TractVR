import math

HEAD_STEADY_S = 0.75
HEAD_STEADY_M = 0.03
HEAD_STEADY_DEG = 5.0
HEAD_SETTLE_MAX_S = 10.0
START_JUMP_WATCH_S = 20.0
START_JUMP_M = 0.3
START_JUMP_DEG = 30.0
START_MOVED_M = 0.3
START_MOVED_DEG = 30.0


def _distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def angleDeg(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))))


class StartPlacement:
    def __init__(self):
        self.reset()

    def reset(self):
        self.pending = False
        self.watchUntil = None
        self.settleStartedAt = None
        self.samples = []
        self.last = None
        self.placed = None

    def arm(self):
        self.reset()
        self.pending = True

    @property
    def active(self):
        return self.pending or self.watchUntil is not None

    def sample(self, position, forward, now):
        previous, self.last = self.last, (position, forward, now)
        if self.pending:
            return self._settle(position, forward, now)
        if self.watchUntil is None:
            return None
        if now >= self.watchUntil:
            self.watchUntil = None
            return None
        steady = self._steady(position, forward, now)
        if previous is None:
            return None
        moved = _distance(previous[0], position)
        turned = angleDeg(previous[1], forward)
        if moved > START_JUMP_M or turned > START_JUMP_DEG:
            self._place(position, forward, now)
            return ("jump", moved, turned)
        if not steady:
            return None
        moved = _distance(self.placed[0], position)
        turned = angleDeg(self.placed[1], forward)
        if moved > START_MOVED_M or turned > START_MOVED_DEG:
            self._place(position, forward, now)
            return ("moved", moved, turned)
        return None

    def _steady(self, position, forward, now):
        self.samples = [s for s in self.samples if now - s[2] <= HEAD_STEADY_S] + [(position, forward, now)]
        return now - self.samples[0][2] >= HEAD_STEADY_S * 0.9 and all(
            _distance(s[0], position) <= HEAD_STEADY_M and angleDeg(s[1], forward) <= HEAD_STEADY_DEG
            for s in self.samples)

    def _place(self, position, forward, now):
        self.placed = (position, forward)
        self.samples = []
        if self.watchUntil is None:
            self.watchUntil = now + START_JUMP_WATCH_S

    def _settle(self, position, forward, now):
        if self.settleStartedAt is None:
            self.settleStartedAt = now
        steady = self._steady(position, forward, now)
        waited = now - self.settleStartedAt
        if not steady and waited < HEAD_SETTLE_MAX_S:
            return None
        self.pending = False
        self._place(position, forward, now)
        return ("steady" if steady else "timeout", waited)
