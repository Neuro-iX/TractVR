import math

PLANE_AXES = {"Axial": (0, 1, 2), "Coronal": (0, 2, 1), "Sagittal": (1, 2, 0)}
ALIGNED_DEG = 5.0
FLAT_DOT = 0.05


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _normalize(v):
    n = math.sqrt(_dot(v, v))
    if n < 1e-8:
        return None
    return (v[0] / n, v[1] / n, v[2] / n)


def _horizontal(v, up):
    return _normalize(_sub(v, _scale(up, _dot(v, up))))


def _angle(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, _dot(a, b)))))


def _column(rotation, axis):
    return (rotation[0][axis], rotation[1][axis], rotation[2][axis])


def _frameToFrame(source, target):
    return tuple(tuple(sum(target[k][r] * source[k][c] for k in range(3)) for c in range(3)) for r in range(3))


def _halfTurn(axis):
    x, y, z = axis
    return ((2 * x * x - 1, 2 * x * y, 2 * x * z),
            (2 * y * x, 2 * y * y - 1, 2 * y * z),
            (2 * z * x, 2 * z * y, 2 * z * z - 1))


def halfTurn(up):
    up = _normalize(up)
    return None if up is None else _halfTurn(up)


def facingRotation(plane, dataToWorld, centre, head, up):
    up = _normalize(up)
    u, v, n = PLANE_AXES[plane]
    normal = _normalize(_column(dataToWorld, n))
    toHead = _normalize(_sub(head, centre))
    if up is None or normal is None or toHead is None:
        return None
    face = normal if _dot(normal, toHead) >= 0 else _scale(normal, -1.0)
    target = _horizontal(toHead, up) or _horizontal(face, up)
    if target is None:
        return None
    if plane == "Axial":
        anterior = _normalize(_column(dataToWorld, v))
        lift = _dot(anterior, up)
        if abs(lift) < FLAT_DOT:
            lift = -_dot(anterior, target)
        top = anterior if lift >= 0 else _scale(anterior, -1.0)
    else:
        top = _normalize(_column(dataToWorld, v))
    if _angle(face, target) < ALIGNED_DEG and _angle(top, up) < ALIGNED_DEG:
        return _halfTurn(up)
    return _frameToFrame((face, top, _cross(face, top)), (target, up, _cross(target, up)))


def eyeSideNormal(origin, normal, eye):
    unit = _normalize(normal)
    if unit is None:
        return None
    return unit if _dot(_sub(eye, origin), unit) >= 0.0 else _scale(unit, -1.0)


def apply(rotation, vector):
    return tuple(_dot(rotation[r], vector) for r in range(3))
