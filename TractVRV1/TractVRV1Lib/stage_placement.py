import math

import vtk

TABLE_DISTANCE_M = 0.6
TABLE_BELOW_HEAD_M = 0.6
BUNDLE_CLEARANCE_M = 0.05
START_DISTANCE_M = 1.5


def _norm(v):
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _normalize(v):
    n = _norm(v)
    return (0.0, 0.0, 0.0) if n < 1e-8 else (v[0] / n, v[1] / n, v[2] / n)


def _transformPoint(matrix, point):
    return matrix.MultiplyPoint((point[0], point[1], point[2], 1.0))[:3]


def stagePlacement(physicalToWorld, headWorld, pivotWorld, bundleRadiusWorld):
    worldToPhysical = vtk.vtkMatrix4x4()
    vtk.vtkMatrix4x4.Invert(physicalToWorld, worldToPhysical)
    headPos = [headWorld.GetElement(r, 3) for r in range(3)]
    headPhysical = _transformPoint(worldToPhysical, headPos)
    forwardWorld = [-headWorld.GetElement(r, 2) for r in range(3)]
    forwardPhysical = [sum(worldToPhysical.GetElement(r, c) * forwardWorld[c] for c in range(3)) for r in range(3)]
    forwardPhysical[1] = 0.0
    if _norm(forwardPhysical) < 1e-6:
        forwardPhysical = [0.0, 0.0, -1.0]
    forwardPhysical = _normalize(forwardPhysical)
    ahead = START_DISTANCE_M - TABLE_DISTANCE_M
    stage = vtk.vtkTransform()
    stage.Translate(headPhysical[0] + forwardPhysical[0] * ahead, 0.0, headPhysical[2] + forwardPhysical[2] * ahead)
    stage.RotateY(math.degrees(math.atan2(-forwardPhysical[0], -forwardPhysical[2])))
    tableLocal = (0.0, headPhysical[1] - TABLE_BELOW_HEAD_M, -TABLE_DISTANCE_M)
    stageMatrix = vtk.vtkMatrix4x4()
    stageMatrix.DeepCopy(stage.GetMatrix())
    if pivotWorld is None:
        return stageMatrix, tableLocal, None
    worldPerMeter = _norm([physicalToWorld.GetElement(r, 0) for r in range(3)])
    targetLocal = (0.0, tableLocal[1] + bundleRadiusWorld / worldPerMeter + BUNDLE_CLEARANCE_M, tableLocal[2])
    targetWorld = _transformPoint(physicalToWorld, _transformPoint(stageMatrix, targetLocal))
    shift = vtk.vtkTransform()
    shift.Translate(*[p - t for p, t in zip(pivotWorld, targetWorld)])
    placed = vtk.vtkMatrix4x4()
    vtk.vtkMatrix4x4.Multiply4x4(shift.GetMatrix(), physicalToWorld, placed)
    return stageMatrix, tableLocal, placed


def zoomShift(pivot, head, gaze, factor, passthrough):
    distance = _norm([p - h for p, h in zip(pivot, head)])
    if passthrough:
        return [(p - h) * (1.0 - factor) for p, h in zip(pivot, head)]
    return [g * distance * (1.0 - factor) for g in _normalize(gaze)]
