import math

START_DEG = 15.0
DEG_PER_STEP = 5.0


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _flat(v, axis):
    along = _dot(v, axis)
    flat = (v[0] - along * axis[0], v[1] - along * axis[1], v[2] - along * axis[2])
    n = math.sqrt(_dot(flat, flat))
    return None if n < 1e-6 else (flat[0] / n, flat[1] / n, flat[2] / n)


def roll_deg(up_before, up_now, forward):
    a, b = _flat(up_before, forward), _flat(up_now, forward)
    if a is None or b is None:
        return 0.0
    return math.degrees(math.atan2(_dot(_cross(a, b), forward), _dot(a, b)))


def steps_for(turn_deg):
    if abs(turn_deg) < START_DEG:
        return 0
    return int(math.copysign(math.floor((abs(turn_deg) - START_DEG) / DEG_PER_STEP + 1e-6), turn_deg))


class PinchDial:
    def __init__(self, up):
        self.up = up
        self.turn = 0.0
        self.active = False
        self.steps = 0

    def update(self, up, forward):
        self.turn += roll_deg(self.up, up, forward)
        self.up = up
        if abs(self.turn) >= START_DEG:
            self.active = True
        if not self.active:
            return 0
        target = steps_for(self.turn)
        moved, self.steps = target - self.steps, target
        return moved


def line_samples(eye, hand, reach, step):
    d = (hand[0] - eye[0], hand[1] - eye[1], hand[2] - eye[2])
    n = math.sqrt(_dot(d, d))
    if n < 1e-9:
        return []
    d = (d[0] / n, d[1] / n, d[2] / n)
    count = int(reach / step + 1e-9)
    return [(k * step, (hand[0] + d[0] * k * step, hand[1] + d[1] * k * step, hand[2] + d[2] * k * step))
            for k in range(count + 1)]
