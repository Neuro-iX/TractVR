import math

HANDS, REMOTES = "hands", "remotes"
SIDES = ("left", "right")
STILL_S = 5.0
STILL_MM = 5.0
STILL_DEG = 3.0
CHECK_EVERY_S = 0.5
PINCH_AFTER_REMOTE_S = 5.0
PINCH_EVENTS = {"RightSystemClickEvent": "right"}
AMBIGUOUS_EVENTS = {"LeftMenuClickEvent"}


def eventSide(name):
    if name in PINCH_EVENTS or name in AMBIGUOUS_EVENTS:
        return None
    for side in SIDES:
        if name.lower().startswith(side):
            return side
    return None


def _angleDeg(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    return math.degrees(math.acos(max(-1.0, min(1.0, dot / (na * nb)))))


class InputSources:
    def __init__(self):
        self.reset()

    def reset(self):
        self.current = HANDS
        self._anchor = {side: None for side in SIDES}
        self._used = set()
        self._lastRemoteAt = None
        self._checkAt = 0.0

    @property
    def mode(self):
        return {side: self.current for side in SIDES}

    def anyRemotes(self):
        return self.current == REMOTES

    def watchedSides(self):
        return tuple(side for side in SIDES if side in self._used)

    def onEvent(self, name, now):
        if name in PINCH_EVENTS:
            if self.current != REMOTES or now - self._lastRemoteAt < PINCH_AFTER_REMOTE_S:
                return False
            return self._set(HANDS)
        side = eventSide(name)
        if side is None:
            return False
        self._lastRemoteAt = now
        self._used.add(side)
        self._anchor[side] = None
        return self._set(REMOTES)

    def checkDue(self, now):
        if self.current != REMOTES or now < self._checkAt:
            return False
        self._checkAt = now + CHECK_EVERY_S
        return True

    def onPose(self, side, positionMm, forward, now):
        if self.current != REMOTES or side not in self._used or positionMm is None:
            return False
        anchor = self._anchor[side]
        if anchor is None or _moved(anchor, positionMm, forward):
            self._anchor[side] = (tuple(positionMm), tuple(forward), now)
            return False
        if any(self._anchor[s] is None or now - self._anchor[s][2] < STILL_S for s in self._used):
            return False
        return self._set(HANDS)

    def _set(self, mode):
        if self.current == mode:
            return False
        self.current = mode
        if mode == HANDS:
            self._used = set()
            self._anchor = {side: None for side in SIDES}
        return True


def _moved(anchor, positionMm, forward):
    distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(anchor[0], positionMm)))
    return distance > STILL_MM or _angleDeg(anchor[1], forward) > STILL_DEG
