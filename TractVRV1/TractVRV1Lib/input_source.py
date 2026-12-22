import math

HANDS, REMOTES = "hands", "remotes"
SIDES = ("left", "right")
STILL_S = 5.0
STILL_MM = 5.0
STILL_DEG = 3.0
CHECK_EVERY_S = 0.5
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
        self.mode = {side: HANDS for side in SIDES}
        self._anchor = {side: None for side in SIDES}
        self._checkAt = 0.0

    def onEvent(self, name):
        side = PINCH_EVENTS.get(name)
        if side is not None:
            return self._set(side, HANDS)
        side = eventSide(name)
        if side is not None:
            return self._set(side, REMOTES)
        return None

    def checkDue(self, now):
        if REMOTES not in self.mode.values() or now < self._checkAt:
            return False
        self._checkAt = now + CHECK_EVERY_S
        return True

    def onPose(self, side, positionMm, forward, now):
        if self.mode[side] != REMOTES or positionMm is None:
            return None
        anchor = self._anchor[side]
        if anchor is None or _moved(anchor, positionMm, forward):
            self._anchor[side] = (tuple(positionMm), tuple(forward), now)
            return None
        if now - anchor[2] >= STILL_S:
            return self._set(side, HANDS)
        return None

    def anyRemotes(self):
        return REMOTES in self.mode.values()

    def _set(self, side, mode):
        self._anchor[side] = None
        if self.mode[side] == mode:
            return None
        self.mode[side] = mode
        return side


def _moved(anchor, positionMm, forward):
    distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(anchor[0], positionMm)))
    return distance > STILL_MM or _angleDeg(anchor[1], forward) > STILL_DEG
