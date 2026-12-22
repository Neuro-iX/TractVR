import math

SAMPLE_MM = 5.0
START_DEG = 120.0
DEG_PER_STEP = 30.0
MAX_TURN_PER_SAMPLE_DEG = 90.0


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _unit(v):
    n = math.sqrt(_dot(v, v))
    return None if n < 1e-9 else (v[0] / n, v[1] / n, v[2] / n)


def _flat(v, axis):
    along = _dot(v, axis)
    return (v[0] - along * axis[0], v[1] - along * axis[1], v[2] - along * axis[2])


def turn_deg(heading_before, heading_now, view):
    return math.degrees(math.atan2(_dot(_cross(heading_before, heading_now), view), _dot(heading_before, heading_now)))


def steps_for(turn):
    if abs(turn) < START_DEG:
        return 0
    return int(math.copysign(math.floor((abs(turn) - START_DEG) / DEG_PER_STEP + 1e-6), turn))


class CircleDial:
    def __init__(self):
        self.anchor = None
        self.heading = None
        self.turn = 0.0
        self.active = False
        self.steps = 0

    def update(self, hand_mm, eye_mm):
        view = _unit(_sub(hand_mm, eye_mm))
        if view is None:
            return 0
        if self.anchor is None:
            self.anchor = hand_mm
            return 0
        travel = _flat(_sub(hand_mm, self.anchor), view)
        if math.sqrt(_dot(travel, travel)) < SAMPLE_MM:
            return 0
        self.anchor = hand_mm
        heading = _unit(travel)
        if self.heading is not None:
            turn = turn_deg(self.heading, heading, view)
            if abs(turn) <= MAX_TURN_PER_SAMPLE_DEG:
                self.turn += turn
        self.heading = heading
        if abs(self.turn) >= START_DEG:
            self.active = True
        if not self.active:
            return 0
        target = steps_for(self.turn)
        moved, self.steps = target - self.steps, target
        return moved


def line_samples(eye, hand, reach, step):
    d = _unit(_sub(hand, eye))
    if d is None:
        return []
    count = int(reach / step + 1e-9)
    return [(k * step, (hand[0] + d[0] * k * step, hand[1] + d[1] * k * step, hand[2] + d[2] * k * step))
            for k in range(count + 1)]
