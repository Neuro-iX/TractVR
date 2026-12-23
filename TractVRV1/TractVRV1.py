import logging
import os
from typing import Annotated, Optional

import vtk

import slicer
from slicer.i18n import tr as _
from slicer.i18n import translate
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
from slicer.parameterNodeWrapper import parameterNodeWrapper
import time
import sys
import csv
from datetime import datetime
from qt import QWidget, QObject, QEvent, QApplication, Qt, QTimer
import contextlib
import subprocess
import threading
import queue
import tempfile
import math
import qt
import ctk
import numpy as np
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

from TractVRV1Lib.anatomy import AnatomyOverlay, STRUCTURE_MODES
from TractVRV1Lib.wall_slices import WALL_ORDERS, WallSlices
from TractVRV1Lib import slice_facing
from TractVRV1Lib import fiber_colouring
from TractVRV1Lib import network_drives
from TractVRV1Lib import vr_menu
from TractVRV1Lib import command_hints
from TractVRV1Lib import stall_dump
from TractVRV1Lib import hand_model
from TractVRV1Lib import input_source
from TractVRV1Lib import vr_wrappers
from TractVRV1Lib import controller_actors
from TractVRV1Lib import scene_text
from TractVRV1Lib import menu_page
from TractVRV1Lib import start_placement
from TractVRV1Lib.stage_placement import stagePlacement, zoomShift
from TractVRV1Lib import hand_menu
from TractVRV1Lib import file_browser
from TractVRV1Lib import voice
from TractVRV1Lib import voice_commands
from TractVRV1Lib import input_hook
from TractVRV1Lib import keyboard_mouse as km
from TractVRV1Lib import controller_models
from TractVRV1Lib import pinch_dial
from TractVRV1Lib.vr_keyboard import CANCEL as KEYBOARD_CANCEL, DONE as KEYBOARD_DONE, VRKeyboard
from TractVRV1Lib.vr_menu import (MENU_KEYS_ROW, MENU_MAIN_ROWS, MENU_TITLE_TEXT, MENU_TAB_CHANGES, MENU_TAB_CLOSES, MENU_TAB_FEW,
                                  MENU_TAB_OFF, MENU_TAB_OPENS, MENU_TEXT, MENU_TEXT_OFF, VRMenu)

LEFT_CONTROLLER_NODE_NAME = "VirtualReality.LeftController"
RIGHT_CONTROLLER_NODE_NAME = "VirtualReality.RightController"
GESTURE_EVENTS = tuple(getattr(vtk.vtkCommand, f"{phase}{kind}Event")
                       for kind in ("Pinch", "Rotate", "Pan", "Pinch3D", "Rotate3D", "Pan3D")
                       for phase in ("Start", "", "End") if hasattr(vtk.vtkCommand, f"{phase}{kind}Event"))
LOAD_AFTER_LABEL_MS = 150
LAST_FOLDER_SETTING = "TractVR/LastFolder/"
EXPLORER_NAME_CHARS = 34
EXPLORER_TITLE_CHARS = 34
EXPLORER_TITLES = {"bundle": "Bundle", "subject": "Subject", "save": "Save in"}
EXPLORER_PICK_WORDS = {"bundle": "load", "subject": "load", "save": "choose"}
KEYBOARD_GAP_M = 0.02
TOOL_MIN_SIZE_MM = 1
TOOL_MAX_SIZE_MM = 50
FREEZE_DUMP_AFTER_S = 5.0
STALL_CHECK_MS = 1000
STALL_AFTER_S = 2.0
HEADSET_RECONNECT_AFTER_S = 3.0
HEADSET_RECONNECT_EVERY_S = 15.0
FRAMES_BEFORE_AUTO_RECONNECT = 30
HANG_HEARTBEAT_MS = 1000
CONTROLLER_FIT_RECONNECT_MS = 500
NETWORK_DRIVE_WAIT_S = 3.0
TOOL_SIZE_STEP_MM = 5
TOOL_SIZE_LADDER_MM = (1, 3) + tuple(range(TOOL_SIZE_STEP_MM, TOOL_MAX_SIZE_MM + 1, TOOL_SIZE_STEP_MM))
TOOL_START_SIZE_MM = {"cube": 10, "sphere": 20}
TOOL_START_POSITION = (30.0, 40.0, 50.0)
TOOL_CYCLE = ("cube", "sphere", None)
TOOL_COLOR = (1.0, 0.0, 0.0)
TOOL_KEEP_COLOR = (0.0, 1.0, 0.0)
UNDO_FLASH_COLOR = (1.0, 0.9, 0.1)
MENU_AHEAD_M = 0.7
ZOOM_STEP = 0.8
MENU_SCALE = 2.0
PINCH_ZOOM_MAX_STEP = 1.25
PINCH_TURN_MAX_DEG = 20.0
PINCH_TURN_MIN_DEG = 0.02
PINCH_MOVE_MAX_M = 0.05
MENU_POINT_SCROLL_S = 0.35
LONG_PINCH_S = 0.8
FIBER_PICK_MM = 10.0
FIBER_PICK_REACH_MM = 300.0
FIBER_PICK_STEP_MM = 5.0
HEAD_POSE_WAIT_S = 3.0
HEAD_POSE_MOVED = 1e-4
KM_PASS_EVENTS = ("LeftMenuClickEvent", "RightSystemClickEvent")
REMOTE_SWALLOW_CLICK_S = 3.0
REMOTE_SWALLOW_STICK_S = 0.5
FIBER_WIDTH_PX = 1.0
FIBER_FEATURES = ("Thickness", "Opacity", "Darkness")
FIBER_FEATURE_RANGE = {"Thickness": (1, 10), "Opacity": (1, 10), "Darkness": (0, 9)}
FIBER_FEATURE_START = {"Thickness": 3, "Opacity": 5, "Darkness": 5}
TOOL_FEATURES = ("Size", "Selection type", "Distance")
TOOL_DISTANCE_START_MM = 120
TOOL_DISTANCE_MIN_MM = 10
TOOL_DISTANCE_MAX_MM = 200
TOOL_DISTANCE_STEP_MM = 10
MRI_FEATURES = ("Plane", "Wall")
MRI_PLANE_VALUES = ("Off", "Axial", "Coronal", "Sagittal")
MENU_FEATURE_ROWS = {"MRI": MRI_FEATURES, "Fiber features": ("Fibers",) + FIBER_FEATURES + ("Colouring by",), "Tool features": ("Tool",) + TOOL_FEATURES + ("Number", "Number size")}
FIBER_FEATURE_PERCENT_STEP = 10
COLOUR_NODE_NAME = "TractVR fiber colours"
COLOUR_TABLE_FIELD = "TractVR colour table"
COLOUR_SCHEME_FIELD = "TractVR colour scheme"
COLOUR_HERE_FIELD = "TractVR coloured here"
MENU_CLOSE_FLIGHT_M = 0.25
TOOL_OPACITY = 0.3
CUBE_MOVE_COUNT_MIN_MM = 0.5
CUT_REFRESH_MS = 100
TOOL_NUMBER_SIZE_START_MM = 1
TOOL_NUMBER_SIZE_MIN_MM = 1
TOOL_NUMBER_SIZE_MAX_MM = 5
TOOL_NUMBER_HALF_WIDTH_PER_CHAR = 0.4
TOOL_NUMBER_WHITEN = 0.4
FIBER_CHUNK_POINTS = 16
PERF_REPORT_SECONDS = 10
PERF_FRAME_GAP_MAX_MS = 250
STEP_TOP_RADIUS_M = 0.3
STEP_BOTTOM_RADIUS_M = 2 * STEP_TOP_RADIUS_M
STEP_MIDDLE_RADIUS_M = (STEP_TOP_RADIUS_M + STEP_BOTTOM_RADIUS_M) / 2.0
STEP_THICKNESS_M = 0.04
STEP_BORDER_WIDTH_M = 0.024
STEP_BORDER_COLOR = (0.24, 0.14, 0.07)
STEP_RESOLUTION = 128
MENU_STICK_PRESS = 0.6
MENU_STICK_RELEASE = 0.3
MENU_REPEAT_DELAY_S = 0.4
MENU_REPEAT_EVERY_S = 0.1
FILE_MODEL_SCAN_S = 10.0
TEXT_COUNT_EVERY_S = 0.5
OUTSIDE_SHELL_RADIUS_M = 12.0
OUTSIDE_SHELL_COLOR = (0.04, 0.04, 0.05)
SLICE_STEP_MM = 1.0
VOICE_SLICE_STEP_MM = 5.0
VOICE_LOG_COLUMNS = ("Voice commands", "Voice unknown")
MOUSE_KEYBOARD_LOG_COLUMN = "Keyboard+Mouse"
OLD_MOUSE_KEYBOARD_LOG_COLUMN = "Mouse and keyboard"
KM_TICK_MS = 11
LEFT_POSE_IDLE_S = 0.05
HOOK_RETRY_S = 5.0
FRAME_PROFILE_AFTER_S = 20.0
FRAME_PROFILE_SECONDS = 20.0
FRAME_PROFILE_INTERVAL_MS = 20.0
FRAME_PROFILE_LOG_LINES = 8
SAVE_EXTENSION = ".vtk"
SLICE_REPEAT_DELAY_S = 0.35
SLICE_REPEAT_EVERY_S = 0.06
MODE_SWITCH_COOLDOWN_S = 4.0


#
# TractVR
#

def _rowHead(text):
    return " ".join(str(text).split(":")[0].replace("+", " ").lower().split())


def _norm(v):
    return math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])

def _angle_deg(a, b):
    na, nb = _norm(a), _norm(b)
    if na == 0 or nb == 0:
        return 0.0
    dot = (a[0]*b[0] + a[1]*b[1] + a[2]*b[2]) / (na*nb)
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(math.acos(dot))

def _normalize(v):
    n = _norm(v)
    if n < 1e-8:
        return (0.0, 0.0, 0.0)
    return (v[0] / n, v[1] / n, v[2] / n)

def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )

def _levelled(v, up):
    rise = v[0] * up[0] + v[1] * up[1] + v[2] * up[2]
    flat = (v[0] - rise * up[0], v[1] - rise * up[1], v[2] - rise * up[2])
    return _normalize(flat) if _norm(flat) > 1e-3 else None

def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

TEXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Resources", "Textures")
WALL_TEXTURE_FILE = "tiles_0099_color_256_soft.jpg"
FLOOR_TEXTURE_FILE = "wood_0057_color_1k.jpg"
WALL_TEXTURE_TILE_M = 2.0
FLOOR_TEXTURE_TILE_M = 1.0


def _imageTexture(fileName):
    reader = vtk.vtkJPEGReader()
    reader.SetFileName(os.path.join(TEXTURE_DIR, fileName))
    texture = vtk.vtkTexture()
    texture.SetInputConnection(reader.GetOutputPort())
    texture.InterpolateOn()
    texture.RepeatOn()
    texture.MipmapOn()
    return texture


def _roomPanel(origin, point1, point2, texture, tileMeters, color=(1.0, 1.0, 1.0)):
    plane = vtk.vtkPlaneSource()
    plane.SetOrigin(origin)
    plane.SetPoint1(point1)
    plane.SetPoint2(point2)
    tile = vtk.vtkTransformTextureCoords()
    tile.SetInputConnection(plane.GetOutputPort())
    tile.SetScale(
        math.dist(origin, point1) / tileMeters, math.dist(origin, point2) / tileMeters, 1.0)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(tile.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetTexture(texture)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().BackfaceCullingOn()
    actor.GetProperty().SetAmbient(0.5)
    actor.GetProperty().SetDiffuse(0.5)
    return actor


def _roomPanels():
    from VRStageLib import Props
    from VRStageLib.Constants import ROOM_CENTER_Y_M, ROOM_SIZE_M, WALL_BASE_COLOR
    w, d = ROOM_SIZE_M[0] / 2.0, ROOM_SIZE_M[2] / 2.0
    b, t = ROOM_CENTER_Y_M - ROOM_SIZE_M[1] / 2.0, ROOM_CENTER_Y_M + ROOM_SIZE_M[1] / 2.0
    wall = _imageTexture(WALL_TEXTURE_FILE)
    floor = _imageTexture(FLOOR_TEXTURE_FILE)
    ceiling = Props.arrayToTexture(Props.wallPanelTexture(WALL_BASE_COLOR))
    return [
        _roomPanel((-w, b, -d), (w, b, -d), (-w, t, -d), wall, WALL_TEXTURE_TILE_M),
        _roomPanel((w, b, d), (-w, b, d), (w, t, d), wall, WALL_TEXTURE_TILE_M),
        _roomPanel((-w, b, d), (-w, b, -d), (-w, t, d), wall, WALL_TEXTURE_TILE_M),
        _roomPanel((w, b, -d), (w, b, d), (w, t, -d), wall, WALL_TEXTURE_TILE_M),
        _roomPanel((-w, b, d), (w, b, d), (-w, b, -d), floor, FLOOR_TEXTURE_TILE_M),
        _roomPanel((-w, t, -d), (w, t, -d), (-w, t, d), ceiling, ROOM_SIZE_M[0] / 6.0, WALL_BASE_COLOR),
    ]


def _flatRing(innerRadius, outerRadius, y):
    disk = vtk.vtkDiskSource()
    disk.SetInnerRadius(innerRadius)
    disk.SetOuterRadius(outerRadius)
    disk.SetRadialResolution(1 if innerRadius > 0.0 else 8)
    disk.SetCircumferentialResolution(STEP_RESOLUTION)
    place = vtk.vtkTransform()
    place.Translate(0.0, y, 0.0)
    place.RotateX(-90.0)
    turn = vtk.vtkTransformPolyDataFilter()
    turn.SetTransform(place)
    turn.SetInputConnection(disk.GetOutputPort())
    turn.Update()
    ring = vtk.vtkPolyData()
    ring.DeepCopy(turn.GetOutput())
    return ring


def _woodTop(innerRadius, outerRadius, y, texture):
    surface = _flatRing(innerRadius, outerRadius, y)
    points = vtk_to_numpy(surface.GetPoints().GetData())
    tcoords = numpy_to_vtk(np.column_stack((points[:, 0], -points[:, 2])) / FLOOR_TEXTURE_TILE_M, deep=True)
    tcoords.SetName("TCoords")
    surface.GetPointData().SetTCoords(tcoords)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(surface)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetTexture(texture)
    actor.GetProperty().SetAmbient(0.5)
    actor.GetProperty().SetDiffuse(0.5)
    actor.GetProperty().BackfaceCullingOn()
    return actor


def _stepBorder(innerRadius, outerRadius, bottom, top):
    ring = _flatRing(innerRadius, outerRadius, top)
    extrude = vtk.vtkLinearExtrusionFilter()
    extrude.SetInputData(ring)
    extrude.SetExtrusionTypeToVectorExtrusion()
    extrude.SetVector(0.0, bottom - top, 0.0)
    extrude.CappingOff()
    joined = vtk.vtkAppendPolyData()
    joined.AddInputConnection(extrude.GetOutputPort())
    joined.AddInputData(ring)
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(joined.GetOutputPort())
    normals.SetFeatureAngle(60.0)
    normals.ConsistencyOn()
    normals.AutoOrientNormalsOn()
    normals.Update()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(normals.GetOutput())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*STEP_BORDER_COLOR)
    actor.GetProperty().SetAmbient(0.3)
    actor.GetProperty().SetDiffuse(0.7)
    return actor


def _releaseLastError():
    for name in ("last_exc", "last_type", "last_value", "last_traceback"):
        if hasattr(sys, name):
            setattr(sys, name, None)


def _transformPoint(matrix, point):
    return matrix.MultiplyPoint((point[0], point[1], point[2], 1.0))[:3]


def _clampToolSize(size):
    return max(TOOL_MIN_SIZE_MM, min(TOOL_MAX_SIZE_MM, int(round(size))))

def _stats(values):
    v = sorted(values)
    n = len(v)
    return f"n={n} avg {sum(v) / n:.2f} p95 {v[min(n - 1, int(0.95 * n))]:.2f} max {v[-1]:.2f} ms"


def _poseDiffers(matrix, rotation, center):
    moved = max(abs(matrix.GetElement(r, 3) - center[r]) for r in range(3)) >= 0.01
    turned = max(abs(matrix.GetElement(r, c) - rotation[r][c]) for r in range(3) for c in range(3)) >= 1e-4
    return moved or turned

def _writePose(matrix, rotation, center):
    for r in range(3):
        for c in range(3):
            matrix.SetElement(r, c, rotation[r][c])
        matrix.SetElement(r, 3, center[r])


def _restartSlicer():
    import subprocess
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [slicer.app.launcherExecutableFilePath] + list(slicer.app.arguments())[1:],
        close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=flags)
    slicer.app.quit()


class FrameProfiler:
    def __init__(self):
        self.reset()

    def reset(self):
        self.lastFrame = None
        self.windowStart = time.perf_counter()
        self.window = ({}, {})
        self.session = ({}, {})

    def frame(self, state):
        now = time.perf_counter()
        if self.lastFrame is not None:
            gapMs = (now - self.lastFrame) * 1000.0
            if gapMs < PERF_FRAME_GAP_MAX_MS:
                for frames, _ in (self.window, self.session):
                    frames.setdefault(state, []).append(gapMs)
        self.lastFrame = now
        if now - self.windowStart >= PERF_REPORT_SECONDS:
            self.report(f"last {now - self.windowStart:.0f} s", self.window)
            self.window = ({}, {})
            self.windowStart = now

    def add(self, name, ms):
        for _, costs in (self.window, self.session):
            costs.setdefault(name, []).append(ms)

    @contextlib.contextmanager
    def timed(self, name):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.add(name, (time.perf_counter() - start) * 1000.0)

    def report(self, title, data):
        frames, costs = data
        for state, gaps in sorted(frames.items()):
            median = sorted(gaps)[len(gaps) // 2]
            slow = sum(1 for g in gaps if g > 1.5 * median)
            print(f"[VR][perf] {title} | frame interval, {state}: {_stats(gaps)}, {slow} frames over 1.5x median")
        for name, values in sorted(costs.items()):
            print(f"[VR][perf] {title} | {name}: {_stats(values)}")


class CuttingTool:
    def __init__(self, kind):
        self.kind = kind
        self.size = TOOL_START_SIZE_MM[kind]
        self.color = TOOL_COLOR
        name = "VR_Cube" if kind == "cube" else "VR_Sphere"
        if kind == "cube":
            self.source = vtk.vtkCubeSource()
            self.implicit = vtk.vtkBox()
        else:
            self.source = vtk.vtkSphereSource()
            self.source.SetThetaResolution(32)
            self.source.SetPhiResolution(32)
            self.implicit = vtk.vtkSphere()
        self.modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
        self.displayNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelDisplayNode")
        self.displayNode.SetColor(*self.color)
        self.displayNode.SetOpacity(TOOL_OPACITY)
        self.displayNode.SetVisibility3D(True)
        self.modelNode.SetAndObserveDisplayNodeID(self.displayNode.GetID())
        self.transformNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode", name + "_Center")
        self.modelNode.SetAndObserveTransformNodeID(self.transformNode.GetID())
        self.implicitTransform = vtk.vtkTransform()
        if kind == "cube":
            self.implicit.SetTransform(self.implicitTransform)
        self.vrActor = None
        self.vrRenderer = None
        self.vrPose = vtk.vtkMatrix4x4()
        self.nodeBehind = False
        self.setCenter(TOOL_START_POSITION)
        self.applyGeometry()

    def attachVR(self, renderer):
        self.detachVR()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(self.source.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.PickableOff()
        actor.GetProperty().SetColor(*self.color)
        actor.GetProperty().SetOpacity(TOOL_OPACITY)
        actor.SetVisibility(self.displayNode.GetVisibility())
        self.vrPose.DeepCopy(self.pose())
        actor.SetUserMatrix(self.vrPose)
        renderer.AddViewProp(actor)
        self.vrActor = actor
        self.vrRenderer = renderer
        self.displayNode.RemoveAllViewNodeIDs()
        for viewNode in slicer.util.getNodesByClass("vtkMRMLAbstractViewNode"):
            if not viewNode.IsA("vtkMRMLVirtualRealityViewNode"):
                self.displayNode.AddViewNodeID(viewNode.GetID())
        if self.displayNode.GetNumberOfViewNodeIDs() == 0:
            self.displayNode.SetVisibility3D(False)

    def detachVR(self):
        if self.vrActor is None:
            return
        self.vrRenderer.RemoveViewProp(self.vrActor)
        self.vrActor = None
        self.vrRenderer = None
        self.displayNode.RemoveAllViewNodeIDs()
        self.displayNode.SetVisibility3D(True)
        self.catchUpNode()

    def follow(self, rotation, center):
        if self.vrActor is None:
            return self.setPose(rotation, center)
        if not _poseDiffers(self.vrPose, rotation, center):
            return False
        _writePose(self.vrPose, rotation, center)
        self.nodeBehind = True
        return True

    def catchUpNode(self):
        if not self.nodeBehind:
            return
        self.nodeBehind = False
        self.transformNode.SetMatrixTransformToParent(self.vrPose)

    def pose(self):
        m = vtk.vtkMatrix4x4()
        self.transformNode.GetMatrixTransformToParent(m)
        return m

    def center(self):
        m = self.pose()
        return (m.GetElement(0, 3), m.GetElement(1, 3), m.GetElement(2, 3))

    def rotation(self):
        m = self.pose()
        return np.array([[m.GetElement(r, c) for c in range(3)] for r in range(3)])

    def setPose(self, rotation, center):
        m = self.pose()
        if not _poseDiffers(m, rotation, center):
            return False
        _writePose(m, rotation, center)
        self.transformNode.SetMatrixTransformToParent(m)
        return True

    def setCenter(self, center):
        self.setPose(self.rotation(), center)

    def applyGeometry(self):
        if self.kind == "cube":
            self.source.SetXLength(self.size)
            self.source.SetYLength(self.size)
            self.source.SetZLength(self.size)
        else:
            self.source.SetRadius(self.size / 2.0)
        self.source.Update()
        self.modelNode.SetAndObservePolyData(self.source.GetOutput())
        self.updateImplicit()

    def updateImplicit(self):
        c = self.center()
        half = self.size / 2.0
        if self.kind == "cube":
            self.implicit.SetBounds(-half, half, -half, half, -half, half)
            toLocal = vtk.vtkMatrix4x4()
            vtk.vtkMatrix4x4.Invert(self.pose(), toLocal)
            self.implicitTransform.SetMatrix(toLocal)
        else:
            self.implicit.SetCenter(c)
            self.implicit.SetRadius(half)

    def contains(self, points):
        c = np.array(self.center())
        half = self.size / 2.0
        if self.kind == "cube":
            return np.all(np.abs((points - c) @ self.rotation()) <= half, axis=1)
        return ((points - c) ** 2).sum(axis=1) <= half * half

    def bounds(self):
        c = np.array(self.center())
        half = self.size / 2.0
        if self.kind == "cube":
            extent = half * np.abs(self.rotation()).sum(axis=1)
            return c - extent, c + extent
        return c - half, c + half

    def setVisible(self, visible):
        self.displayNode.SetVisibility(visible)
        if self.vrActor is not None:
            self.vrActor.SetVisibility(visible)

    def setColor(self, color):
        self.color = color
        self._paint(color)

    def _paint(self, color):
        self.displayNode.SetColor(*color)
        if self.vrActor is not None:
            self.vrActor.GetProperty().SetColor(*color)

    def flash(self, durationMs=200, color=(1, 1, 1)):
        self._paint(color)
        QTimer.singleShot(durationMs, lambda: self._paint(self.color))


class FiberIndex:
    def __init__(self, polyData):
        self.source = polyData
        self.mtime = polyData.GetMTime() if polyData is not None else 0
        lines = polyData.GetLines() if polyData is not None else None
        if lines is None or lines.GetNumberOfCells() == 0 or polyData.GetPoints() is None:
            self.points = np.zeros((0, 3))
            self.fiberOfPoint = np.zeros(0, dtype=np.int64)
            self.chunkStarts = self.chunkEnds = np.zeros(0, dtype=np.int64)
            self.lower = self.upper = np.zeros((0, 3))
            return
        offsets = vtk_to_numpy(lines.GetOffsetsArray()).astype(np.int64)
        connectivity = vtk_to_numpy(lines.GetConnectivityArray())
        counts = np.diff(offsets)
        self.points = vtk_to_numpy(polyData.GetPoints().GetData())[connectivity]
        self.fiberOfPoint = np.repeat(np.arange(len(counts)), counts)
        positionInFiber = np.arange(len(connectivity)) - offsets[:-1][self.fiberOfPoint]
        self.chunkStarts = np.nonzero(positionInFiber % FIBER_CHUNK_POINTS == 0)[0]
        self.chunkEnds = np.append(self.chunkStarts[1:], len(connectivity))
        self.lower = np.minimum.reduceat(self.points, self.chunkStarts, axis=0)
        self.upper = np.maximum.reduceat(self.points, self.chunkStarts, axis=0)

    def matches(self, polyData):
        return polyData is self.source and (polyData is None or polyData.GetMTime() == self.mtime)

    def fibersInside(self, tool, toWorld=None):
        lo, hi = tool.bounds()
        if toWorld is not None:
            rotation, translation = toWorld[:3, :3], toWorld[:3, 3]
            corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            local = (corners - translation) @ np.linalg.inv(rotation).T
            lo, hi = local.min(axis=0), local.max(axis=0)
        near = np.all(self.upper >= lo, axis=1) & np.all(self.lower <= hi, axis=1)
        if not near.any():
            return np.zeros(0, dtype=np.int64)
        starts = self.chunkStarts[near]
        lengths = self.chunkEnds[near] - starts
        pointIds = np.arange(lengths.sum()) + np.repeat(starts - np.cumsum(lengths) + lengths, lengths)
        points = self.points[pointIds]
        if toWorld is not None:
            points = points @ rotation.T + translation
        inside = tool.contains(points)
        return np.unique(self.fiberOfPoint[pointIds[inside]])


# VR turntable rotation tuning (degrees/sec at full stick deflection)
VR_STICK_DEADZONE = 0.15
VR_FLY_SPEED_M_PER_S = 1.6667
VR_YAW_SPEED_DEG_PER_SEC = 60.0
VR_PITCH_SPEED_DEG_PER_SEC = 60.0
VR_ROLL_SPEED_DEG_PER_SEC = 60.0


def _outsideShell():
    sphere = vtk.vtkSphereSource()
    sphere.SetRadius(OUTSIDE_SHELL_RADIUS_M)
    sphere.SetThetaResolution(24)
    sphere.SetPhiResolution(12)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(sphere.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*OUTSIDE_SHELL_COLOR)
    prop.SetAmbient(1.0)
    prop.SetDiffuse(0.0)
    prop.SetSpecular(0.0)
    prop.BackfaceCullingOff()
    actor.PickableOff()
    return actor


class VirtualRoom:
    def __init__(self):
        self.shell = None
        self.shellPose = vtk.vtkMatrix4x4()
        self.anchor = vtk.vtkMatrix4x4()
        self.tableAnchor = vtk.vtkMatrix4x4()
        self.stage = vtk.vtkMatrix4x4()
        self.tableLocal = None
        self.props = []
        self.tableProps = []
        self.wall = None
        self.wallOrder = "A/C/S"
        self.wallPlace = None
        self.renderer = None

    @staticmethod
    def available():
        try:
            from VRStageLib import Props, Constants
            return True
        except ImportError:
            return False

    def build(self, renderer, physicalToWorld, stage):
        from VRStageLib import Props
        from VRStageLib.Constants import COLUMN_COLOR, OVERHEAD_LIGHT_COLOR, ROOM_CENTER_Y_M, ROOM_SIZE_M
        ceilingLight = Props.ceilingLightActor(COLUMN_COLOR, OVERHEAD_LIGHT_COLOR)
        self.props = _roomPanels() + [ceilingLight]
        self.stage.DeepCopy(stage)
        self.reanchor(physicalToWorld)
        self._addProps(renderer, self.props, self.anchor)
        self.wall = WallSlices()
        self.wallPlace = (-ROOM_SIZE_M[2] / 2.0, ROOM_CENTER_Y_M - ROOM_SIZE_M[1] / 2.0)
        self.wall.place(*self.wallPlace, self.wallOrder)
        self._addProps(renderer, self.wall.actors, self.anchor)
        self.shell = _outsideShell()
        self.shell.SetUserMatrix(self.shellPose)
        renderer.AddViewProp(self.shell)

    def followHead(self, headWorld, worldPerMeter):
        if self.shell is None:
            return
        for r in range(3):
            for c in range(3):
                self.shellPose.SetElement(r, c, worldPerMeter if r == c else 0.0)
            self.shellPose.SetElement(r, 3, headWorld[r])
        self.shellPose.Modified()

    def buildTable(self, renderer, physicalToWorld, tableLocal):
        self.tableLocal = (tableLocal[0], 0.0, tableLocal[2])
        wood = _imageTexture(FLOOR_TEXTURE_FILE)
        radii = (STEP_BOTTOM_RADIUS_M, STEP_MIDDLE_RADIUS_M, STEP_TOP_RADIUS_M)
        self.tableProps = []
        for level, radius in enumerate(radii):
            bottom, top = STEP_THICKNESS_M * level, STEP_THICKNESS_M * (level + 1)
            inner = radii[level + 1] if level + 1 < len(radii) else 0.0
            self.tableProps.append(_woodTop(inner, radius - STEP_BORDER_WIDTH_M, top, wood))
            self.tableProps.append(_stepBorder(radius - STEP_BORDER_WIDTH_M, radius, bottom, top))
        self.reanchor(physicalToWorld)
        self._addProps(renderer, self.tableProps, self.tableAnchor)

    def _addProps(self, renderer, props, anchor):
        for prop in props:
            prop.PickableOff()
            prop.SetUserMatrix(anchor)
            renderer.AddViewProp(prop)
        self.renderer = renderer

    def reanchor(self, physicalToWorld):
        vtk.vtkMatrix4x4.Multiply4x4(physicalToWorld, self.stage, self.anchor)
        self.anchor.Modified()
        if self.tableLocal is not None:
            offset = vtk.vtkTransform()
            offset.Translate(*self.tableLocal)
            vtk.vtkMatrix4x4.Multiply4x4(self.anchor, offset.GetMatrix(), self.tableAnchor)
            self.tableAnchor.Modified()

    def teardown(self):
        if self.renderer is not None:
            wallActors = self.wall.actors if self.wall else []
            for prop in self.props + self.tableProps + wallActors + ([self.shell] if self.shell else []):
                self.renderer.RemoveViewProp(prop)
        self.wall = None
        self.shell = None
        self.props = []
        self.tableProps = []
        self.tableLocal = None
        self.stage.Identity()
        self.renderer = None

    def setWallOrder(self, order):
        self.wallOrder = order
        if self.wall is not None:
            self.wall.place(*self.wallPlace, order)

    def refreshWall(self, anatomy):
        if self.wall is not None:
            self.wall.refresh(anatomy)


class TractVRV1(ScriptedLoadableModule):
    """
    Module for interacting with Markups Fiducials and ROI in VR within 3D Slicer.
    """

    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = _("TractVRV1")  # TODO: make this more human readable by adding spaces
        # TODO: set categories (folders where the module shows up in the module selector)
        self.parent.categories = [translate("qSlicerAbstractCoreModule", "Examples")]
        self.parent.dependencies = []  # TODO: add here list of module names that this module requires
        self.parent.contributors = ["Tina Nantenaina (Neuro-iX lab), Sylvain Bouix (Neuro-iX lab), Jarrett Rushmore (Boston University)"] 
        # TODO: update with short description of the module and a link to online module documentation
        # _() function marks text as translatable to other languages
        self.parent.helpText = _("""
        This is an example of scripted loadable module bundled in an extension.
        See more information in <a href="https://github.com/organization/projectname#TractVR">module documentation</a>.
        """)
        # TODO: replace with organization, grant and thanks
        self.parent.acknowledgementText = _("""
        This file was adapted from a template originally developed by Jean-Christophe Fillion-Robin, Kitware Inc., Andras Lasso, PerkLab, and Steve Pieper, Isomics, Inc.
        This adapted work was developed as part of a project funded by the Canada Research Chair in Neuroinformatics for Multimodal Data.
        Designated responsible investigator: Sylvain Bouix
        Reference number: CRC-2022-00183
        """)


#
# TractVRParameterNode
#


@parameterNodeWrapper
class TractVRParameterNode: 
    inputVolume : slicer.vtkMRMLScalarVolumeNode 
    fiberBundle : slicer.vtkMRMLFiberBundleNode
   

#
# TractVRWidget
#


def _stopTerminalOutput():
    model = slicer.app.errorLogModel()
    if model.terminalOutputs:
        model.terminalOutputs = 0
        print("[VR][log] Slicer's terminal copy of the log is off, so a blocked output pipe cannot stall the main thread. "
              "The session log file and the Python console keep every line.")


class TractVRV1Widget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    """Uses ScriptedLoadableModuleWidget base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self, parent=None) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)  # needed for parameter node observation
        self.logic = None
        self._parameterNode = None
        self._parameterNodeGuiTag = None

    def setup(self) -> None:
        """Called when the user opens the module the first time and the widget is initialized."""
        ScriptedLoadableModuleWidget.setup(self)
        _stopTerminalOutput()

        # Load widget from .ui file (created by Qt Designer).
        # Additional widgets can be instantiated manually and added to self.layout.
        uiWidget = slicer.util.loadUI(self.resourcePath("UI/TractVRV1.ui"))
        self.layout.addWidget(uiWidget)
        self.ui = slicer.util.childWidgetVariables(uiWidget)

        # Set scene in MRML widgets. Make sure that in Qt designer the top-level qMRMLWidget's
        # "mrmlSceneChanged(vtkMRMLScene*)" signal in is connected to each MRML widget's.
        # "setMRMLScene(vtkMRMLScene*)" slot.
        uiWidget.setMRMLScene(slicer.mrmlScene)

        # Create logic class. Logic implements all computations that should be possible to run
        # in batch mode, without a graphical user interface.
        self.logic = TractVRV1Logic()
        self.logic.startHangWatch()
        self.logic.correctControllerModels()
        self.logic.ui = self.ui
        self._addControllerFitSection()

        # Connections

        # These connections ensure that we update parameter node when scene is closed
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.StartCloseEvent, self.onSceneStartClose)
        self.addObserver(slicer.mrmlScene, slicer.mrmlScene.EndCloseEvent, self.onSceneEndClose)

        # Buttons
        self.ui.startVR.clicked.connect(self.logic.onStartVR)
        self.ui.passthroughCheckBox.toggled.connect(self.logic.onPassthroughToggled)
        self.ui.voiceCheckBox.toggled.connect(self.onVoiceToggled)
        self.ui.cubeButton.clicked.connect(self.logic.onCubeCreate)
        self.ui.sphereButton.clicked.connect(self.logic.onSphereCreate)
        self.ui.sizeCube.valueChanged.connect(self.logic.onToolSizeChanged)
        self.ui.saveFiber.clicked.connect(self.logic.onSaveFiber)
        self.ui.undoFiber.clicked.connect(self.logic.undoCut)
        self.ui.saveFiber.enabled = False
        self.ui.endTask.clicked.connect(self.logic.onEndTask)
        self.ui.restartSlicer.clicked.connect(self.onRestartSlicer)
        self.ui.loadAnatomy.clicked.connect(self.onLoadAnatomy)

        # Make sure parameter node is initialized (needed for module reload)
        self.initializeParameterNode()

    def _addControllerFitSection(self):
        section = ctk.ctkCollapsibleButton()
        section.text = "Controller fit"
        section.collapsed = True
        form = qt.QFormLayout(section)
        self._fitBoxes = []
        limits = (("Tilt up (degrees)", -90.0, 90.0, 1.0), ("Down (mm)", -100.0, 100.0, 1.0), ("Back (mm)", -100.0, 100.0, 1.0),
                  ("Size (%)", 50.0, 200.0, 5.0))
        for (label, low, high, step), value in zip(limits, self.logic.controllerFit()):
            box = qt.QDoubleSpinBox()
            box.decimals = 0
            box.setRange(low, high)
            box.singleStep = step
            box.value = value
            box.setAccessibleName(label)
            form.addRow(label, box)
            self._fitBoxes.append(box)
        apply = qt.QPushButton("Apply")
        apply.toolTip = "Moves the drawn controllers. A running headset reconnects for a few seconds."
        apply.clicked.connect(lambda: self.logic.applyControllerFit([box.value for box in self._fitBoxes]))
        form.addRow(apply)
        self.layout.addWidget(section)

    def onVoiceToggled(self, checked):
        if not checked:
            self.logic.setVoiceEnabled(False)
            self.ui.voiceStatus.text = ""
            return
        self.ui.voiceStatus.text = "Starting voice commands…"
        slicer.app.processEvents()
        with slicer.util.WaitCursor():
            error = self.logic.setVoiceEnabled(True)
        if error:
            self.ui.voiceStatus.text = f"Voice commands off: {error}"
            self.ui.voiceCheckBox.blockSignals(True)
            self.ui.voiceCheckBox.checked = False
            self.ui.voiceCheckBox.blockSignals(False)
        else:
            self.ui.voiceStatus.text = f"Listening on {self.logic.voice.microphone}. Right A, or Space in Keyboard+Mouse mode, switches voice off."

    def onLoadAnatomy(self):
        folder = qt.QFileDialog.getExistingDirectory(None, "FreeSurfer subject folder")
        if not folder:
            return
        error = self.logic.loadAnatomy(folder)
        if error:
            slicer.util.errorDisplay(f"Could not load the anatomy. {error}")

    def onRestartSlicer(self):
        if self.logic.timeRunning and not slicer.util.confirmOkCancelDisplay(
                "A session is running. Restart Slicer without clicking End? This session's results are not saved."):
            return
        _restartSlicer()

    def cleanup(self) -> None:
        """Called when the application closes and the module widget is destroyed."""
        self.removeObservers()
        if self.logic is not None:
            self.logic.stopHangWatch()

    def enter(self) -> None:
        """Called each time the user opens this module."""
        # Make sure parameter node exists and observed
        self.initializeParameterNode()

    def exit(self) -> None:
        """Called each time the user opens a different module."""
        # Do not react to parameter node changes (GUI will be updated when the user enters into the module)
        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            self._parameterNodeGuiTag = None
            # self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)

    def onSceneStartClose(self, caller, event) -> None:
        """Called just before the scene is closed."""
        # Parameter node will be reset, do not use it anymore
        self.setParameterNode(None)

    def onSceneEndClose(self, caller, event) -> None:
        """Called just after the scene is closed."""
        # If this module is shown while the scene is closed then recreate a new parameter node immediately
        if self.parent.isEntered:
            self.initializeParameterNode()

    def initializeParameterNode(self) -> None:
        """Ensure parameter node exists and observed."""
        # Parameter node stores all user choices in parameter values, node selections, etc.
        # so that when the scene is saved and reloaded, these settings are restored.

        self.setParameterNode(self.logic.getParameterNode())

        # Select default input nodes if nothing is selected yet to save a few clicks for the user
        # if not self._parameterNode.inputVolume:
        #     firstVolumeNode = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLScalarVolumeNode")
        #     if firstVolumeNode:
        #         self._parameterNode.inputVolume = firstVolumeNode

    def setParameterNode(self, inputParameterNode: Optional[TractVRParameterNode]) -> None:
        """
        Set and observe parameter node.
        Observation is needed because when the parameter node is changed then the GUI must be updated immediately.
        """

        if self._parameterNode:
            self._parameterNode.disconnectGui(self._parameterNodeGuiTag)
            # self.removeObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)
        self._parameterNode = inputParameterNode
        if self._parameterNode:
            # Note: in the .ui file, a Qt dynamic property called "SlicerParameterName" is set on each
            # ui element that needs connection.
            self._parameterNodeGuiTag = self._parameterNode.connectGui(self.ui)
    #         self.addObserver(self._parameterNode, vtk.vtkCommand.ModifiedEvent, self._checkCanApply)
    #         self._checkCanApply()

    # def _checkCanApply(self, caller=None, event=None) -> None:
    #     if self._parameterNode and self._parameterNode.inputVolume and self._parameterNode.thresholdedVolume:
    #         self.ui.applyButton.toolTip = _("Compute output volume")
    #         self.ui.applyButton.enabled = True
    #     else:
    #         self.ui.applyButton.toolTip = _("Select input and output volume nodes")
    #         self.ui.applyButton.enabled = False

    # def onApplyButton(self) -> None:
    #     """Run processing when user clicks "Apply" button."""
    #     with slicer.util.tryWithErrorDisplay(_("Failed to compute results."), waitCursor=True):
    #         # Compute output
    #         self.logic.process(self.ui.inputSelector.currentNode(), self.ui.outputSelector.currentNode(),
    #                            self.ui.imageThresholdSliderWidget.value, self.ui.invertOutputCheckBox.checked)

    #         # Compute inverted output (if needed)
    #         if self.ui.invertedOutputSelector.currentNode():
    #             # If additional output volume is selected then result with inverted threshold is written there
    #             self.logic.process(self.ui.inputSelector.currentNode(), self.ui.invertedOutputSelector.currentNode(),
    #                                self.ui.imageThresholdSliderWidget.value, not self.ui.invertOutputCheckBox.checked, showResult=False)


#
# TractVRLogic
#


class TractVRV1Logic(ScriptedLoadableModuleLogic, VTKObservationMixin):
    """This class should implement all the actual
    computation done by your module.  The interface
    should be such that other python code can import
    this class and make use of the functionality without
    requiring an instance of the Widget.
    Uses ScriptedLoadableModuleLogic base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def __init__(self) -> None:
        """Called when the logic class is instantiated. Can be used for initializing member variables."""
        ScriptedLoadableModuleLogic.__init__(self)
        VTKObservationMixin.__init__(self)
        self.vrLogic = None
        self.ui = None
        self.startTime = None
        self.endTime = None
        self.updateClickCount = 0
        self.undoClickCount = 0
        self._cutHistory = []
        self._cutCurrent = None
        self.cubeMoveCount = 0
        self.timeRunning = False

        # >>> NEW: variables de tracking d’interactions et caméra
        self.vrInteractor = None
        self._buttonObserversIds = []
        self._hmdObserverId = None
        self._headTransformNode = None

        # >>> NEW: right "B" button -> Update Fiber
        self._updateFiberObserverTag = None
        self._menuSuppressObserverTag = None
        self._bButtonDown = False  # state flag: True between press and release
        self._aButtonDown = False
        self._aChord = False
        self._keepMode = False
        self._fadeNode = None
        self._fadeExtract = None
        self._fadeLut = None
        self._fadeMatrix = vtk.vtkMatrix4x4()
        self._fadeActors = {}
        self._menuOrigin = None
        self._lastModeSwitchAt = None

        # >>> NEW: left stick turntable rotation + modifier (roll) button
        self._leftStickObserverTag = None
        self._rotationModifierObserverTag = None
        self._rightGripObserverTag = None
        self._leftStickX = 0.0
        self._leftStickY = 0.0
        self._rightStickX = 0.0
        self._rightStickY = 0.0
        self._strafeTickAt = None
        self._rightStickObserverTag = None
        self._flySpeed = VR_FLY_SPEED_M_PER_S
        self._flyingTakenOver = False
        self._modifierHeld = False
        self._gripRolled = False
        self._fiberPivotWorld = None
        self._lastRotationTickTime = None
        self._rotationTimer = None  # 5.12.0 fallback: QTimer continuous tick
        self._spinning = False
        self._spinSpeed = voice_commands.ROTATION_START_DEG_PER_S
        self._spinTickAt = None
        self._propGrabSuppressTag = None
        self._leftControllerNode = None
        self._leftButtonDown = {}

        self.fbn = None
        self.efr = None
        self.implicitBool = None
        self.tools = {}
        self.activeTool = None
        self._cubeCountedCenter = None
        self._fiberIndex = None
        self._appliedCut = None
        self._bundleTransformNode = None
        self._cutBundleTransform = vtk.vtkTransform()
        self._freezeLog = None
        self._stallDumper = None
        self._stackWatcher = None
        self._hangHeartbeat = None
        self._cutTimer = QTimer()
        self._cutTimer.setSingleShot(True)
        self._cutTimer.setInterval(CUT_REFRESH_MS)
        self._cutTimer.timeout.connect(self._refreshCut)
        self.profiler = FrameProfiler()
        self.room = VirtualRoom()
        self._roomViewWidget = None
        self._frameRenderWindow = None
        self._frameObserverTags = []
        self._frameStartedAt = None
        self._frameEndedAt = None
        self._profileMode = None
        self._profileModeAt = None
        self._profiledModes = set()
        self._vrRenderer = None
        self._textCount = 0
        self._textCountAt = 0.0
        self._lastFrameAt = None
        self._lastHeadsetPoseAt = None
        self._lastLeftPoseAt = None
        self._stallTimer = None
        self._stallSince = None
        self._autoReconnectAt = None
        self._stallHeadPose = None
        self._framesSinceAttach = 0
        self._tableMode = False
        self._tablePending = False
        self._recentrePending = False
        self.anatomy = AnatomyOverlay()
        self.menu = VRMenu(menu_page.QtRowPainter(), self.profiler.add)
        self.saveFolders = []
        self._structureOrder = []
        self._saveFolderIndex = 0
        self._saveFolderChosen = None
        self._saveBase = None
        self._saveName = None
        self._saveStatus = None
        self._savedPolyData = None
        self._browser = None
        self._loadConfirm = None
        self._loading = None
        self._loadStatus = {}
        self._subjectFolder = None
        self.keyboard = VRKeyboard()
        self.hints = command_hints.CommandHints()
        self.sources = input_source.InputSources()
        self._modelNames = {}
        self._modelsUnreachable = False
        self.controllers = controller_actors.ControllerActors()
        try:
            folder = vr_wrappers.load()
            print(f"[VR][input] VR model wrappers loaded from {folder}" if folder else "[VR][input] VR model wrappers not found: remotes and hand models stay as VTK draws them")
        except ImportError as error:
            print(f"[VR][input] VR model wrappers failed to load: {error}")
        self._hintsOn = True
        self.voice = None
        self._voiceHud = voice.VoiceHud()
        self.voiceCommandCount = 0
        self.voiceUnknownCount = 0
        self._voiceSequence = voice_commands.Sequencer()
        self.inputHook = input_hook.InputHook()
        self._kmMode = False
        self._kmWanted = False
        self._remoteSwallow = None
        self._menuTabCross = vr_menu.TabCross(MENU_SCALE)
        self._kmHeld = set()
        self._kmLateralMm = 0.0
        self._kmFixed = False
        self._savedBackgroundAlpha = None
        self._firstHeadPose = None
        self._headPoseLive = False
        self.startPlacement = start_placement.StartPlacement()
        self._leftPinch = False
        self._rightPinch = False
        self._pinchChorded = False
        self._pinchSpan = None
        self._pinchStartSpan = None
        self._pinchZooming = False
        self._pinchVector = None
        self._pinchTurnDeg = 0.0
        self._pinchMid = None
        self._pinchMovedM = 0.0
        self._menuPoint = None
        self._menuHoverItem = None
        self._menuScrollAt = None
        self._rightPickHeld = False
        self._rightPinchAt = None
        self._rightPinchStart = None
        self._rightDial = None
        self._fiberLocator = None
        self._fiberPin = None
        self._installHandMenu()
        self._frameTimer = None
        self._hookRetryAt = 0.0
        self.mouseKeyboardCount = 0
        self._sliceHeld = 0
        self._menuStickLatched = False
        self._menuRepeat = None
        self._fiberFeatures = dict(FIBER_FEATURE_START)
        self._fibersShown = True
        self._colourScheme = "Direction"
        self._colourNode = None
        self._directionDisplay = None
        self._toolNumberShown = False
        self._toolNumberCount = 0
        self._toolNumberSizeMm = TOOL_NUMBER_SIZE_START_MM
        self._toolNumberActor = None
        self._toolNumberWanted = False
        self._toolNumberRenderer = None
        self._toolDistanceMm = TOOL_DISTANCE_START_MM
        self._rayWidthTag = None
        self._fileModels = None
        self._fileModelScanAt = 0.0
        self._sliceRepeatAt = None

        self.buttonPressCount = 0
        self.buttonReleaseCount = 0
        self.interactionCount = 0  # press→release
        self._pressedState = {}    # {(device,input): bool}

        self.hmdDistance_mm = 0.0
        self.hmdRotation_deg = 0.0
        self._lastHMDPos = None     # [x,y,z] en mm (RAS)
        self._lastHMDQuat = None    # (w,x,y,z) 

        self._sceneHMDObserverId = None 

        self._camEpsMm = 0.1      # seuil mm pour ignorer le micro-bruit
        self._camEpsDeg = 0.1     # seuil deg

        self.vrCamTransMm = 0.0   # distance cumulée du point de vue VR
        self.vrCamRotDeg  = 0.0   # rotation cumulée (changement d'axe de visée)
        self._vrCamLastPos = None
        self._vrCamLastDir = None
    

    def getParameterNode(self):
        return TractVRParameterNode(super().getParameterNode())

    # >>> NEW: utilitaires quaternion
    def _mat_to_quat(self, m: vtk.vtkMatrix4x4):
        # Convertit une 3x3 rotation en quaternion (w,x,y,z)
        r00, r01, r02 = m.GetElement(0,0), m.GetElement(0,1), m.GetElement(0,2)
        r10, r11, r12 = m.GetElement(1,0), m.GetElement(1,1), m.GetElement(1,2)
        r20, r21, r22 = m.GetElement(2,0), m.GetElement(2,1), m.GetElement(2,2)
        tr = r00 + r11 + r22
        if tr > 0:
            S = math.sqrt(tr + 1.0) * 2
            w = 0.25 * S
            x = (r21 - r12) / S
            y = (r02 - r20) / S
            z = (r10 - r01) / S
        elif (r00 > r11) and (r00 > r22):
            S = math.sqrt(1.0 + r00 - r11 - r22) * 2
            w = (r21 - r12) / S
            x = 0.25 * S
            y = (r01 + r10) / S
            z = (r02 + r20) / S
        elif r11 > r22:
            S = math.sqrt(1.0 + r11 - r00 - r22) * 2
            w = (r02 - r20) / S
            x = (r01 + r10) / S
            y = 0.25 * S
            z = (r12 + r21) / S
        else:
            S = math.sqrt(1.0 + r22 - r00 - r11) * 2
            w = (r10 - r01) / S
            x = (r02 + r20) / S
            y = (r12 + r21) / S
            z = 0.25 * S
        return (w, x, y, z)

    def _quat_angle_deg(self, q1, q2):
        # angle entre deux orientations (quaternions normalisés)
        w1,x1,y1,z1 = q1
        w2,x2,y2,z2 = q2
        dot = w1*w2 + x1*x2 + y1*y2 + z1*z2
        dot = max(-1.0, min(1.0, dot))
        # distance angulaire (radians), tenir compte du signe (q et -q sont identiques)
        angle = 2.0 * math.acos(abs(dot))
        return math.degrees(angle)


    # >>> NEW: callback bouton 3D (press/release)
    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onVRButtonEvent(self, caller, event, calldata):
        ed = vtk.vtkEventData.SafeDownCast(calldata)
        if not ed or not isinstance(ed, vtk.vtkEventDataDevice3D):
            return
        device = int(ed.GetDevice())  # HMD/LeftController/RightController
        input_ = int(ed.GetInput())   # Trigger/Grip/TrackPad/Button…
        action = int(ed.GetAction())  # Press=1, Release=2, Touch=3, Untouch=4 (valeurs VTK)
        key = (device, input_)

        # Comptage press/release
        if action == vtk.vtkEventDataAction.Press:
            self.buttonPressCount += 1
            self._pressedState[key] = True
        elif action == vtk.vtkEventDataAction.Release:
            self.buttonReleaseCount += 1
            # interaction = appui→relâche sur la même (device,input)
            if self._pressedState.get(key):
                self.interactionCount += 1
            self._pressedState[key] = False

    def _armFreezeWatchdog(self):
        if self._freezeLog is None:
            folder = os.path.join(tempfile.gettempdir(), "Slicer")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, f"TractVR_freeze_{datetime.now():%Y%m%d_%H%M%S}.txt")
            self._freezeLog = open(path, "w")
            self._freezeLog.write(f"Python stacks dumped every {FREEZE_DUMP_AFTER_S:.0f} s while Slicer's main thread stalls\n")
            self._freezeLog.flush()
            self._stallDumper = stall_dump.StallDumper(self._freezeLog, FREEZE_DUMP_AFTER_S)
            self._stallDumper.start()
            self._startStackWatcher(folder)
        self._stallDumper.beat()
        if self._stackWatcher is not None:
            try:
                self._stackWatcher.stdin.write(b"\n")
                self._stackWatcher.stdin.flush()
            except OSError:
                self._stopStackWatcher()

    def startHangWatch(self):
        if self._hangHeartbeat is not None:
            return
        self._hangHeartbeat = QTimer()
        self._hangHeartbeat.setInterval(HANG_HEARTBEAT_MS)
        self._hangHeartbeat.timeout.connect(self._armFreezeWatchdog)
        self._hangHeartbeat.start()
        self._armFreezeWatchdog()

    def controllerFit(self):
        settings = qt.QSettings()
        fresh = str(settings.value(controller_models.FIT_DEFAULTS_KEY)) != str(controller_models.FIT_DEFAULTS_VERSION)
        if fresh:
            settings.setValue(controller_models.FIT_DEFAULTS_KEY, controller_models.FIT_DEFAULTS_VERSION)
        fit = []
        for key, default in controller_models.FIT_SETTINGS:
            if fresh or settings.value(key) is None:
                settings.setValue(key, default)
            fit.append(float(settings.value(key)))
        return tuple(fit)

    def correctControllerModels(self):
        if not hasattr(slicer.modules, "virtualreality"):
            return False
        degrees, downMm, backMm, sizePct = fit = self.controllerFit()
        started = time.perf_counter()
        try:
            folder = slicer.modules.virtualreality.logic().ComputeControllerModelsPath()
            changed = controller_models.correctInstalled(folder, fit)
        except (OSError, ValueError) as error:
            print(f"[VR][controllers] models left as installed: {error}")
            return False
        try:
            if hand_model.install(folder):
                print("[VR][controllers] hand triangle model added for bare hands.")
        except (OSError, ValueError) as error:
            print(f"[VR][controllers] hand model not added: {error}")
        try:
            if not self.controllers.build(folder):
                print("[VR][controllers] Quest remote models not found: TractVR draws only the hand triangles")
        except (OSError, ValueError, AttributeError) as error:
            print(f"[VR][controllers] TractVR controller models not built: {error}")
        if changed:
            print(f"[VR][controllers] Quest controller models pitched up {degrees:g} degrees, moved {downMm:g} mm down, "
                  f"{backMm:g} mm back and sized {sizePct:g}% in {(time.perf_counter() - started) * 1000.0:.0f} ms.")
        return bool(changed)

    def applyControllerFit(self, fit):
        settings = qt.QSettings()
        settings.setValue(controller_models.FIT_DEFAULTS_KEY, controller_models.FIT_DEFAULTS_VERSION)
        for (key, _), value in zip(controller_models.FIT_SETTINGS, fit):
            settings.setValue(key, float(value))
        if not self.correctControllerModels() or self._frameRenderWindow is None:
            return
        print("[VR][controllers] reconnecting the headset to load the moved controller models.")
        self._teardownVRSensors()
        vrLogic = slicer.modules.virtualreality.logic()
        vrLogic.SetVirtualRealityActive(False)
        vrLogic.SetVirtualRealityConnected(False)
        self._lastModeSwitchAt = time.monotonic()
        QTimer.singleShot(CONTROLLER_FIT_RECONNECT_MS, lambda: self.onStartVR(resetSession=False))

    def stopHangWatch(self):
        if self._hangHeartbeat is not None:
            self._hangHeartbeat.stop()
            self._hangHeartbeat = None
        self._disarmFreezeWatchdog()

    def _startStackWatcher(self, folder):
        if os.name != "nt":
            return
        script = os.path.join(os.path.dirname(__file__), "TractVRV1Lib", "hang_stack.py")
        python = os.path.join(os.path.dirname(sys.executable), "python-real.exe")
        if not os.path.exists(python):
            python = sys.executable
        try:
            self._stackWatcher = subprocess.Popen(
                [python, script, str(os.getpid()), str(threading.get_native_id()), folder],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            print(f"[VR][stall] native stack watcher not started: {error}")

    def _stopStackWatcher(self):
        if self._stackWatcher is not None:
            try:
                self._stackWatcher.stdin.close()
            except OSError:
                pass
            self._stackWatcher.terminate()
            self._stackWatcher = None

    def _disarmFreezeWatchdog(self):
        if self._stallDumper is not None:
            self._stallDumper.stop()
            self._stallDumper = None
        self._stopStackWatcher()
        if self._freezeLog is not None:
            self._freezeLog.close()
            self._freezeLog = None

    # >>> NEW: callback mouvement HMD (intègre translation & rotation)

    def _onHMDTransformModified(self, caller, event):
        self._lastHeadsetPoseAt = time.monotonic()
        self._armFreezeWatchdog()
        with self.profiler.timed("Headset tracking"):
            self._trackHMDPose(caller)
        if ((self._tablePending or self._recentrePending) and isinstance(caller, slicer.vtkMRMLTransformNode)
                and not self._headPoseTracked(caller)):
            return
        if self._tablePending and isinstance(caller, slicer.vtkMRMLTransformNode):
            with self.profiler.timed("Table placement"):
                self._placeTable(caller)
        if self.room.shell is not None and isinstance(caller, slicer.vtkMRMLTransformNode):
            self._followHeadWithShell(caller)
        if self._recentrePending and isinstance(caller, slicer.vtkMRMLTransformNode):
            self._recentrePending = False
        if self.startPlacement.active and isinstance(caller, slicer.vtkMRMLTransformNode):
            self._watchStartPlacement(caller)

    def _headPhysical(self, node):
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if renderWindow is None:
            return None
        world = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToParent(world)
        worldToPhysical = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(worldToPhysical)
        worldToPhysical.Invert()
        physical = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Multiply4x4(worldToPhysical, world, physical)
        position = [physical.GetElement(r, 3) for r in range(3)]
        forward = _normalize([-physical.GetElement(r, 2) for r in range(3)])
        return position, forward, time.monotonic()

    def _watchStartPlacement(self, node):
        sample = self._headPhysical(node)
        if sample is None:
            return
        result = self.startPlacement.sample(*sample)
        if result is None:
            return
        if result[0] == "jump":
            print(f"[VR] Passthrough start: the headset's tracking origin jumped {result[1] * 100:.0f} cm and "
                  f"{result[2]:.0f} deg in one frame, the bundle comes in front again.")
            self._recenterFiberBundleInView()
            return
        if result[0] == "moved":
            print(f"[VR] Passthrough start: the head settled {result[1] * 100:.0f} cm and {result[2]:.0f} deg away "
                  "from where the bundle was placed, the bundle comes in front again.")
            self._recenterFiberBundleInView()
            return
        print(f"[VR] Passthrough start: bundle placed in front {result[1]:.1f} s after tracking went live, "
              f"{'head steady' if result[0] == 'steady' else 'head never steady, placed anyway'}.")
        with self.profiler.timed("Passthrough start: recentre bundle"):
            self._recenterFiberBundleInView()

    def _headPoseTracked(self, node):
        if self._headPoseLive:
            return True
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToParent(m)
        pose = [m.GetElement(r, c) for r in range(3) for c in range(4)]
        now = time.monotonic()
        if self._firstHeadPose is None:
            self._firstHeadPose = (pose, now)
            return False
        first, at = self._firstHeadPose
        moved = max(abs(a - b) for a, b in zip(pose, first)) > HEAD_POSE_MOVED
        if moved or now - at >= HEAD_POSE_WAIT_S:
            self._headPoseLive = True
            print(f"[VR] Head tracking live {now - at:.1f} s after the first pose"
                  f"{'' if moved else ', the pose never moved'}: the bundle and room are placed now.")
        return self._headPoseLive

    def _trackHMDPose(self, caller):
         # On lit la pose depuis le node qui a changé (caller) sinon depuis le HMD connu
        node = caller if isinstance(caller, slicer.vtkMRMLTransformNode) else self._headTransformNode
        if not node:
            return

        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToParent(m)

        # Position du point de vue VR = position du HMD
        pos = (m.GetElement(0,3), m.GetElement(1,3), m.GetElement(2,3))
        # Direction de visée "caméra" = -Z du repère HMD (forward)
        fwd = (-m.GetElement(0,2), -m.GetElement(1,2), -m.GetElement(2,2))

        # --- Translation cumulée (comme ton desktop) ---
        if self._vrCamLastPos is not None:
            dp = (pos[0]-self._vrCamLastPos[0], pos[1]-self._vrCamLastPos[1], pos[2]-self._vrCamLastPos[2])
            dmm = _norm(dp)
            if dmm > self._camEpsMm:
                self.vrCamTransMm += dmm
                self._vrCamLastPos = pos
        else:
            self._vrCamLastPos = pos

        # --- Rotation cumulée (changement d'axe de visée) ---
        if self._vrCamLastDir is not None:
            ddeg = _angle_deg(self._vrCamLastDir, fwd)
            if ddeg > self._camEpsDeg:
                self.vrCamRotDeg += ddeg
                self._vrCamLastDir = fwd
        else:
            self._vrCamLastDir = fwd

        # Alimente tes champs existants (affichage/CSV)
        self.hmdDistance_mm = self.vrCamTransMm
        self.hmdRotation_deg = self.vrCamRotDeg

    def onTractDisplay(self):
        if not hasattr(self, 'tractoDisplayWidget'):
            self.tractoDisplayWidget = slicer.modules.tractographydisplay.createNewWidgetRepresentation()
            self.tractoDisplayWidget.setWindowFlags(self.tractoDisplayWidget.windowFlags | Qt.Tool)

            class ClickOutsideFilter(QObject):
                def __init__(self, parentWidget):
                    super().__init__()
                    self.parentWidget = parentWidget

                def eventFilter(self, obj, event):
                    if event.type() == QEvent.MouseButtonPress:
                        if self.parentWidget.isVisible() and not self.parentWidget.geometry.contains(event.globalPos()):
                            self.parentWidget.close()
                    return False

            self._clickFilter = ClickOutsideFilter(self.tractoDisplayWidget)
            QApplication.instance().installEventFilter(self._clickFilter)

            self.tractoDisplayWidget.destroyed.connect(
                lambda: QApplication.instance().removeEventFilter(self._clickFilter)
            )


        self.tractoDisplayWidget.show()
        self.tractoDisplayWidget.raise_()


    #@vtk.calldata_type(vtk.VTK_OBJECT)
    def _warnSilentNetworkDrives(self):
        silent = network_drives.silentDrives(network_drives.remoteDrives(), NETWORK_DRIVE_WAIT_S)
        if not silent:
            return
        names = ", ".join(f"{drive[:2]} ({network_drives.remoteName(drive) or 'network'})" for drive in silent)
        message = (f"Network drive {names} does not answer. Slicer freezes when it lists that drive, "
                   "often right after Stop session. Connect the ETS VPN, or remove the drive with net use, then start VR.")
        print(f"[VR][drives] {message}")
        slicer.util.warningDisplay(message)

    def onStartVR(self, roiNode=None, resetSession=True):
        self.defaultVRCamera = None
       
        if hasattr(slicer.modules, "virtualreality"):
            # Clean up any observers left over from a previous Start VR call (e.g. if "End Task"
            # was never clicked in between) so they cannot pile up and double-apply input.
            self._teardownVRSensors()

            if resetSession:
                self._warnSilentNetworkDrives()
            self.sources.reset()
            self.hints.kind = command_hints.HANDS
            vr = slicer.modules.virtualreality
            self._applyPassthrough(vr)
            vr.logic().SetVirtualRealityConnected(True)
            startError = self._vrStartError(vr)
            if startError:
                vr.logic().SetVirtualRealityConnected(False)
                message = (f"VR could not start ({startError}). Put the headset on, launch Quest Link, "
                           "then click Restart Slicer and Start VR again.")
                print(f"[VR] {message}")
                if resetSession:
                    slicer.util.errorDisplay(message)
                return
            vr.logic().SetVirtualRealityActive(True)
            vr.widgetRepresentation().setControllerTransformsUpdate(True)
            vr.widgetRepresentation().setHMDTransformUpdate(True)
            vr.viewWidget().setGrabObjectsEnabled(True)
            # vr.viewWidget().SetGestureButtonToGrip()
            print("VR works")
            self._reportPassthrough(vr)
            self._ensureBundle()
            self._attachFrameObservers(vr)
            self._updateRoom(vr)

            if resetSession:
                self.disableSelection()
                self.startTime = time.perf_counter()
                self.updateClickCount = 0
                self.undoClickCount = 0
                self.cubeMoveCount = 0
                self.timeRunning = True
                self.profiler.reset()

                # Reset métriques à chaque session
                self.buttonPressCount = 0
                self.buttonReleaseCount = 0
                self.interactionCount = 0
                self.voiceCommandCount = 0
                self.voiceUnknownCount = 0
                self.mouseKeyboardCount = 0
                self._pressedState.clear()
                self.hmdDistance_mm = 0.0
                self.hmdRotation_deg = 0.0

                self.vrCamTransMm = 0.0
                self.vrCamRotDeg  = 0.0
                self._vrCamLastPos = None
                self._vrCamLastDir = None

            # >>> NEW: reset état rotation tourne-disque (stick gauche + modificateur)
            self._leftStickX = 0.0
            self._leftStickY = 0.0
            self._rightStickX = self._rightStickY = 0.0
            self._strafeTickAt = None
            self._modifierHeld = False
            self._fiberPivotWorld = None
            self._lastRotationTickTime = None

            # Two-layer observer design to handle both Slicer 5.12.0 and 5.12.3:
            #
            # Slicer 5.12.0 (SlicerVR @ old KitwareMedical build):
            #   Only the legacy VTK-level manifest is present:
            #     lib/.../xr_actions/: B -> "showmenu" -> Menu3DEvent
            #   No per-control events (RightButton2ClickEvent absent) -> try block fails.
            #   Menu3DEvent is the only signal, so Layer 1 handles everything.
            #
            # Slicer 5.12.3 (SlicerVR @ ae4fa18):
            #   SlicerVR ships its own manifest that replaces the VTK-level one:
            #     share/.../VirtualReality/xr_actions/: B -> "right_button2_click" -> RightButton2ClickEvent
            #   Menu3DEvent no longer fires for B. Per-control events exist -> try block succeeds.
            #   Layer 2 handles B; Layer 1 Menu3DEvent observer is registered but never called.
            #
            # Layer 1 (always, any SlicerVR version): Menu3DEvent observer.
            #   - Aborts the event so the built-in VR menu widget cannot open.
            #   - Calls onSaveFiber() on press (sole trigger for Slicer 5.12.0).
            #   - In Slicer 5.12.3 the SlicerVR manifest replaces the VTK one so
            #     Menu3DEvent never fires for B; this observer is registered but idle.
            #
            # Layer 2 (optional, Slicer 5.12.3+): per-control OpenXR event observers.
            #   - RightButton2ClickEvent -> onSaveFiber() via _bButtonDown state flag.
            #     Calldata is not inspected: the VTK type varies by SlicerVR build and
            #     SafeDownCast to vtkEventDataDevice3D returns None for boolean actions.
            #     A press/release toggle flag filters the event instead.
            #   - LeftThumbstickEvent / LeftAimPoseEvent -> turntable rotation.
            #   - LeftGripClickEvent -> rotation modifier.
            self.vrInteractor = vr.viewWidget().interactor()
            if self.vrInteractor:
                highPriority = 100.0
                self._bButtonDown = False

                # Layer 1: always suppress Menu3DEvent (and update fiber as fallback).
                self._menuSuppressObserverTag = self.vrInteractor.AddObserver(
                    vtk.vtkCommand.Menu3DEvent, self._onBButtonMenuEvent, highPriority
                )
                self._buttonObserversIds.append(self._menuSuppressObserverTag)

                self._propGrabSuppressTag = self.vrInteractor.AddObserver(
                    vtk.vtkCommand.PositionProp3DEvent, self._onSuppressPropGrab, highPriority
                )
                self._buttonObserversIds.append(self._propGrabSuppressTag)
                self._blockTwoHandGesture(highPriority)

                # Layer 2: per-control events (Slicer 5.12.3+ only).
                try:
                    import vtkSlicerVirtualRealityModuleMRMLDisplayableManagerPython as vtkSlicerVRMRMLDM
                    ControllerEvents = vtkSlicerVRMRMLDM.vtkVirtualRealityViewOpenXRInteractorStyle

                    # Right "A" (right_button1_click) -> press/release/interaction counting
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(ControllerEvents.RightButton1ClickEvent, self._onVRButtonEvent)
                    )
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(ControllerEvents.RightButton1ClickEvent, self._onAButtonEvent)
                    )
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(
                            ControllerEvents.RightThumbstickClickEvent, self._onRightStickClickEvent, highPriority)
                    )
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(
                            ControllerEvents.LeftThumbstickClickEvent, self._onLeftStickClickEvent, highPriority)
                    )

                    # Right "B" (right_button2_click) -> Update Fiber.
                    # _onUpdateFiberButtonEvent handles the vtkEventDataDevice calldata used by
                    # per-control boolean events (distinct from vtkEventDataDevice3D).
                    self._updateFiberObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.RightButton2ClickEvent, self._onUpdateFiberButtonEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._updateFiberObserverTag)

                    # Left thumbstick (left_thumbstick) -> cache stick position
                    self._leftStickObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.LeftThumbstickEvent, self._onLeftStickEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._leftStickObserverTag)
                    self._rightStickObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.RightThumbstickEvent, self._onRightStickEvent, highPriority)
                    self._buttonObserversIds.append(self._rightStickObserverTag)
                    self._takeOverFlying()

                    # Left aim pose (left_aim_pose) -> per-frame turntable rotation tick
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(ControllerEvents.LeftAimPoseEvent, self._onLeftControllerMoveEvent)
                    )

                    # Left grip (left_grip_click) -> rotation modifier; AbortFlagOn prevents
                    # default prop-grab on the left controller
                    self._rotationModifierObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.LeftGripClickEvent, self._onRotationModifierEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._rotationModifierObserverTag)

                    self._rightGripObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.RightGripClickEvent, self._onRightGripEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._rightGripObserverTag)

                    self._rightTriggerObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.RightTriggerClickEvent, self._onRightTriggerEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._rightTriggerObserverTag)

                    self._rightPinchObserverTag = self.vrInteractor.AddObserver(
                        ControllerEvents.RightSystemClickEvent, self._onRightPinchEvent, highPriority
                    )
                    self._buttonObserversIds.append(self._rightPinchObserverTag)

                    for eventId, handler in (
                        (ControllerEvents.LeftButton1ClickEvent, self._onShrinkToolEvent),
                        (ControllerEvents.LeftButton2ClickEvent, self._onGrowToolEvent),
                        (ControllerEvents.LeftTriggerClickEvent, self._onLeftTriggerEvent),
                        (ControllerEvents.LeftMenuClickEvent, self._onMenuButtonEvent),
                    ):
                        self._buttonObserversIds.append(self.vrInteractor.AddObserver(eventId, handler, highPriority))

                    self._gateRemotes([(vtk.vtkCommand.Menu3DEvent, "Menu3DEvent")] + [(getattr(ControllerEvents, name), name) for name in (
                        "RightButton1ClickEvent", "RightButton2ClickEvent", "RightThumbstickClickEvent",
                        "LeftThumbstickClickEvent", "LeftThumbstickEvent", "RightThumbstickEvent",
                        "LeftGripClickEvent", "RightGripClickEvent", "RightTriggerClickEvent",
                        "LeftButton1ClickEvent", "LeftButton2ClickEvent", "LeftTriggerClickEvent",
                        "LeftMenuClickEvent", "RightSystemClickEvent")], highPriority + 1.0)
                    print("[VR] Per-control OpenXR events registered (Slicer 5.12.3+).")
                    self._startFrameTimer()
                except Exception as e:
                    print(f"[VR] Per-control events unavailable, falling back to Move3DEvent + QTimer (Slicer 5.12.0): {e}")
                    # Slicer 5.12.0: per-control events absent.
                    # Move3DEvent fires only on thumbstick VALUE CHANGE (not every frame), so it
                    # can only update the stick cache, not drive the rotation tick itself.
                    # A QTimer at ~90 Hz provides the continuous tick independently.
                    self._buttonObserversIds.append(
                        self.vrInteractor.AddObserver(
                            vtk.vtkCommand.Move3DEvent, self._onVRMove3DFallback
                        )
                    )
                    self._rotationTimer = QTimer()
                    self._rotationTimer.setInterval(11)  # ~90 Hz
                    self._rotationTimer.timeout.connect(self._onLeftControllerMoveEvent)
                    self._rotationTimer.start()
                    print("[VR] Rotation timer started.")

            self._initHMDTracking()

    def _updateRoom(self, vr):
        self._firstHeadPose = None
        self._headPoseLive = False
        self.startPlacement.reset()
        if self._passthroughMode():
            print("[VR] Passthrough on: no virtual room or table. The bundle comes in front of you. Right stick click recentres it.")
            self._recentrePending = True
            self.startPlacement.arm()
            return
        if not VirtualRoom.available():
            print("[VR] Virtual room needs the VRStage module of SlicerVirtualReality. It is not installed.")
            return
        viewWidget = vr.viewWidget()
        renderWindow = viewWidget.renderWindow() if viewWidget else None
        renderer = renderWindow.GetRenderers().GetFirstRenderer() if renderWindow else None
        if renderer is None:
            print("[VR] Virtual room skipped: no VR renderer.")
            return
        self._roomViewWidget = viewWidget
        self._tablePending = True
        self._tableMode = True

    def _placeTable(self, headNode):
        self._tablePending = False
        self._recentrePending = False
        renderWindow = self._roomViewWidget.renderWindow() if self._roomViewWidget else None
        renderer = renderWindow.GetRenderers().GetFirstRenderer() if renderWindow else None
        if renderer is None:
            return
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        headWorld = vtk.vtkMatrix4x4()
        headNode.GetMatrixTransformToParent(headWorld)
        pivot = self._getFiberPivotWorld()
        radius = 0.0
        if pivot is not None:
            b = self.fbn.GetPolyData().GetBounds()
            radius = _norm([b[1] - b[0], b[3] - b[2], b[5] - b[4]]) / 2.0
        stage, tableLocal, placed = stagePlacement(physicalToWorld, headWorld, pivot, radius)
        if placed is not None:
            physicalToWorld = placed
        self.room.build(renderer, physicalToWorld, stage)
        self.room.buildTable(renderer, physicalToWorld, tableLocal)
        with self.profiler.timed("Wall MRI views: refresh"):
            self.room.refreshWall(self.anatomy)
        if placed is not None:
            self._setPhysicalToWorld(renderWindow, placed)
            print("[VR] Room and steps placed around you, fiber bundle set above the steps.")
        else:
            print("[VR] Room and steps placed around you. No fiber bundle to place.")

    def _followHeadWithShell(self, headNode):
        renderWindow = self._frameRenderWindow
        if renderWindow is None:
            return
        head = vtk.vtkMatrix4x4()
        headNode.GetMatrixTransformToParent(head)
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        self.room.followHead(
            [head.GetElement(r, 3) for r in range(3)],
            _norm([physicalToWorld.GetElement(r, 0) for r in range(3)]))

    def _setPhysicalToWorld(self, renderWindow, matrix):
        renderWindow.SetPhysicalToWorldMatrix(matrix)
        self.room.reanchor(matrix)

    def _attachFrameObservers(self, vr):
        renderWindow = vr.viewWidget().renderWindow() if vr.viewWidget() else None
        renderer = renderWindow.GetRenderers().GetFirstRenderer() if renderWindow else None
        if renderer is None:
            return
        self._frameRenderWindow = renderWindow
        self._frameObserverTags = [
            renderWindow.AddObserver(vtk.vtkCommand.StartEvent, self._onFrameStart),
            renderWindow.AddObserver(vtk.vtkCommand.EndEvent, self._onFrameEnd),
        ]
        self._vrRenderer = renderer
        self.hints.attach(renderer)
        self.controllers.attach(renderer)
        self._rayWidthTag = renderer.AddObserver(vtk.vtkCommand.EndEvent, self._resetRayLineWidth)
        vrViewNode = slicer.modules.virtualreality.logic().GetVirtualRealityViewNode()
        if vrViewNode is not None and vrViewNode.GetUseDepthPeeling():
            vrViewNode.SetUseDepthPeeling(False)
            print("[VR] Depth peeling off in the headset view: see-through fibers blend in one pass.")
        for tool in self.tools.values():
            tool.attachVR(renderer)
        self._attachFade(renderer)
        self._lastFrameAt = time.monotonic()
        self._stallSince = None
        self._stallHeadPose = None
        self._framesSinceAttach = 0
        self._stallTimer = QTimer()
        self._stallTimer.setInterval(STALL_CHECK_MS)
        self._stallTimer.timeout.connect(self._checkStall)
        self._stallTimer.start()

    def _checkStall(self):
        now = time.monotonic()
        def ago(t):
            return "never" if t is None else f"{now - t:.1f} s ago"
        stalled = self._lastFrameAt is not None and now - self._lastFrameAt > STALL_AFTER_S
        if stalled and self._stallSince is None:
            self._stallSince = self._lastFrameAt
            self._stallHeadPose = self._headPose()
            print(f"[VR][stall] Headset frames stopped {ago(self._lastFrameAt)}. "
                  f"Last headset pose {ago(self._lastHeadsetPoseAt)}, last left controller pose {ago(self._lastLeftPoseAt)}.")
        elif stalled:
            self._reconnectIfStillStalled(now)
        elif self._stallSince is not None:
            print(f"[VR][stall] Headset frames resumed after {now - self._stallSince:.1f} s.")
            self._stallSince = None

    def _headPose(self):
        node = self._headTransformNode
        if node is None:
            return None
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToParent(m)
        return ((m.GetElement(0, 3), m.GetElement(1, 3), m.GetElement(2, 3)),
                (-m.GetElement(0, 2), -m.GetElement(1, 2), -m.GetElement(2, 2)))

    def _reconnectIfStillStalled(self, now):
        if self._framesSinceAttach < FRAMES_BEFORE_AUTO_RECONNECT:
            return
        stalledFor = now - self._stallSince
        if stalledFor < HEADSET_RECONNECT_AFTER_S:
            return
        if self._autoReconnectAt is not None and now - self._autoReconnectAt < HEADSET_RECONNECT_EVERY_S:
            return
        self._autoReconnectAt = now
        pose, start = self._headPose(), self._stallHeadPose
        moved = "unknown" if pose is None or start is None else f"{_norm([a - b for a, b in zip(pose[0], start[0])]):.0f} mm"
        print(f"[VR][stall] No headset frames for {stalledFor:.1f} s, headset pose moved {moved} since: reconnecting the headset.")
        QTimer.singleShot(0, self._reconnectAfterStall)

    def _reconnectAfterStall(self):
        if self._stallSince is None:
            return
        self._lastModeSwitchAt = time.monotonic()
        self.onStartVR(resetSession=False)

    def _detachFrameObservers(self):
        self.menu.close()
        self.hints.detach()
        self.controllers.detach()
        if self._frameRenderWindow is not None:
            for tag in self._frameObserverTags:
                self._frameRenderWindow.RemoveObserver(tag)
        self._frameRenderWindow = None
        self._frameObserverTags = []
        self._frameStartedAt = None
        self._detachFade(self._vrRenderer)
        self._detachToolNumber()
        if self._vrRenderer is not None and self._rayWidthTag is not None:
            self._vrRenderer.RemoveObserver(self._rayWidthTag)
        self._rayWidthTag = None
        self._syncBackgroundAlpha(restore=True)
        self._vrRenderer = None
        if self._stallTimer is not None:
            self._stallTimer.stop()
            self._stallTimer = None
        for tool in self.tools.values():
            tool.detachVR()

    def _onFrameStart(self, caller, event):
        self._frameStartedAt = time.perf_counter()
        if self._frameEndedAt is not None:
            self.profiler.add(f"Between frames, outside render, {self._sceneLabel()}",
                              (self._frameStartedAt - self._frameEndedAt) * 1000.0)

    def _onFrameEnd(self, caller, event):
        self._lastFrameAt = time.monotonic()
        self._framesSinceAttach += 1
        if self._frameStartedAt is not None:
            self.profiler.add(f"Render, both eyes, {self._sceneLabel()}", (time.perf_counter() - self._frameStartedAt) * 1000.0)
            self._frameStartedAt = None
        self._frameEndedAt = time.perf_counter()
        self._profileFramesOnce()

    def _profileFramesOnce(self):
        mode = "passthrough" if self._passthroughMode() else "room"
        now = time.monotonic()
        if mode != self._profileMode:
            self._profileMode, self._profileModeAt = mode, now
            return
        if mode in self._profiledModes or now - self._profileModeAt < FRAME_PROFILE_AFTER_S or os.name != "nt":
            return
        self._profiledModes.add(mode)
        folder = os.path.join(tempfile.gettempdir(), "Slicer")
        path = os.path.join(folder, f"TractVR_frame_profile_{mode}_{datetime.now():%Y%m%d_%H%M%S}.txt")
        script = os.path.join(os.path.dirname(__file__), "TractVRV1Lib", "frame_sampler.py")
        python = os.path.join(os.path.dirname(sys.executable), "python-real.exe")
        if not os.path.exists(python):
            python = sys.executable
        label = self._sceneLabel()
        try:
            subprocess.Popen([python, script, str(os.getpid()), str(threading.get_native_id()), str(FRAME_PROFILE_SECONDS),
                              str(FRAME_PROFILE_INTERVAL_MS), path, label],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            print(f"[VR][perf] frame profile not started: {error}")
            return
        vrViewNode = slicer.modules.virtualreality.logic().GetVirtualRealityViewNode()
        rate = vrViewNode.GetDesiredUpdateRate() if vrViewNode is not None else None
        print(f"[VR][perf] sampling the main thread for {FRAME_PROFILE_SECONDS:.0f} s, {label}. "
              f"VR view desired update rate {rate}. Result in {path}")
        QTimer.singleShot(int((FRAME_PROFILE_SECONDS + 5.0) * 1000), lambda: self._logFrameProfile(path))

    def _logFrameProfile(self, path):
        try:
            with open(path) as profile:
                lines = profile.read().splitlines()
        except OSError:
            print(f"[VR][perf] frame profile missing: {path}")
            return
        for line in lines[:FRAME_PROFILE_LOG_LINES + 4]:
            if line.strip():
                print(f"[VR][perf][profile] {line.strip()}")

    def _teardownRoom(self):
        self._roomViewWidget = None
        self._tablePending = False
        self._recentrePending = False
        self._tableMode = False
        self.room.teardown()

    def onPassthroughToggled(self, checked):
        if not checked:
            self._setKeyboardMouseMode(False, "passthrough off")
        if not self.timeRunning or self._frameRenderWindow is None or not hasattr(slicer.modules, "virtualreality"):
            return
        self._teardownRoom()
        self._updateRoom(slicer.modules.virtualreality)
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _passthroughMode(self):
        return bool(self.ui and self.ui.passthroughCheckBox.checked)

    def _applyPassthrough(self, vr):
        vrLogic = vr.logic()
        viewNode = vrLogic.GetVirtualRealityViewNode() or vrLogic.GetDefaultVirtualRealityViewNode()
        vrModuleWidget = vr.widgetRepresentation()
        if (viewNode is None or not hasattr(viewNode, "SetPassthrough")
                or not hasattr(vrModuleWidget, "setPassthroughEnabled")):
            print("Passthrough is not available in this SlicerVirtualReality version")
            return
        if viewNode.GetPassthrough() and self._runningXRBackend(vr, viewNode) == viewNode.OpenXR:
            return
        _releaseLastError()
        if vrLogic.GetVirtualRealityConnected():
            vrLogic.SetVirtualRealityConnected(False)
        vrModuleWidget.setVirtualRealityXRBackend(viewNode.OpenXR)
        vrModuleWidget.setPassthroughEnabled(True)

    def _blockTwoHandGesture(self, priority):
        for eventId in GESTURE_EVENTS:
            tag = []
            tag.append(self.vrInteractor.AddObserver(
                eventId, lambda caller, event, tag=tag: caller.GetCommand(tag[0]).AbortFlagOn(), priority))
            self._buttonObserversIds.append(tag[0])
        print(f"[VR] Two-hand gesture blocked: {len(GESTURE_EVENTS)} events, so A+X never moves the view.")

    def _onSuppressPropGrab(self, caller, event):
        caller.GetCommand(self._propGrabSuppressTag).AbortFlagOn()

    def _isButtonPress(self, key, calldata):
        ed = vtk.vtkEventDataDevice3D.SafeDownCast(calldata) if calldata is not None else None
        if ed is not None:
            return ed.GetAction() == vtk.vtkEventDataAction.Press
        down = not self._leftButtonDown.get(key, False)
        self._leftButtonDown[key] = down
        return down

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onShrinkToolEvent(self, caller, event, calldata):
        pressed = self._isButtonPress("x", calldata)
        if self.menu.isOpen and self._browserOpen():
            if pressed:
                self._closeExplorer("explorer closed with X, nothing changed")
            return
        if pressed and self._aButtonDown:
            if not self._aChord:
                self._aChord = True
                self.undoCut()
        elif pressed:
            with self.profiler.timed("X/Y: resize tool"):
                self._resizeActiveTool(-TOOL_SIZE_STEP_MM)

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onGrowToolEvent(self, caller, event, calldata):
        pressed = self._isButtonPress("y", calldata)
        if pressed:
            with self.profiler.timed("X/Y: resize tool"):
                self._resizeActiveTool(TOOL_SIZE_STEP_MM)

    def _fiberWidth(self):
        return FIBER_WIDTH_PX * self._fiberFeatures["Thickness"]

    def _fadeOpacity(self):
        return self._fiberFeatures["Opacity"] * FIBER_FEATURE_PERCENT_STEP / 100.0

    def _fadeBrightness(self):
        return 1.0 - self._fiberFeatures["Darkness"] * FIBER_FEATURE_PERCENT_STEP / 100.0

    def _fiberFeatureLabel(self, name):
        if name == "Thickness":
            return f"{self._fiberWidth():g} px"
        return f"{self._fiberFeatures[name] * FIBER_FEATURE_PERCENT_STEP}%"

    def _stepFiberFeature(self, name, step, wrap=True):
        low, high = FIBER_FEATURE_RANGE[name]
        target = self._fiberFeatures[name] + step
        if wrap:
            target = low + (target - low) % (high - low + 1)
        elif not low <= target <= high:
            return
        self._fiberFeatures[name] = target
        if name == "Thickness":
            self._applyFiberWidth()
        elif name == "Opacity":
            for actor in self._fadeActors.values():
                actor.GetProperty().SetOpacity(self._fadeOpacity())
        else:
            self._applyFadeBrightness()
        self._updateMenuLabels()
        print(f"[VR][menu] Fiber {name.lower()}: {self._fiberFeatureLabel(name)}")

    def _featureLabel(self, name):
        if name == "Plane":
            return self.anatomy.plane or "Off"
        if name == "Wall":
            return self.room.wallOrder
        if name in FIBER_FEATURES:
            return self._fiberFeatureLabel(name)
        if name == "Colouring by":
            return self._colourScheme
        if name == "Fibers":
            return "On" if self._fibersShown else "Off"
        if name == "Tool":
            return self.activeTool.kind.capitalize() if self.activeTool is not None else "Off"
        if self.activeTool is None:
            return "no tool"
        if name == "Number":
            return "On" if self._toolNumberShown else "Off"
        if name == "Number size":
            return f"{self._toolNumberSizeMm} mm"
        if name == "Size":
            return f"{self.activeTool.size:g} mm"
        if name == "Selection type":
            return "positive" if self._keepMode else "negative"
        return f"{self._toolDistanceMm:.0f} mm"

    def _toggleFibersShown(self):
        self._fibersShown = not self._fibersShown
        if self.fbn is not None:
            self.fbn.GetLineDisplayNode().SetVisibility(self._fibersShown)
            self._configureFiberFilter()
        self._updateToolNumber()
        print(f"[VR][menu] Fibers {'on' if self._fibersShown else 'off'}")

    def _toggleToolNumber(self):
        self._toolNumberShown = not self._toolNumberShown
        self._updateToolNumber()
        print(f"[VR][menu] Tool number {'on' if self._toolNumberShown else 'off'}")

    def _updateToolNumber(self):
        renderer = self._vrRenderer
        shown = bool(self._toolNumberShown and self._fibersShown and self.activeTool is not None and renderer is not None)
        actor = self._toolNumberActor
        self._toolNumberWanted = shown
        if not shown:
            if actor is not None:
                actor.SetVisibility(False)
            return
        if actor is None:
            self._toolNumberText = vtk.vtkVectorText()
            center = vtk.vtkTransformPolyDataFilter()
            center.SetInputConnection(self._toolNumberText.GetOutputPort())
            self._toolNumberCentre = vtk.vtkTransform()
            center.SetTransform(self._toolNumberCentre)
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(center.GetOutputPort())
            text = vtk.vtkActor()
            text.SetMapper(mapper)
            text.GetProperty().SetAmbient(1.0)
            text.GetProperty().SetDiffuse(0.0)
            text.GetShaderProperty().AddFragmentShaderReplacement("//VTK::Depth::Impl", True, "gl_FragDepth = 0.0;", False)
            actor = vtk.vtkProp3DFollower()
            actor.SetProp3D(text)
            actor.PickableOff()
            self._toolNumberActor = actor
        if self._toolNumberRenderer is not renderer:
            if self._toolNumberRenderer is not None:
                self._toolNumberRenderer.RemoveViewProp(actor)
            renderer.AddViewProp(actor)
            self._toolNumberRenderer = renderer
        actor.SetCamera(renderer.GetActiveCamera())
        actor.GetProp3D().SetScale(self._toolNumberSizeMm)
        text = str(self._toolNumberCount)
        if self._toolNumberText.GetText() != text:
            self._toolNumberText.SetText(text)
            self._toolNumberText.Update()
            b = self._toolNumberText.GetOutput().GetBounds()
            self._toolNumberCentre.Identity()
            self._toolNumberCentre.Translate(-(b[0] + b[1]) / 2.0, -(b[2] + b[3]) / 2.0, 0.0)
        color = self._toolColor()
        actor.GetProp3D().GetProperty().SetColor(*[c + (1.0 - c) * TOOL_NUMBER_WHITEN for c in color])
        actor.SetPosition(self.activeTool.center())
        self._hideToolNumberBehindMenu()

    def _hideToolNumberBehindMenu(self):
        actor = self._toolNumberActor
        if actor is None or not self._toolNumberWanted:
            return
        covered = False
        camera = self._toolNumberRenderer.GetActiveCamera() if self._toolNumberRenderer is not None else None
        if self.menu.isOpen and camera is not None:
            size = self._toolNumberSizeMm
            margin = size * (TOOL_NUMBER_HALF_WIDTH_PER_CHAR * len(self._toolNumberText.GetText() or "") + 0.5)
            covered = self.menu.covers(camera.GetPosition(), actor.GetPosition(), margin)
        actor.SetVisibility(not covered)

    def _detachToolNumber(self):
        if self._toolNumberRenderer is not None and self._toolNumberActor is not None:
            self._toolNumberRenderer.RemoveViewProp(self._toolNumberActor)
        self._toolNumberRenderer = None

    def _stepMriFeature(self, name, step, wrap):
        if name == "Wall" and self._passthroughMode():
            return
        values = list(MRI_PLANE_VALUES) if name == "Plane" else list(WALL_ORDERS)
        index = values.index(self._featureLabel(name)) + step
        if not wrap and not 0 <= index < len(values):
            return
        value = values[index % len(values)]
        if name == "Plane":
            self.anatomy.setPlane(None if value == "Off" else value)
            print(f"[VR][menu] MRI {value} shown: {self.anatomy.sliceLabel()}")
        else:
            self.room.setWallOrder(value)
            print(f"[VR][menu] Wall order: {value}")
        self._showAnatomyChange()

    def _stepFeature(self, name, step, wrap):
        if name in MRI_FEATURES:
            self._stepMriFeature(name, step, wrap)
            return
        if name in FIBER_FEATURES:
            self._stepFiberFeature(name, step, wrap)
            return
        if self.activeTool is None:
            return
        if name == "Size":
            ladder = list(TOOL_SIZE_LADDER_MM)
            size = self.activeTool.size
            if step > 0:
                target = next((v for v in ladder if v > size), ladder[0] if wrap else None)
            else:
                target = next((v for v in reversed(ladder) if v < size), ladder[-1] if wrap else None)
            if target is None:
                return
            if self._setActiveToolSize(target):
                self._syncSizeSlider()
        elif name == "Number size":
            values = list(range(TOOL_NUMBER_SIZE_MIN_MM, TOOL_NUMBER_SIZE_MAX_MM + 1))
            index = values.index(self._toolNumberSizeMm) + step
            if not wrap and not 0 <= index < len(values):
                return
            self._toolNumberSizeMm = values[index % len(values)]
            self._updateToolNumber()
        else:
            values = list(range(TOOL_DISTANCE_MIN_MM, TOOL_DISTANCE_MAX_MM + 1, TOOL_DISTANCE_STEP_MM))
            nearest = min(values, key=lambda v: abs(v - self._toolDistanceMm))
            index = values.index(nearest) + step
            if not wrap and not 0 <= index < len(values):
                return
            self._toolDistanceMm = values[index % len(values)]
            self._followLeftController()
        self._updateMenuLabels()
        print(f"[VR][menu] Tool {name.lower()}: {self._featureLabel(name)}")

    def _applyFadeBrightness(self):
        if self._fadeLut is None:
            return
        base = self._fiberBundleLut()
        k = self._fadeBrightness()
        for i in range(self._fadeLut.GetNumberOfTableValues()):
            r, g, b, a = base.GetTableValue(i)
            self._fadeLut.SetTableValue(i, r * k, g * k, b * k, a)
        self._fadeLut.Modified()

    def _fiberBundleLut(self):
        return self.fbn.GetLineDisplayNode().GetColorNode().GetLookupTable()

    def _resetRayLineWidth(self, caller, event):
        caller.GetRenderWindow().GetState().vtkglLineWidth(1.0)

    def _applyFiberWidth(self):
        width = self._fiberWidth()
        if self.fbn is not None and self.fbn.GetLineDisplayNode() is not None:
            self.fbn.GetLineDisplayNode().SetLineWidth(width)
        for actor in self._fadeActors.values():
            actor.GetProperty().SetLineWidth(width)

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onLeftTriggerEvent(self, caller, event, calldata):
        pressed = self._isButtonPress("leftTrigger", calldata)
        if pressed:
            print("[VR][input] left trigger press")
        with self.profiler.timed("Triggers: step MRI slice"):
            self._holdSlice(-1, pressed)

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRightTriggerEvent(self, caller, event, calldata):
        caller.GetCommand(self._rightTriggerObserverTag).AbortFlagOn()
        pressed = self._isButtonPress("rightTrigger", calldata)
        if pressed:
            print("[VR][input] right trigger press")
        self._rightPinch = pressed
        if self._pinchZoomChanged():
            return
        if not pressed and self._rightPickHeld:
            self._rightPickHeld = False
            return
        if pressed and self.menu.isOpen and not self.keyboard.isOpen and self._menuPointPick():
            self._rightPickHeld = True
            return
        if self.keyboard.isOpen:
            if not pressed:
                self._holdSlice(1, False)
            return
        with self.profiler.timed("Triggers: step MRI slice"):
            self._holdSlice(1, pressed)

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRightPinchEvent(self, caller, event, calldata):
        caller.GetCommand(self._rightPinchObserverTag).AbortFlagOn()
        pressed = self._isButtonPress("rightPinch", calldata)
        print(f"[VR][input] right hand pinch {'press' if pressed else 'release'}")
        self._rightPinch = pressed
        if self._pinchZoomChanged():
            return
        if not pressed:
            held, self._rightPinchAt = self._rightPinchAt, None
            start, self._rightPinchStart = self._rightPinchStart, None
            dial, self._rightDial = self._rightDial, None
            if dial is not None and dial.active:
                print(f"[VR][anatomy] right hand circles ended: {dial.turn / 360.0:+.1f} turns, slice moved "
                      f"{dial.steps * SLICE_STEP_MM:+.0f} mm, now {self.anatomy.sliceLabel()}")
            elif start is not None:
                print(f"[VR][input] right hand pinch held {time.monotonic() - start:.2f} s, "
                      f"{'short' if held is not None else 'long'} under a {LONG_PINCH_S:.1f} s limit")
            if self._rightPickHeld:
                self._rightPickHeld = False
            elif held is not None:
                self._pickFiberNearHand()
            return
        if self.menu.isOpen and not self.keyboard.isOpen and self._menuPointPick():
            self._rightPickHeld = True
            return
        self._rightPinchAt = self._rightPinchStart = time.monotonic()
        self._rightDial = pinch_dial.CircleDial() if self.anatomy.plane is not None else None

    def _rightHandAxes(self):
        node = slicer.mrmlScene.GetFirstNodeByName(RIGHT_CONTROLLER_NODE_NAME)
        if node is None:
            return None
        hand = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(hand)
        return ([hand.GetElement(r, 3) for r in range(3)],
                _normalize([hand.GetElement(r, 1) for r in range(3)]),
                _normalize([-hand.GetElement(r, 2) for r in range(3)]))

    def _eyeWorld(self):
        node = self._headTransformNode
        if node is None:
            return None
        head = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(head)
        return [head.GetElement(r, 3) for r in range(3)]

    def _rightDialTick(self):
        dial = self._rightDial
        if dial is None:
            return
        axes, eye, viewer = self._rightHandAxes(), self._eyeWorld(), self._viewerOrigin()
        if axes is None or eye is None or viewer is None:
            return
        worldPerMm = viewer[1] / 1000.0
        wasActive = dial.active
        moved = dial.update([v / worldPerMm for v in axes[0]], [v / worldPerMm for v in eye])
        if dial.active and not wasActive:
            self._rightPinchAt = None
            print("[VR][anatomy] right hand circles: clockwise for forward, anticlockwise for back")
        if moved and self.anatomy.moveSlice(moved * SLICE_STEP_MM):
            self._showAnatomyChange()

    def _rightPinchTick(self):
        self._rightDialTick()
        at = self._rightPinchAt
        if at is not None and time.monotonic() - at >= LONG_PINCH_S:
            self._rightPinchAt = None
            self._rightDial = None
            print("[VR][input] long right hand pinch: recentre the bundle and free the tool")
            self._unpinTool("long right hand pinch")
            self._recenterFiberBundleInView()

    def _pickFiberNearHand(self):
        polyData = self._currentBundlePolyData()
        axes = self._rightHandAxes()
        viewer = self._viewerOrigin()
        eye = self._eyeWorld()
        if polyData is None or polyData.GetNumberOfLines() == 0 or axes is None or viewer is None or eye is None:
            print("[VR][fiber] short right pinch: no fiber bundle, hand or head pose to pick from.")
            return
        worldPerMm = viewer[1] / 1000.0
        samples = pinch_dial.line_samples(eye, axes[0], FIBER_PICK_REACH_MM * worldPerMm,
                                          FIBER_PICK_STEP_MM * worldPerMm)
        toWorld = self._bundleToWorld()
        fromWorld = None
        if toWorld is not None:
            fromWorld = vtk.vtkMatrix4x4()
            vtk.vtkMatrix4x4.Invert(toWorld, fromWorld)
        started = time.perf_counter()
        locator = self._fiberLocatorFor(polyData)
        best = None
        for reachWorld, point in samples:
            if fromWorld is not None:
                point = list(_transformPoint(fromWorld, point))
            closest = [0.0, 0.0, 0.0]
            cellId, subId, distance2 = vtk.reference(0), vtk.reference(0), vtk.reference(0.0)
            locator.FindClosestPoint(point, closest, cellId, subId, distance2)
            distanceMm = math.sqrt(float(distance2)) / worldPerMm
            if best is None or distanceMm < best[0] - 1e-6:
                best = (distanceMm, reachWorld / worldPerMm, closest, int(cellId))
            if distanceMm <= FIBER_PICK_MM:
                break
        searchMs = (time.perf_counter() - started) * 1000.0
        if best is None:
            print("[VR][fiber] short right pinch: the hand sits at the eyes, no line to search.")
            return
        distanceMm, reach, closest, cellId = best
        if distanceMm > FIBER_PICK_MM:
            print(f"[VR][fiber] short right pinch: nearest fiber {distanceMm:.1f} mm from the eye line "
                  f"at {reach:.0f} mm past the hand, over the {FIBER_PICK_MM:.0f} mm limit, the tool stays where it is ({searchMs:.0f} ms).")
            return
        self._pinToolOnFiber(closest)
        print(f"[VR][fiber] short right pinch: green {TOOL_MIN_SIZE_MM} mm sphere fixed on the first fiber {cellId} "
              f"on the eye line, {distanceMm:.1f} mm from it at {reach:.0f} mm past the hand ({searchMs:.0f} ms).")

    def _fiberLocatorFor(self, polyData):
        cached = self._fiberLocator
        if cached is not None and cached[0] is polyData and cached[1] == polyData.GetMTime():
            return cached[2]
        locator = vtk.vtkStaticCellLocator()
        locator.SetDataSet(polyData)
        locator.BuildLocator()
        self._fiberLocator = (polyData, polyData.GetMTime(), locator)
        return locator

    def _pinToolOnFiber(self, bundlePoint):
        if self._fiberPin is None:
            tool = self.activeTool
            sphere = self.tools.get("sphere")
            before = (tool.kind if tool is not None else None, self._keepMode,
                      sphere.size if sphere is not None else TOOL_START_SIZE_MM["sphere"])
        else:
            before = self._fiberPin["before"]
        self._fiberPin = {"point": tuple(bundlePoint), "before": before}
        self._createTool("sphere")
        if self.activeTool is None or self.activeTool.kind != "sphere":
            self._fiberPin = None
            return
        if not self._keepMode:
            self._toggleKeepMode()
        if not self._setActiveToolSize(TOOL_MIN_SIZE_MM):
            self._followLeftController()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _unpinTool(self, why):
        pin, self._fiberPin = self._fiberPin, None
        if pin is None:
            return False
        kind, keep, sphereSize = pin["before"]
        sphere = self.tools.get("sphere")
        if sphere is not None and sphereSize is not None and sphere.size != sphereSize:
            sphere.size = sphereSize
            sphere.applyGeometry()
        if kind is None:
            self._deactivateTool()
        else:
            self._createTool(kind)
        if keep != self._keepMode and self.activeTool is not None:
            self._toggleKeepMode()
        elif keep != self._keepMode:
            self._keepMode = keep
        self._followLeftController()
        self._refreshCut(force=True)
        print(f"[VR][tool] {why}: the fiber sphere is freed, the {kind or 'no'} tool is back.")
        if self.menu.isOpen:
            self._updateMenuLabels()
        return True

    def _voiceMenuRow(self, phrase):
        if not self.menu.isOpen:
            print(f"[VR][voice] {phrase}: open the menu first.")
            return
        for name, panel in reversed(self.menu.openPanels()):
            for item in panel.shownItems():
                heads = {_rowHead(panel.items[item])}
                if name == "main":
                    heads.add(_rowHead(self.menu.mainRows[item]))
                if phrase in heads:
                    self._menuPick(vr_menu.MenuPoint(name, item, False, True), "voice")
                    return
        print(f"[VR][voice] {phrase}: no such row on the menu panels shown now.")

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onMenuButtonEvent(self, caller, event, calldata):
        pressed = self._isButtonPress("menu", calldata)
        print(f"[VR][menu] menu button {'press' if pressed else 'release'}")
        if pressed:
            self._pinchChorded = False
        self._leftPinch = pressed
        self._pinchZoomChanged()
        if not pressed and not self._pinchChorded:
            self._toggleMenu()

    def _pinchZoomChanged(self):
        both = self._leftPinch and self._rightPinch
        if both and not self._pinchZooming:
            self._pinchZooming = True
            self._pinchChorded = True
            self._rightPinchAt = self._rightPinchStart = None
            self._rightDial = None
            self._holdSlice(1, False)
            self._stopSpin("both hands took the bundle")
            self._pinchVector = self._handVector()
            self._pinchSpan = _norm(self._pinchVector) if self._pinchVector else None
            self._pinchStartSpan = self._pinchSpan
            self._pinchTurnDeg = 0.0
            self._pinchMid = self._handMidPhysical()
            self._pinchMovedM = 0.0
            print("[VR][input] both pinches: hands apart zoom in, together zoom out, turning them turns the bundle, "
                  "moving them up, down or sideways moves it")
            return True
        if not both and self._pinchZooming:
            self._pinchZooming = False
            if self._pinchStartSpan and self._pinchSpan:
                perCm = (self._viewerOrigin() or (None, 1000.0))[1] / 100.0
                print(f"[VR][input] pinch zoom ended: hands {self._pinchStartSpan / perCm:.0f} cm then {self._pinchSpan / perCm:.0f} cm apart, "
                      f"bundle turned {self._pinchTurnDeg:.0f}°, moved {self._pinchMovedM * 100.0:.0f} cm")
            self._pinchSpan = None
            self._pinchVector = None
            self._pinchStartSpan = None
            self._pinchMid = None
            return True
        return both

    def _handVector(self):
        points = []
        for name in (LEFT_CONTROLLER_NODE_NAME, RIGHT_CONTROLLER_NODE_NAME):
            node = slicer.mrmlScene.GetFirstNodeByName(name)
            if node is None:
                return None
            m = vtk.vtkMatrix4x4()
            node.GetMatrixTransformToWorld(m)
            points.append([m.GetElement(r, 3) for r in range(3)])
        vector = [r - l for l, r in zip(*points)]
        return vector if _norm(vector) > 1e-6 else None

    def _turnBundleBetween(self, before, after):
        pivot = self._getFiberPivotWorld()
        if pivot is None:
            return
        a, b = _normalize(before), _normalize(after)
        axis = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
        sine = _norm(axis)
        angle = math.degrees(math.atan2(sine, sum(x * y for x, y in zip(a, b))))
        if sine < 1e-9 or angle < PINCH_TURN_MIN_DEG:
            return
        angle = min(angle, PINCH_TURN_MAX_DEG)
        turn = vtk.vtkTransform()
        turn.PostMultiply()
        turn.Translate(-pivot[0], -pivot[1], -pivot[2])
        turn.RotateWXYZ(angle, axis[0] / sine, axis[1] / sine, axis[2] / sine)
        turn.Translate(pivot[0], pivot[1], pivot[2])
        self._rotateBundle(turn.GetMatrix())
        self._pinchTurnDeg += angle

    def _pinchZoomTick(self):
        if not self._pinchZooming:
            return
        vector = self._handVector()
        if vector is None:
            return
        span = _norm(vector)
        last, lastVector = self._pinchSpan, self._pinchVector
        self._pinchSpan, self._pinchVector = span, vector
        if last is None or lastVector is None:
            self._pinchStartSpan = span
            return
        factor = max(1.0 / PINCH_ZOOM_MAX_STEP, min(PINCH_ZOOM_MAX_STEP, last / span))
        if abs(factor - 1.0) > 1e-4:
            self._zoom(factor, quiet=True)
        self._turnBundleBetween(lastVector, vector)
        if self._passthroughMode():
            self._moveBundleWithHands()

    def _physicalMatrices(self):
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if renderWindow is None:
            return None
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        worldToPhysical = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Invert(physicalToWorld, worldToPhysical)
        return renderWindow, physicalToWorld, worldToPhysical

    def _handMidPhysical(self):
        matrices = self._physicalMatrices()
        vector = self._handVector()
        node = slicer.mrmlScene.GetFirstNodeByName(LEFT_CONTROLLER_NODE_NAME)
        if matrices is None or vector is None or node is None:
            return None
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(m)
        mid = [m.GetElement(r, 3) + vector[r] / 2.0 for r in range(3)]
        return list(_transformPoint(matrices[2], mid))

    def _moveBundleWithHands(self):
        mid, last = self._handMidPhysical(), self._pinchMid
        self._pinchMid = mid
        head = self._headTransformNode
        matrices = self._physicalMatrices()
        if mid is None or last is None or head is None or matrices is None:
            return
        renderWindow, physicalToWorld, worldToPhysical = matrices
        delta = [m - l for m, l in zip(mid, last)]
        up = _normalize(renderWindow.GetPhysicalViewUp())
        h = vtk.vtkMatrix4x4()
        head.GetMatrixTransformToWorld(h)
        forward = [sum(worldToPhysical.GetElement(r, c) * -h.GetElement(c, 2) for c in range(3)) for r in range(3)]
        rise = sum(f * u for f, u in zip(forward, up))
        forward = _normalize([f - rise * u for f, u in zip(forward, up)])
        depth = sum(d * f for d, f in zip(delta, forward))
        delta = [d - depth * f for d, f in zip(delta, forward)]
        size = _norm(delta)
        if size < 1e-5:
            return
        if size > PINCH_MOVE_MAX_M:
            delta = [d * PINCH_MOVE_MAX_M / size for d in delta]
            size = PINCH_MOVE_MAX_M
        shift = [sum(physicalToWorld.GetElement(r, c) * delta[c] for c in range(3)) for r in range(3)]
        move = vtk.vtkTransform()
        move.Translate(*shift)
        self._rotateBundle(move.GetMatrix())
        self._pinchMovedM += size

    def _menuPointTick(self):
        node = slicer.mrmlScene.GetFirstNodeByName(RIGHT_CONTROLLER_NODE_NAME)
        if self.keyboard.isOpen or node is None:
            self.menu.hideRay()
            self._menuPoint = None
            self._menuTabCross.reset()
            return
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(m)
        point = self.menu.point([m.GetElement(r, 3) for r in range(3)], [-m.GetElement(r, 2) for r in range(3)],
                                _norm([m.GetElement(r, 0) for r in range(3)]))
        self._menuPoint = point
        back = vr_menu.backTarget(point, self.menu.activeName, self.menu.highlights())
        if back is not None:
            self._menuPointBack(*back)
            return
        active = self.menu.active
        row = "value" if self._menuValueOpen() else active.highlight
        side, grow, blocked = self._menuTabCross.update(self.menu.activeName, self.menu.activeHit, active.width / 2.0,
                                                        active.height / 2.0, row, time.monotonic())
        active.leftTab.setScale(grow[0])
        active.rightTab.setScale(grow[1])
        if blocked is not None:
            self._menuTabBlocked(*blocked)
        if side is not None:
            self._menuTabFire(side)
            return
        if point is None or point.item is None or point.panel != self.menu.activeName or self._menuValueOpen():
            self._menuHoverItem = None
            self._menuScrollAt = None
            return
        active = self.menu.active
        if point.item != self._menuHoverItem:
            self._menuHoverItem = point.item
            self._menuScrollAt = time.monotonic() + MENU_POINT_SCROLL_S
            if point.item != active.highlight:
                self._menuStickUpDown(point.item - active.highlight, wrap=False)
            return
        edge = active.scrollEdge(point.item)
        if edge and self._menuScrollAt is not None and time.monotonic() >= self._menuScrollAt:
            self._menuScrollAt = time.monotonic() + MENU_POINT_SCROLL_S
            self._menuStickUpDown(edge, wrap=False)
            self._menuHoverItem = self.menu.active.highlight

    def _menuPointBack(self, panel, item):
        if self._browserOpen():
            self._closeBrowser()
        if panel == "main":
            name = self.menu.subName
            self.menu.closeSub()
            print(f"[VR][menu] pointer on another main menu row: {name} submenu closed")
        else:
            self.menu.closeDetail()
            print(f"[VR][menu] pointer on another {self.menu.subName} row: its panel closed")
        active = self.menu.active
        if item != active.highlight:
            self.menu.move(item - active.highlight)
        self._menuHoverItem = item
        self._menuScrollAt = None

    def _menuTabBlocked(self, side, rested):
        active = self.menu.active
        tab = active.leftTab if side == "left" else active.rightTab
        if not tab.visible():
            return
        row = active.items[active.highlight] if 0 <= active.highlight < len(active.items) else ""
        print(f"[VR][menu] ray left the {self.menu.activeName} panel on the {side} at {row.strip()!r} after "
              f"{rested:.2f} s, under {vr_menu.MENU_TAB_REST_S:.1f} s: nothing fired")

    def _menuTabFire(self, side):
        active = self.menu.active
        tab = active.leftTab if side == "left" else active.rightTab
        if not tab.visible():
            return
        row = active.items[active.highlight] if 0 <= active.highlight < len(active.items) else ""
        print(f"[VR][menu] ray left the {self.menu.activeName} panel on the {side} at {row.strip()!r}")
        self._menuHoverItem = None
        self._menuScrollAt = None
        if side == "left":
            self._menuStickLeft()
        else:
            self._menuStickRight()

    def _menuValueOpen(self):
        return self.menu.detailOpen and not self._browserOpen() and not self._colourListOpen()

    def _menuPointPick(self):
        point = self._menuPoint
        if point is None:
            return False
        self._menuPick(point, "hand")
        return True

    def _menuPick(self, point, by):
        if point.panel == self.menu.activeName and point.back:
            print(f"[VR][menu] {by} pick: back on the {point.panel} panel")
            self._menuStickLeft()
            return
        if point.item is None:
            return
        if point.panel != self.menu.activeName:
            if self._browserOpen():
                self._closeBrowser()
            if point.panel == "main":
                self.menu.closeSub()
            else:
                self.menu.closeDetail()
        active = self.menu.active
        if point.item != active.highlight:
            self.menu.move(point.item - active.highlight)
        self._menuHoverItem = point.item
        print(f"[VR][menu] {by} pick: {point.panel} row {point.item}")
        if self._menuValueOpen():
            self._menuStickUpDown(-1 if point.upper else 1)
        else:
            self._menuStickRight()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def loadAnatomy(self, folder):
        started = time.perf_counter()
        error = self.anatomy.load(folder, self._saveBundleNode())
        if error:
            print(f"[VR][anatomy] {error}")
            return error
        self._subjectFolder = folder
        for message in self.anatomy.surfaceMessages:
            print(f"[VR][anatomy] {message}")
        print(f"[VR][anatomy] T1, {len(self.anatomy.structures)} aseg structures and "
              f"{len(self.anatomy.surfaceNodes)} FreeSurfer surfaces loaded from {folder} "
              f"in {time.perf_counter() - started:.1f} s, centred on the fiber bundle.")
        self._showAnatomyChange()
        return None

    def setSaveFolders(self, folders):
        self.saveFolders = [str(f) for f in folders]
        self._saveFolderIndex = 0
        self._saveStatus = None

    def _toggleMenu(self):
        if self.menu.isOpen:
            self._closeMenu()
            print("[VR][menu] closed")
            return
        if self._vrRenderer is None:
            print("[VR][menu] no VR view to show the menu in.")
            return
        self._leftStickX = self._leftStickY = 0.0
        self.menu.main.setHighlight(0)
        self._menuStickLatched = False
        self._menuRepeat = None
        self._sliceHeld = 0
        self._sliceRepeatAt = None
        self._updateMenuLabels()
        self._placeMenu()
        self._menuOrigin = self._viewerOrigin()
        self.menu.open(self._vrRenderer)
        print("[VR][menu] opened")

    def _closeMenu(self):
        self.keyboard.close()
        self._closeBrowser()
        self.menu.close()
        self._lastRotationTickTime = None

    def _showAnatomyChange(self):
        self._updateMenuLabels()
        with self.profiler.timed("Wall MRI views: refresh"):
            self.room.refreshWall(self.anatomy)

    def stopHeadsetSession(self):
        if not hasattr(slicer.modules, "virtualreality"):
            return
        print("[VR][menu] Stop session: closing the headset session. Slicer keeps running on the PC. Start VR reopens it.")
        self._teardownVRSensors()
        vrLogic = slicer.modules.virtualreality.logic()
        vrLogic.SetVirtualRealityActive(False)
        vrLogic.SetVirtualRealityConnected(False)

    def _updateMenuLabels(self):
        a = self.anatomy
        if not a.loaded():
            mri = "no anatomy"
            structures = "no anatomy"
            surfaces = "no anatomy"
        else:
            surfaces = a.surfaceStatus or a.surfaceMode.lower()
            mri = "off" if a.plane is None else a.sliceLabel()
            structures = a.structureMode.lower()
        passthrough = self._passthroughMode()
        kmAvailable = passthrough and not self.sources.anyRemotes()
        mainLabels = {
            "MRI": f"   MRI: {mri}",
            "Structures": f"   Structures: {structures}",
            "Surfaces": f"   Surfaces: {surfaces}",
            "Tool features": "   Tool features",
            "Fiber features": "   Fiber features",
            "Passthrough": f"   Passthrough: {'on' if passthrough else 'off'}",
            "Input mode": f"   Keyboard+Mouse: {'on' if self._kmMode else 'off'}",
            MENU_KEYS_ROW: f"   {MENU_KEYS_ROW}",
            "Load": "   Load",
            "Save fiber bundle": "   Save fiber bundle",
            "Voice commands": f"   Voice commands: {'on' if self.voice is not None else 'off'}",
            "Hints": f"   Hints: {'on' if self._hintsOn else 'off'}",
            "Stop session": "   Stop session: confirm" if self._voiceSequence.stopArmed(time.monotonic()) else "   Stop session",
        }
        rows = self._mainRows()
        self.menu.mainRows = rows
        self.menu.main.setLabels("Menu", [mainLabels[row] for row in rows],
                                 [MENU_TEXT if kmAvailable or row != "Input mode" else MENU_TEXT_OFF
                                  for row in rows])
        mainTabs = {
            "MRI": MENU_TAB_OPENS,
            "Passthrough": MENU_TAB_CHANGES if passthrough else MENU_TAB_OFF,
            "Input mode": (MENU_TAB_CHANGES if self._kmMode else MENU_TAB_OFF) if kmAvailable else None,
            MENU_KEYS_ROW: MENU_TAB_OPENS,
            "Structures": MENU_TAB_OPENS,
            "Surfaces": MENU_TAB_OPENS if self._surfacesAvailable() else None,
            "Load": MENU_TAB_OPENS,
            "Save fiber bundle": MENU_TAB_OPENS,
            "Tool features": MENU_TAB_OPENS,
            "Fiber features": MENU_TAB_OPENS,
            "Voice commands": MENU_TAB_OPENS,
            "Hints": MENU_TAB_CHANGES if self._hintsOn else MENU_TAB_OFF,
            "Stop session": MENU_TAB_OFF,
        }
        subTabs = []
        detailTabs = None
        if self.menu.subName == "Structures":
            shown = a.shownLabels()
            modeColor = {"None": MENU_TAB_OFF, "Some": MENU_TAB_FEW, "All": MENU_TAB_CHANGES}[a.structureMode]
            names = {label: name for label, name, _ in a.structures}
            order = self._structureOrder
            self.menu.sub.setLabels(
                "Structures",
                [f"   Mode: {a.structureMode}"] + [f"   {names[label]}" for label in order],
                [MENU_TEXT] + [MENU_TEXT if label in shown else MENU_TEXT_OFF for label in order],
                bandItem=0, pinned=1)
            subTabs = [modeColor] + [MENU_TAB_CHANGES if label in shown else MENU_TAB_OFF for label in order]
        elif self.menu.subName == "Surfaces":
            shown = a.shownSurfaces()
            rows = a.surfaces()
            modeColor = {"None": MENU_TAB_OFF, "Some": MENU_TAB_FEW, "All": MENU_TAB_CHANGES}[a.surfaceMode]
            self.menu.sub.setLabels(
                "Surfaces",
                [f"   Mode: {a.surfaceMode}"] + [f"   {name}" for _, name in rows],
                [MENU_TEXT] + [MENU_TEXT if key in shown else MENU_TEXT_OFF for key, _ in rows],
                bandItem=0, pinned=1)
            subTabs = [modeColor] + [MENU_TAB_CHANGES if key in shown else MENU_TAB_OFF for key, _ in rows]
        elif self.menu.subName == "Save fiber bundle":
            folder = self._saveFolder()
            self.menu.sub.setLabels("Save fiber bundle", [
                f"   Folder: {file_browser._name(folder) if folder else 'not set'}",
                f"   Name: {self._saveName or 'no fiber bundle'}",
                f"   {self._saveStatus or 'Save'}",
            ])
            subTabs = [MENU_TAB_OPENS, MENU_TAB_OPENS, MENU_TAB_CHANGES]
        elif self.menu.subName == "Load":
            bundle = self._saveBundleNode()
            subject = file_browser._name(self._subjectFolder) if self._subjectFolder else (
                "loaded" if a.loaded() else "none")
            self.menu.sub.setLabels("Load", [
                f"   Fiber bundle: {self._loadStatus.get('bundle') or (bundle.GetName() if bundle else 'none')}",
                f"   Subject folder: {self._loadStatus.get('subject') or subject}",
            ])
            subTabs = [MENU_TAB_OPENS, MENU_TAB_OPENS]
        elif self.menu.subName == "Voice commands":
            on = self.voice is not None
            kmMode = self._kmMode
            recap = voice_commands.recapRows()
            self.menu.sub.setLabels(
                "Voice commands",
                [f"   Voice: {'on' if on else 'off'}"] + [f"   {row}" for row in recap],
                [MENU_TEXT] + [MENU_TEXT if on else MENU_TEXT_OFF] * len(recap),
                bandItem=0, pinned=1,
                footer=("Say a command. Space switches voice off." if kmMode else "Say a command. This row switches voice off.") if on
                else ("Space switches voice on." if kmMode else "Right A switches voice on."))
            subTabs = [MENU_TAB_CHANGES if on else MENU_TAB_OFF] + [None] * len(recap)
        elif self.menu.subName == MENU_KEYS_ROW:
            self.menu.sub.setLabels(MENU_KEYS_ROW, [f"   {text}" for text, _ in km.KEY_ROWS],
                                    [MENU_TITLE_TEXT if header else MENU_TEXT for _, header in km.KEY_ROWS])
            subTabs = [None] * len(km.KEY_ROWS)
        if self._browserOpen():
            title, items, colors, detailTabs, footer = self._browserView()
            self.menu.detail.setLabels(title, items, colors, footer=footer)
        elif self.menu.subName in MENU_FEATURE_ROWS:
            names = MENU_FEATURE_ROWS[self.menu.subName]
            noTool = self.menu.subName == "Tool features" and self.activeTool is None
            off = [name == "Wall" and passthrough or noTool and name != "Tool"
                   or (name in FIBER_FEATURES or name == "Colouring by") and not self._fibersShown
                   or name == "Number size" and not self._toolNumberShown for name in names]
            self.menu.sub.setLabels(self.menu.subName, [f"   {name}: {self._featureLabel(name)}" for name in names],
                                    [MENU_TEXT_OFF if o else MENU_TEXT for o in off])
            subTabs = [None if o else MENU_TAB_OPENS for o in off]
            if self.menu.subName == "MRI":
                subTabs = [MENU_TAB_OFF if a.plane is None else MENU_TAB_FEW, None if passthrough else MENU_TAB_FEW]
            if "Tool" in names:
                subTabs[0] = MENU_TAB_OFF if noTool else MENU_TAB_FEW
            if "Fibers" in names:
                subTabs[0] = MENU_TAB_CHANGES if self._fibersShown else MENU_TAB_OFF
            if "Number" in names and not noTool:
                subTabs[names.index("Number")] = MENU_TAB_CHANGES if self._toolNumberShown else MENU_TAB_OFF
            if "Selection type" in names and not noTool:
                subTabs[names.index("Selection type")] = MENU_TAB_CHANGES if self._keepMode else MENU_TAB_OFF
            if self.menu.detailOpen:
                name = names[self.menu.sub.highlight]
                if name == "Colouring by":
                    items, colors, detailTabs, footer = self._colourList()
                    self.menu.detail.setLabels(name, items, colors, footer=footer)
                else:
                    self.menu.detail.setLabels(name, [f"   {self._featureLabel(name)}"])
                    self.menu.detail.setArrows()
        self.menu.setRightTabs(mainTabs, subTabs, detailTabs)

    def _openSubmenu(self, name):
        if name in ("MRI", "Structures", "Surfaces") and not self.anatomy.loaded():
            print("[VR][menu] no anatomy loaded. Use Load anatomy in the module panel.")
            return
        if name == "Surfaces" and not self._surfacesAvailable():
            print(f"[VR][menu] Surfaces: {self.anatomy.surfaceStatus}. See the anatomy load lines in the log.")
            return
        highlight = 0
        if name == "Structures":
            shown = self.anatomy.shownLabels()
            labels = [label for label, _, _ in self.anatomy.structures]
            self._structureOrder = [l for l in labels if l in shown] + [l for l in labels if l not in shown]
        if name == "Save fiber bundle":
            self._saveStatus = None
            self._saveName = self._nextSaveName()
        if name == "Load":
            self._loadStatus = {}
        self.menu.openSub(name, highlight)
        self._updateMenuLabels()
        print(f"[VR][menu] {name} submenu opened")

    def _menuStickLeft(self):
        if self.keyboard.isOpen:
            self._closeKeyboard("cancelled")
            return
        if self._browserOpen():
            self._browserLeft()
            return
        if self.menu.detailOpen:
            self.menu.closeDetail()
            return
        if self.menu.subOpen:
            name = self.menu.subName
            self.menu.closeSub()
            print(f"[VR][menu] {name} submenu closed")
            return
        self._toggleMenu()

    def _menuStickUpDown(self, step, wrap=True):
        if self.keyboard.isOpen:
            return
        if self._browserOpen():
            if self.menu.move(step, wrap) and self._loadConfirm is not None:
                self._loadConfirm = None
                self._updateMenuLabels()
            return
        if self.menu.detailOpen and self._colourListOpen():
            if self.menu.move(step, wrap):
                self._updateMenuLabels()
            return
        if self.menu.detailOpen:
            self._stepFeature(MENU_FEATURE_ROWS[self.menu.subName][self.menu.sub.highlight], -step, wrap)
            return
        self.menu.move(step, wrap)

    def _menuStickRight(self):
        if self.keyboard.isOpen:
            return
        if self._browserOpen():
            self._browserRight(self.menu.detail.highlight)
            return
        if self.menu.detailOpen and self._colourListOpen():
            self._colourListRight(self.menu.detail.highlight)
            return
        if self.menu.detailOpen:
            self._toggleMenu()
            return
        if self.menu.subName in MENU_FEATURE_ROWS:
            name = MENU_FEATURE_ROWS[self.menu.subName][self.menu.sub.highlight]
            if name == "Tool":
                self._cycleTool()
            elif name == "Fibers":
                self._toggleFibersShown()
            elif self.menu.subName == "Tool features" and self.activeTool is None:
                print("[VR][menu] no tool shown. The Tool row or the left grip cycles cube, sphere and no tool.")
            elif (name in FIBER_FEATURES or name == "Colouring by") and not self._fibersShown:
                print("[VR][menu] fibers are off. Switch the Fibers row on to change their look.")
            elif name == "Number":
                self._toggleToolNumber()
            elif name == "Number size" and not self._toolNumberShown:
                print("[VR][menu] Number is off. Switch the Number row on to change its size.")
            elif name == "Wall" and self._passthroughMode():
                print("[VR][menu] Wall: passthrough has no wall. Switch to the virtual room to change the wall order.")
            elif name in MRI_FEATURES:
                self._stepMriFeature(name, 1, True)
            elif name == "Selection type":
                self._toggleKeepMode()
            elif name == "Colouring by":
                items, colors, tabs, footer = self._colourList()
                self.menu.openDetail(name, items, colors, fiber_colouring.SCHEMES.index(self._colourScheme), tabs, footer)
                self._updateMenuLabels()
                print(f"[VR][menu] Colouring by list opened, {self._colourScheme} active")
                return
            else:
                self.menu.openDetail(name, [f"   {self._featureLabel(name)}"])
                print(f"[VR][menu] {name} panel opened")
            self._updateMenuLabels()
            return
        if self.menu.subName == "Structures":
            self._structuresRight(self.menu.sub.highlight)
            return
        if self.menu.subName == "Surfaces":
            self._surfacesRight(self.menu.sub.highlight)
            return
        if self.menu.subName == "Save fiber bundle":
            self._saveRight(self.menu.sub.highlight)
            return
        if self.menu.subName == "Load":
            self._openBrowser(("bundle", "subject")[self.menu.sub.highlight])
            return
        if self.menu.subName == "Voice commands":
            if self.menu.sub.highlight == 0:
                QTimer.singleShot(0, lambda: self._toggleVoice("Menu"))
            return
        if self.menu.subName == MENU_KEYS_ROW:
            return
        row = self.menu.mainRows[self.menu.main.highlight]
        if row == "Passthrough":
            QTimer.singleShot(0, lambda: self._togglePassthrough("Menu"))
        elif row == "Hints":
            self._toggleHints("Menu")
        elif row == "Input mode":
            self._kmWanted = not self._kmMode
            self._setKeyboardMouseMode(self._kmWanted, "Menu")
        elif row == "Stop session":
            now = time.monotonic()
            if self._voiceSequence.stopArmed(now):
                self._voiceSequence.disarmStop()
                QTimer.singleShot(0, self.stopHeadsetSession)
            else:
                self._voiceSequence.armStop(now)
                self._armStopRelabel()
                self._updateMenuLabels()
        else:
            self._openSubmenu(row)

    def _colourListOpen(self):
        return (self.menu.subName == "Fiber features"
                and MENU_FEATURE_ROWS["Fiber features"][self.menu.sub.highlight] == "Colouring by")

    def _colourList(self):
        active = self._colourScheme
        stale = self._colourStale()
        schemes = fiber_colouring.SCHEMES
        items = [f"   {scheme}" for scheme in schemes]
        colors = [MENU_TEXT if scheme == active else MENU_TEXT_OFF for scheme in schemes]
        tabs = [(MENU_TAB_OFF if stale else None) if scheme == active else MENU_TAB_OFF for scheme in schemes]
        highlight = self.menu.detail.highlight if self.menu.detailOpen else schemes.index(active)
        return items, colors, tabs, fiber_colouring.HINTS[schemes[highlight % len(schemes)]]

    def _colourListRight(self, row):
        scheme = fiber_colouring.SCHEMES[row]
        if scheme == self._colourScheme and not self._colourStale():
            print(f"[VR][menu] Colouring by: {scheme} is already active and fits the fibers.")
            return
        self.setColourScheme(scheme)
        self._updateMenuLabels()

    def _currentBundlePolyData(self):
        if self.fbn is None:
            return None
        return self._cutCurrent if self._cutCurrent is not None else self.fbn.GetPolyData()

    def _colourStale(self):
        if self._colourScheme == "Direction":
            return False
        polyData = self._currentBundlePolyData()
        return polyData is None or polyData.GetFieldData().GetArray(COLOUR_HERE_FIELD) is None

    def _ensureBundle(self):
        if self.fbn is None:
            fiberBundle = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLFiberBundleNode")
            if fiberBundle is None:
                return False
            self._ensureFiberFilter(fiberBundle)
        return True

    def setColourScheme(self, scheme):
        if self.fbn is None:
            self._colourScheme = scheme
            if not self._ensureBundle():
                print(f"[VR][colour] {scheme} chosen. It colours the next fiber bundle loaded.")
            return
        started = time.perf_counter()
        polyData = self._cutCurrent
        if polyData is None:
            polyData = vtk.vtkPolyData()
            polyData.DeepCopy(self.fbn.GetPolyData())
        fields = polyData.GetFieldData()
        for name in (COLOUR_TABLE_FIELD, COLOUR_SCHEME_FIELD, COLOUR_HERE_FIELD):
            fields.RemoveArray(name)
        if scheme != "Direction":
            _, table = fiber_colouring.colourPolyData(scheme, polyData)
            tableArray = numpy_to_vtk(np.asarray(table, float), deep=1)
            tableArray.SetName(COLOUR_TABLE_FIELD)
            fields.AddArray(tableArray)
            here = vtk.vtkIntArray()
            here.SetName(COLOUR_HERE_FIELD)
            here.InsertNextValue(1)
            fields.AddArray(here)
        name = vtk.vtkStringArray()
        name.SetName(COLOUR_SCHEME_FIELD)
        name.InsertNextValue(scheme)
        fields.AddArray(name)
        self._showBundlePolyData(polyData)
        self._refreshCut(force=True)
        elapsed = (time.perf_counter() - started) * 1000.0
        self.profiler.add("Colouring by", elapsed)
        print(f"[VR][colour] Colouring by {scheme}: {polyData.GetNumberOfLines()} fibers in {elapsed:.0f} ms")

    def _rememberDirectionDisplay(self):
        line = self.fbn.GetLineDisplayNode()
        self._directionDisplay = (line.GetColorMode(), line.GetColorNodeID(), line.GetScalarRangeFlag(),
                                  line.GetScalarRange(), line.GetActiveScalarName())

    def _showColours(self, polyData):
        line = self.fbn.GetLineDisplayNode() if self.fbn is not None else None
        if line is None:
            return
        fields = polyData.GetFieldData()
        schemeArray = fields.GetAbstractArray(COLOUR_SCHEME_FIELD)
        table = fields.GetArray(COLOUR_TABLE_FIELD)
        scheme = schemeArray.GetValue(0) if schemeArray is not None else "Direction"
        hasValues = polyData.GetPointData().GetArray(fiber_colouring.ARRAY_NAME) is not None
        if scheme != "Direction" and (table is None or not hasValues):
            scheme = "Direction"
        self._colourScheme = scheme
        if scheme == "Direction":
            if self._directionDisplay is not None:
                mode, colorNodeID, rangeFlag, scalarRange, activeName = self._directionDisplay
                line.SetActiveScalarName(activeName)
                line.SetAndObserveColorNodeID(colorNodeID)
                line.SetScalarRangeFlag(rangeFlag)
                line.SetScalarRange(*scalarRange)
                line.SetColorMode(mode)
            self._syncFadeColours(None)
            return
        rgb = vtk_to_numpy(table)
        node = self._colourNode
        if node is None or not slicer.mrmlScene.IsNodePresent(node):
            node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLColorTableNode", COLOUR_NODE_NAME)
            node.SetTypeToUser()
            node.SetHideFromEditors(True)
            node.SetSaveWithScene(False)
            self._colourNode = node
        node.SetNumberOfColors(len(rgb))
        for i, (r, g, b) in enumerate(rgb):
            node.SetColor(i, float(r), float(g), float(b), 1.0)
        scalarRange = (-0.5, len(rgb) - 0.5)
        node.GetLookupTable().SetTableRange(*scalarRange)
        line.SetAndObserveColorNodeID(node.GetID())
        line.SetActiveScalarName(fiber_colouring.ARRAY_NAME)
        line.SetScalarRangeFlag(slicer.vtkMRMLDisplayNode.UseManualScalarRange)
        line.SetScalarRange(*scalarRange)
        line.SetColorModeToScalarData()
        self._syncFadeColours(scalarRange)

    def _syncFadeColours(self, scalarRange):
        if self._fadeNode is None or self._fadeLut is None:
            return
        line = self.fbn.GetLineDisplayNode()
        fadeLine = self._fadeNode.GetLineDisplayNode()
        fadeLine.SetActiveScalarName(line.GetActiveScalarName())
        fadeLine.SetColorMode(line.GetColorMode())
        self._fadeLut.DeepCopy(self._fiberBundleLut())
        if scalarRange is not None:
            self._fadeLut.SetTableRange(*scalarRange)
        self._applyFadeBrightness()
        for actor in self._fadeActors.values():
            actor.GetMapper().SetScalarRange(self._fadeLut.GetRange())

    def _structuresRight(self, row):
        a = self.anatomy
        if row == 0:
            a.cycleStructureMode()
            if a.structureMode == "Some":
                shown = a.shownLabels()
                order = self._structureOrder
                self._structureOrder = [l for l in order if l in shown] + [l for l in order if l not in shown]
            print(f"[VR][menu] Structures: {a.structureMode}, {len(a.shownLabels())} surfaces")
        else:
            label = self._structureOrder[row - 1]
            name = next(n for l, n, _ in a.structures if l == label)
            fromNone = a.structureMode == "None"
            a.toggleStructure(label)
            if fromNone:
                self._structureOrder = [label] + [l for l in self._structureOrder if l != label]
                self.menu.sub.setHighlight(1)
            print(f"[VR][menu] {name} {'on' if label in a.shownLabels() else 'off'}")
        self._showAnatomyChange()

    def _surfacesAvailable(self):
        return self.anatomy.loaded() and self.anatomy.surfaceStatus is None

    def _surfacesRight(self, row):
        a = self.anatomy
        if row == 0:
            a.cycleSurfaceMode()
            print(f"[VR][menu] Surfaces: {a.surfaceMode}, {len(a.shownSurfaces())} shown")
        else:
            key, name = a.surfaces()[row - 1]
            a.toggleSurface(key)
            print(f"[VR][menu] {name} {'on' if key in a.shownSurfaces() else 'off'}")
        self._showAnatomyChange()

    def _saveRight(self, row):
        if row == 0:
            self._openBrowser("save")
        elif row == 1:
            self._openKeyboard()
        elif row == 2:
            QTimer.singleShot(0, self.saveFiberBundleToFile)

    def _saveFolder(self):
        if self._saveFolderChosen:
            return self._saveFolderChosen
        if not self.saveFolders:
            return None
        return self.saveFolders[self._saveFolderIndex % len(self.saveFolders)]

    def setSaveFolder(self, folder):
        self._saveFolderChosen = folder
        self._rememberFolder("save", folder)
        self._saveStatus = None
        self._saveName = self._nextSaveName()
        print(f"[VR][menu] save folder: {folder}")

    def _browserOpen(self):
        return self._browser is not None and self.menu.detailOpen

    def _closeBrowser(self):
        self._browser = None
        self._loadConfirm = None
        self._loading = None

    def _rememberFolder(self, mode, folder):
        if folder:
            qt.QSettings().setValue(LAST_FOLDER_SETTING + mode, folder)

    def _startFolder(self, mode):
        last = qt.QSettings().value(LAST_FOLDER_SETTING + mode)
        if last:
            return str(last)
        if mode == "save":
            return self._saveFolder()
        if mode == "subject" and self._subjectFolder:
            return os.path.dirname(self._subjectFolder.rstrip("\\/"))
        node = self._saveBundleNode()
        storage = node.GetStorageNode() if node is not None else None
        if storage is not None and storage.GetFileName():
            return os.path.dirname(storage.GetFileName())
        return None

    def _openBrowser(self, mode, highlight=None):
        if self._browser is None or self._browser.mode != mode:
            started = time.perf_counter()
            self._browser = file_browser.FileBrowser(
                mode, file_browser.fixedDrives(), os.path.expanduser("~"), self._startFolder(mode),
                self.saveFolders if mode == "save" else ())
            print(f"[VR][files] {mode} explorer opened at '{self._browser.folder or 'This PC'}' in "
                  f"{(time.perf_counter() - started) * 1000.0:.0f} ms")
        self._loadConfirm = None
        if highlight is None:
            highlight = self._browser.pinnedCount() if mode == "save" and self._browser.folder else 0
        title, items, colors, tabs, footer = self._browserView()
        atRoot = self._browser.folder == file_browser.ROOT
        self.menu.openDetail(title, items, colors, highlight, tabs, footer,
                             explorerWord=EXPLORER_PICK_WORDS[mode], leftTab=None if atRoot else MENU_TAB_OPENS)
        self._updateMenuLabels()

    def _browserView(self):
        b = self._browser
        items, colors, tabs = [], [], []
        for entry in b.entries:
            label = entry.label
            if entry.path == self._loadConfirm:
                label = "Unsaved cuts, push again to load"
            elif entry.path == self._loading:
                label = "Loading subject..."
            if len(label) > EXPLORER_NAME_CHARS:
                label = label[:EXPLORER_NAME_CHARS - 3] + "..."
            items.append(f"   {label}")
            colors.append(MENU_TEXT)
            tabs.append(MENU_TAB_OPENS if entry.kind == "folder" else MENU_TAB_CHANGES)
        if not items:
            items, colors, tabs = [f"   {b.error or 'Nothing to show here'}"], [MENU_TEXT_OFF], [None]
        footer = "Right: open \u00b7 Left: up"
        title = f"{EXPLORER_TITLES[b.mode]}: {b.title()}"
        if self._loading == b.folder:
            title = "Loading subject..."
        if len(title) > EXPLORER_TITLE_CHARS:
            title = title[:EXPLORER_TITLE_CHARS - 3] + "..."
        return title, items, colors, tabs, footer

    def _browserLeft(self):
        b = self._browser
        previous = b.folder
        if not b.up():
            return
        rows = [e.path for e in b.entries]
        self._openBrowser(b.mode, rows.index(previous) if previous in rows else 0)

    def _browserRight(self, row):
        b = self._browser
        if row >= len(b.entries) or self._loading:
            return
        entry = b.entries[row]
        if entry.kind == "folder":
            b.open(entry.path)
            self._openBrowser(b.mode)
            return
        if entry.kind == "shortcut":
            self.setSaveFolder(entry.path)
            self._closeExplorer()
            return
        self._pickEntry(entry)

    def _pickEntry(self, entry):
        if entry.kind == "subject":
            self._loading = entry.path
            self._updateMenuLabels()
            QTimer.singleShot(LOAD_AFTER_LABEL_MS, lambda: self._loadSubjectFromMenu(entry.path))
            return
        if entry.kind == "file":
            if self.hasUnsavedCuts() and self._loadConfirm != entry.path:
                self._loadConfirm = entry.path
                self._updateMenuLabels()
                print("[VR][load] unsaved cuts. Push right again to load and drop them.")
                return
            QTimer.singleShot(0, lambda: self._loadBundleFromMenu(entry.path))

    def _browserConfirm(self):
        b = self._browser
        if self._loading:
            return
        row = self.menu.detail.highlight
        entry = b.entries[row] if row < len(b.entries) else None
        if b.mode == "save":
            if b.folder == file_browser.ROOT:
                print("[VR][files] This PC holds no files. Open a drive or folder, then click to save there.")
                return
            self.setSaveFolder(b.folder)
            self._closeExplorer()
            return
        if b.mode == "subject" and b.folder != file_browser.ROOT and file_browser.isSubject(b.folder):
            self._pickEntry(file_browser.Entry(b.title(), b.folder, "subject"))
            return
        if entry is not None and entry.kind in ("file", "subject"):
            self._pickEntry(entry)

    def _closeExplorer(self, why=None):
        self.menu.closeDetail()
        self._closeBrowser()
        self._updateMenuLabels()
        if why:
            print(f"[VR][files] {why}")

    def _loadSubjectFromMenu(self, folder):
        error = self.loadAnatomy(folder)
        self._rememberFolder("subject", os.path.dirname(folder.rstrip("\\/")))
        self._loadStatus["subject"] = f"failed, {error}" if error else None
        self._finishLoad()

    def _loadBundleFromMenu(self, path):
        error = self.loadFiberBundle(path)
        self._rememberFolder("bundle", os.path.dirname(path))
        self._loadStatus["bundle"] = f"failed, {error}" if error else None
        self._finishLoad()

    def _finishLoad(self):
        if self.menu.detailOpen:
            self.menu.closeDetail()
        self._closeBrowser()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def hasUnsavedCuts(self):
        return bool(self._cutHistory) and self._cutCurrent is not self._savedPolyData

    def loadFiberBundle(self, path):
        started = time.perf_counter()
        reader = vtk.vtkXMLPolyDataReader() if path.lower().endswith(".vtp") else vtk.vtkPolyDataReader()
        reader.SetFileName(path)
        reader.Update()
        polyData = reader.GetOutput()
        if polyData is None or polyData.GetNumberOfLines() == 0:
            print(f"[VR][load] {path} holds no fibers.")
            return "no fibers in file"
        name = os.path.splitext(os.path.basename(path))[0]
        if not self._ensureBundle():
            node = slicer.util.loadFiberBundle(path)
            if node is None:
                return "Slicer could not read it"
            self._ensureFiberFilter(node)
        else:
            scheme = self._colourScheme
            self._cutHistory = []
            self.fbn.SetName(name)
            self._showBundlePolyData(polyData)
            if scheme != "Direction":
                self.setColourScheme(scheme)
            self._refreshCut(force=True)
        self._savedPolyData = None
        self._saveName = self._nextSaveName()
        self._fiberPivotWorld = None
        self._stopSpin("new bundle loaded")
        print(f"[VR][load] {polyData.GetNumberOfLines()} fibers loaded from {path} in "
              f"{(time.perf_counter() - started) * 1000.0:.0f} ms. Undo history cleared.")
        if self._vrRenderer is not None and self._headTransformNode is not None:
            self._recenterFiberBundleInView()
        return None

    def _openKeyboard(self):
        if self._vrRenderer is None:
            print("[VR][menu] no VR view to show the keyboard in.")
            return
        self._setVoiceRecording(False)
        self.keyboard.open(self._vrRenderer, self._saveName or "")
        self.keyboard.showFieldOnly(self._kmMode)
        self.keyboard.placeAbove(self.menu.pose, self.menu.main.height / 2.0 + KEYBOARD_GAP_M)
        if self.keyboard.fieldOnly:
            print("[VR][keyboard] opened without keys. The PC keyboard types, Enter saves, Esc cancels.")
        else:
            print("[VR][keyboard] opened. Point with the right controller, A types.")

    def _closeKeyboard(self, why):
        self.keyboard.close()
        print(f"[VR][keyboard] {why}")
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _keyboardPress(self, key=None):
        result = self.keyboard.press(key)
        if result == KEYBOARD_DONE:
            self.setSaveName(self.keyboard.text())
            self._closeKeyboard(f"name set: {self._saveName}")
        elif result == KEYBOARD_CANCEL:
            self._closeKeyboard("cancelled")

    def setSaveName(self, text):
        text = (text or "").strip()
        self._saveBase = text or None
        self._saveStatus = None
        self._saveName = self._nextSaveName()

    def _keyboardTick(self):
        node = slicer.mrmlScene.GetFirstNodeByName(RIGHT_CONTROLLER_NODE_NAME)
        if node is None:
            return
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(m)
        forward = [-m.GetElement(r, 2) for r in range(3)]
        self.keyboard.point([m.GetElement(r, 3) for r in range(3)], forward,
                            _norm([m.GetElement(r, 0) for r in range(3)]))

    def _saveBundleNode(self):
        return self.fbn or slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLFiberBundleNode")

    def _nextSaveName(self):
        node = self._saveBundleNode()
        if node is None:
            return None
        base = self._saveBase or f"{node.GetName()}_cut_{datetime.now().strftime('%H%M')}"
        folder = self._saveFolder()
        name, copy = base, 1
        while folder and os.path.exists(os.path.join(folder, name + SAVE_EXTENSION)):
            copy += 1
            name = f"{base}_{copy}"
        return name

    def saveFiberBundleToFile(self):
        folder = self._saveFolder()
        if folder is None:
            print("[VR][save] no save folder. Pick one with the Folder row, or set TRACTVR_SAVE_DIRS in .slicerrc.py.")
            self._saveStatus = "No folder set"
            self._updateMenuLabels()
            return None
        self.onSaveFiber()
        node = self._saveBundleNode()
        if node is None or node.GetPolyData() is None:
            print("[VR][save] no fiber bundle to save.")
            self._saveStatus = "No fiber bundle"
            self._updateMenuLabels()
            return None
        os.makedirs(folder, exist_ok=True)
        self._saveName = self._nextSaveName()
        path = os.path.join(folder, self._saveName + SAVE_EXTENSION)
        started = time.perf_counter()
        written = vtk.vtkPolyData()
        written.ShallowCopy(node.GetPolyData())
        written.GetPointData().RemoveArray(fiber_colouring.ARRAY_NAME)
        for name in (COLOUR_TABLE_FIELD, COLOUR_SCHEME_FIELD, COLOUR_HERE_FIELD):
            written.GetFieldData().RemoveArray(name)
        writer = vtk.vtkPolyDataWriter()
        writer.SetFileName(path)
        writer.SetInputData(written)
        writer.SetFileTypeToBinary()
        ok = writer.Write() == 1
        if ok:
            self._savedPolyData = self._cutCurrent
            self._saveStatus = f"Saved {self._saveName}{SAVE_EXTENSION}"
            print(f"[VR][save] {node.GetPolyData().GetNumberOfLines()} fibers saved to {path} "
                  f"in {(time.perf_counter() - started) * 1000.0:.0f} ms")
        else:
            self._saveStatus = "Save failed, see log"
            print(f"[VR][save] could not write {path}")
        self._saveName = self._nextSaveName()
        self._updateMenuLabels()
        return path if ok else None

    def _mainRows(self):
        if not self._kmMode:
            return MENU_MAIN_ROWS
        at = MENU_MAIN_ROWS.index("Input mode") + 1
        return MENU_MAIN_ROWS[:at] + (MENU_KEYS_ROW,) + MENU_MAIN_ROWS[at:]

    def _wantedHookMode(self):
        framesFlowing = self._framesSinceAttach > 0 and self._stallSince is None
        return km.hookMode(self.timeRunning and self._vrRenderer is not None, self._passthroughMode(),
                           self._kmMode, framesFlowing)

    def _setKeyboardMouseMode(self, on, why):
        if on == self._kmMode:
            return
        if on and not self._passthroughMode():
            print("[VR][keys] Keyboard+Mouse works in passthrough only. Switch Passthrough on first.")
            return
        if on and self.sources.anyRemotes():
            self._kmWanted = False
            print(f"[VR][keys] Keyboard+Mouse stays off ({why}): it works in hands mode only. Put the remotes down. "
                  "Hands mode comes back after 5 s with the remotes still, or with a right pinch 5 s after the last remote press.")
            return
        self._kmMode = on
        self._resetHeldInput()
        self._kmLateralMm = 0.0
        self._kmFixed = False
        self._showControllers()
        if self.inputHook.setMode(self._wantedHookMode()) and on:
            print("[VR][keys] the PC keyboard and mouse now do every remote action, beside the hand pinches. Pause or F12 turns it off.")
        if self.keyboard.isOpen:
            self.keyboard.showFieldOnly(on)
        print(f"[VR][keys] Keyboard+Mouse {'on' if on else 'off'} ({why})")
        if on and self.menu.isOpen:
            self._closeMenu()
        if self.menu.isOpen:
            if not on and self.menu.subName == MENU_KEYS_ROW:
                self.menu.closeSub()
            self._updateMenuLabels()

    def _resetHeldInput(self):
        self._kmHeld.clear()
        self._leftStickX = self._leftStickY = 0.0
        self._rightStickX = self._rightStickY = 0.0
        self._modifierHeld = False
        self._gripRolled = False
        self._sliceHeld = 0
        self._sliceRepeatAt = None
        self._aButtonDown = False
        self._aChord = False
        self._bButtonDown = False
        self._leftButtonDown.clear()
        self._setVoiceRecording(False)

    def _showControllers(self):
        if not hasattr(slicer.modules, "virtualreality") or slicer.modules.virtualreality.viewWidget() is None:
            return 0
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if renderWindow is None:
            return 0
        if not hasattr(renderWindow, "GetModelForDevice"):
            if not self._modelsUnreachable:
                self._modelsUnreachable = True
                print(f"[VR][input] controller models out of reach: the VR window is a {renderWindow.GetClassName()} in Python")
            return 0
        changed = 0
        for side, device in (("left", vtk.vtkEventDataDevice.LeftController), ("right", vtk.vtkEventDataDevice.RightController)):
            model = renderWindow.GetModelForDevice(device)
            if model is None:
                continue
            asset = model.GetAssetPath() if hasattr(model, "GetAssetPath") else (model.GetName() or "")
            if self._modelNames.get(side) != asset:
                self._modelNames[side] = asset
                print(f"[VR][input] {side} hand: SlicerVirtualReality loaded model '{asset}', hidden so TractVR draws the hand mode's model")
            if model.GetVisibility():
                model.SetVisibility(False)
                changed += 1
        return changed

    def _controllersTick(self):
        renderWindow = self._frameRenderWindow
        if renderWindow is None:
            return
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        worldPerMeter = _norm([physicalToWorld.GetElement(r, 0) for r in range(3)])
        poses = {}
        for side, name in (("left", LEFT_CONTROLLER_NODE_NAME), ("right", RIGHT_CONTROLLER_NODE_NAME)):
            node = slicer.mrmlScene.GetFirstNodeByName(name)
            if node is not None:
                pose = vtk.vtkMatrix4x4()
                node.GetMatrixTransformToWorld(pose)
                poses[side] = pose
        self.controllers.update(controller_actors.wantedKinds(self.sources.mode), poses, worldPerMeter)

    def _sourcesTick(self, now):
        if not self.sources.checkDue(now) or self._kmMode or self._frameRenderWindow is None:
            return
        worldToPhysical = vtk.vtkMatrix4x4()
        self._frameRenderWindow.GetPhysicalToWorldMatrix(worldToPhysical)
        worldToPhysical.Invert()
        for side, name in (("left", LEFT_CONTROLLER_NODE_NAME), ("right", RIGHT_CONTROLLER_NODE_NAME)):
            if side not in self.sources.watchedSides():
                continue
            node = slicer.mrmlScene.GetFirstNodeByName(name)
            if node is None:
                continue
            world = vtk.vtkMatrix4x4()
            node.GetMatrixTransformToWorld(world)
            pose = vtk.vtkMatrix4x4()
            vtk.vtkMatrix4x4.Multiply4x4(worldToPhysical, world, pose)
            position = [pose.GetElement(r, 3) * 1000.0 for r in range(3)]
            forward = [-pose.GetElement(r, 2) for r in range(3)]
            if self.sources.onPose(side, position, forward, now):
                self._sourcesChanged(f"{side} remote still for 5 s")
                return

    def _sourcesChanged(self, why):
        self.hints.kind = command_hints.REMOTES if self.sources.anyRemotes() else command_hints.HANDS
        print(f"[VR][input] both hands: {self.sources.current} mode ({why})")
        self._showControllers()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _gateRemotes(self, eventIds, priority):
        def gate(caller, eventId, name, tag):
            if self._kmMode and name not in KM_PASS_EVENTS:
                caller.GetCommand(tag[0]).AbortFlagOn()
                if input_source.eventSide(name) is not None:
                    self._remoteEndsKeyboardMouse(name)
                return
            if self._swallowedRemote(name):
                caller.GetCommand(tag[0]).AbortFlagOn()
                return
            self._noteInput(name)
        for eventId, name in eventIds:
            tag = []
            tag.append(self.vrInteractor.AddObserver(
                eventId, lambda c, e, eventId=eventId, name=name, tag=tag: gate(c, eventId, name, tag), priority))
            self._buttonObserversIds.append(tag[0])

    def _noteInput(self, name):
        if self._kmMode:
            return
        if self.sources.onEvent(name, time.monotonic()):
            self._sourcesChanged(name)

    def _remoteEndsKeyboardMouse(self, name):
        now = time.monotonic()
        self._kmWanted = False
        self._setKeyboardMouseMode(False, f"remote {name}")
        if self.sources.onEvent(name, now):
            self._sourcesChanged(f"{name} ended Keyboard+Mouse")
        self._remoteSwallow = (name, now + (REMOTE_SWALLOW_CLICK_S if "Click" in name else REMOTE_SWALLOW_STICK_S))

    def _swallowedRemote(self, name):
        if self._remoteSwallow is None:
            return False
        swallowName, until = self._remoteSwallow
        if time.monotonic() >= until:
            self._remoteSwallow = None
            return False
        if name != swallowName:
            return False
        if "Click" in name:
            self._remoteSwallow = None
        return True

    def _hintsTick(self):
        renderWindow = self._frameRenderWindow
        headNode = self._headTransformNode
        if not self._hintsOn or renderWindow is None or headNode is None:
            self.hints.hide()
            return
        head = vtk.vtkMatrix4x4()
        headNode.GetMatrixTransformToWorld(head)
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        worldPerMeter = _norm([physicalToWorld.GetElement(r, 0) for r in range(3)])
        poses = {}
        for side, name in (("left", LEFT_CONTROLLER_NODE_NAME), ("right", RIGHT_CONTROLLER_NODE_NAME)):
            node = slicer.mrmlScene.GetFirstNodeByName(name)
            if node is not None:
                pose = vtk.vtkMatrix4x4()
                node.GetMatrixTransformToWorld(pose)
                poses[side] = pose
        state = command_hints.HintState(
            menuOpen=self.menu.isOpen, browserOpen=self.menu.isOpen and self._browserOpen(),
            keyboardOpen=self.keyboard.isOpen, tool=self.activeTool is not None,
            sliceShown=self.anatomy.plane is not None)
        self.hints.update(state, poses, head, worldPerMeter)

    def _toggleHints(self, source):
        self._hintsOn = not self._hintsOn
        print(f"[VR][hints] {source}: command hints {'on' if self._hintsOn else 'off'}")
        if not self._hintsOn:
            self.hints.hide()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _inputTick(self):
        hook = self.inputHook
        if (self._kmWanted and not self._kmMode and self.timeRunning and self._vrRenderer is not None
                and self._passthroughMode()):
            self._setKeyboardMouseMode(True, "picked earlier in this session")
        wanted = self._wantedHookMode()
        now = time.monotonic()
        if hook.mode != wanted and now >= self._hookRetryAt:
            starting = hook.mode == input_hook.OFF
            if not hook.setMode(wanted) or starting:
                self._hookRetryAt = now + HOOK_RETRY_S
            print(f"[VR][keys] PC keyboard and mouse hook: {hook.mode}")
        if self.keyboard.isOpen and self.keyboard.fieldOnly != self._kmMode:
            self.keyboard.showFieldOnly(self._kmMode)
        if not hook.running:
            return
        hook.beat(now)
        hook.setTyping(self._kmMode and self.keyboard.isOpen)
        while True:
            try:
                event = hook.events.get_nowait()
            except queue.Empty:
                break
            self._runHookEvent(event)
        self._showControllers()
        if self._kmMode:
            self._applyHeldKeys()

    def _applyHeldKeys(self):
        held = set() if self.keyboard.isOpen else self._kmHeld
        fly, turn, roll = km.heldAxes(held, self.menu.isOpen)
        self._rightStickX, self._rightStickY = fly
        self._leftStickX, self._leftStickY = turn
        self._modifierHeld = bool(roll)

    def _runHookEvent(self, event):
        move = km.parseMove(event)
        if move is not None:
            if self._kmMode:
                self._setToolFixed(False)
                self._moveToolWithMouse(*move)
            return
        if event in ("ready", input_hook.RELEASED, input_hook.RESUMED) or event.startswith("error"):
            print(f"[VR][keys] hook {event}")
            return
        if not self._kmMode and event != input_hook.TOGGLE:
            return
        km.trackHeld(self._kmHeld, event)
        action, value = km.eventAction(event, self._kmHeld, self.menu.isOpen)
        if action is None:
            return
        if not event.startswith(input_hook.UP_PREFIX):
            self.mouseKeyboardCount += 1
        with self.profiler.timed(f"Keyboard+Mouse: {action}"):
            self._runKeyAction(action, value)

    def _runKeyAction(self, action, value):
        if action == km.SWITCH:
            self._kmWanted = not self._kmMode
            self._setKeyboardMouseMode(self._kmWanted, "Pause or F12")
        elif action == km.TYPE:
            if self.keyboard.isOpen:
                self._keyboardPress(value)
        elif action in (km.MENU, km.CLOSE_MENU):
            if action == km.MENU or self.menu.isOpen:
                self._toggleMenu()
        elif action == km.VOICE_TOGGLE:
            if not self.keyboard.isOpen:
                self._toggleVoice("Space")
        elif action == km.SLICE_ON:
            self._holdSlice(value, True)
        elif action == km.SLICE_OFF:
            self._holdSlice(value, False)
        elif action in (km.SLICE_UP, km.SLICE_DOWN):
            self._stepSlice(1 if action == km.SLICE_UP else -1)
        elif action == km.GROW:
            self._resizeActiveTool(TOOL_SIZE_STEP_MM)
        elif action == km.SHRINK:
            if self.menu.isOpen and self._browserOpen():
                self._closeExplorer("explorer closed with minus, nothing changed")
            else:
                self._resizeActiveTool(-TOOL_SIZE_STEP_MM)
        elif action == km.CYCLE_TOOL:
            self._cycleTool()
        elif action == km.UNDO:
            self.undoCut()
        elif action == km.RECENTRE:
            self._recenterFiberBundleInView()
        elif action == km.FACE:
            if self.menu.isOpen and self._browserOpen():
                self._browserConfirm()
            else:
                self._faceSliceToViewer()
        elif action == km.PICK:
            self._menuStickRight()
        elif action == km.BACK:
            self._menuStickLeft()
        elif action in (km.MENU_UP, km.MENU_DOWN):
            self._menuStickUpDown(-1 if action == km.MENU_UP else 1, wrap=False)
        elif action == km.UPDATE_FIBER:
            if self.efr is not None:
                self.onSaveFiber()
            else:
                print("[VR] Left click: no cutting tool exists yet (use 'Create cube' or 'Create sphere' first).")
        elif action == km.SELECTION:
            self._toggleKeepMode()
        elif action == km.CENTRE_TOOL:
            self._setToolFixed(False)
            self._kmLateralMm = 0.0
            print("[VR][keys] tool back on the centre line")

    def _moveToolWithMouse(self, dx, dy):
        before = round(self._toolDistanceMm)
        self._toolDistanceMm, self._kmLateralMm = km.moveTool(
            self._toolDistanceMm, self._kmLateralMm, dx, dy, TOOL_DISTANCE_MIN_MM, TOOL_DISTANCE_MAX_MM)
        if self.menu.isOpen and self.menu.subName == "Tool features" and round(self._toolDistanceMm) != before:
            self._updateMenuLabels()

    def _menuTick(self):
        x, y = self._leftStickX, self._leftStickY
        push = max(abs(x), abs(y))
        now = time.monotonic()
        if self._menuStickLatched:
            self._menuStickLatched = push > MENU_STICK_RELEASE
            repeat = self._menuRepeat
            if not self._menuStickLatched or repeat is None or abs(y) <= abs(x) or (y > 0) != (repeat[0] < 0):
                self._menuRepeat = None
            elif now >= repeat[1]:
                self._menuRepeat = (repeat[0], now + MENU_REPEAT_EVERY_S)
                self._menuStickUpDown(repeat[0], wrap=False)
        elif push >= MENU_STICK_PRESS:
            self._menuStickLatched = True
            self._menuRepeat = None
            if abs(y) > abs(x):
                step = -1 if y > 0 else 1
                self._menuRepeat = (step, now + MENU_REPEAT_DELAY_S)
                self._menuStickUpDown(step)
            elif x > 0:
                self._menuStickRight()
            else:
                self._menuStickLeft()
        self._closeMenuAfterFlight()

    def _logFileModels(self):
        import qt
        found = []
        for root in [slicer.app] + list(qt.QApplication.topLevelWidgets()):
            for model in root.findChildren(qt.QFileSystemModel):
                chain, parent = [], model.parent()
                while parent is not None and len(chain) < 4:
                    chain.append(f"{parent.className()}:{parent.objectName}")
                    parent = parent.parent()
                found.append(f"{' < '.join(chain) or 'no parent'} at '{model.rootPath()}'")
        found = sorted(set(found))
        if found != self._fileModels:
            self._fileModels = found
            print(f"[VR][files] {len(found)} file-system models: {'; '.join(found) or 'none'}")

    def _viewerOrigin(self):
        renderWindow = self._frameRenderWindow
        if renderWindow is None:
            return None
        m = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(m)
        return ([m.GetElement(r, 3) for r in range(3)], _norm([m.GetElement(r, 0) for r in range(3)]))

    def _closeMenuAfterFlight(self):
        now, start = self._viewerOrigin(), self._menuOrigin
        if not self.menu.isOpen or now is None or start is None:
            return
        if _norm([a - b for a, b in zip(now[0], start[0])]) >= MENU_CLOSE_FLIGHT_M * now[1]:
            self._closeMenu()
            print("[VR][menu] closed, you flew away from it")

    def _sliceTick(self):
        now = time.monotonic()
        if self._sliceHeld and self._sliceRepeatAt is not None and now >= self._sliceRepeatAt:
            self._sliceRepeatAt = now + SLICE_REPEAT_EVERY_S
            self._stepSlice(self._sliceHeld)

    def _stepSlice(self, direction):
        if self.anatomy.moveSlice(direction * SLICE_STEP_MM):
            self._showAnatomyChange()
            print(f"[VR][anatomy] {self.anatomy.sliceLabel()}")

    def _holdSlice(self, direction, pressed):
        if pressed:
            self._sliceHeld = direction
            self._sliceRepeatAt = time.monotonic() + SLICE_REPEAT_DELAY_S
            self._stepSlice(direction)
        elif self._sliceHeld == direction:
            self._sliceHeld = 0
            self._sliceRepeatAt = None

    def _placeMenu(self):
        renderWindow = self._frameRenderWindow
        if self._headTransformNode is None or renderWindow is None:
            return
        head = vtk.vtkMatrix4x4()
        self._headTransformNode.GetMatrixTransformToParent(head)
        physicalToWorld = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
        worldPerMeter = _norm([physicalToWorld.GetElement(r, 0) for r in range(3)])
        headPos = [head.GetElement(r, 3) for r in range(3)]
        look = _normalize([-head.GetElement(r, 2) for r in range(3)])
        headUp = _normalize([head.GetElement(r, 1) for r in range(3)])
        up = _normalize(renderWindow.GetPhysicalViewUp())
        centre = vr_menu.menuCentre(headPos, look, headUp, up, MENU_AHEAD_M * worldPerMeter)
        if centre is None:
            return
        self.menu.place(centre, headPos, up, worldPerMeter * MENU_SCALE)

    def _vrStartError(self, vr):
        viewNode = vr.logic().GetVirtualRealityViewNode()
        if viewNode is None or not hasattr(viewNode, "HasError") or not viewNode.HasError():
            return None
        return viewNode.GetError()

    def _runningXRBackend(self, vr, viewNode):
        viewWidget = vr.viewWidget()
        if viewWidget is not None and hasattr(viewWidget, "currentXRBackend"):
            return viewWidget.currentXRBackend()
        return viewNode.GetXRBackend()

    def _reportPassthrough(self, vr):
        vrLogic = vr.logic()
        viewNode = vrLogic.GetVirtualRealityViewNode()
        if viewNode is None or not hasattr(viewNode, "GetPassthrough"):
            return
        backendName = viewNode.GetXRBackendAsString(self._runningXRBackend(vr, viewNode))
        state = "enabled" if viewNode.GetPassthrough() else "disabled"
        print(f"Passthrough {state} (headset running on {backendName})")
        if viewNode.GetPassthrough() and backendName != "OpenXR":
            print("Passthrough needs OpenXR. Set the XR backend to OpenXR in the Virtual Reality module.")

    def _attachHMDObserver(self, node):
        """Attache l'observer sur le node HMD et initialise les valeurs de départ."""
        self._headTransformNode = node

        m0 = vtk.vtkMatrix4x4()
        self._headTransformNode.GetMatrixTransformToParent(m0)
        self._lastHMDPos = [m0.GetElement(0,3), m0.GetElement(1,3), m0.GetElement(2,3)]
        self._lastHMDQuat = self._mat_to_quat(m0)

        # Seed de la caméra VR
        self._vrCamLastPos = [m0.GetElement(0,3), m0.GetElement(1,3), m0.GetElement(2,3)]
        self._vrCamLastDir = (-m0.GetElement(0,2), -m0.GetElement(1,2), -m0.GetElement(2,2))

        self._hmdObserverId = self._headTransformNode.AddObserver(
            slicer.vtkMRMLTransformNode.TransformModifiedEvent,
            self._onHMDTransformModified
        )
        print("[VR] HMD tracking initialisé.")


    def _initHMDTracking(self):
        """Essayez d'abord de récupérer directement le HMD, sinon écoute NodeAddedEvent."""
        # 1) Essai direct
        try:
            node = slicer.util.getNode("VirtualReality.HMD")
            self._attachHMDObserver(node)
            return
        except slicer.util.MRMLNodeNotFoundException:
            print("[VR] 'VirtualReality.HMD' pas encore créé, on attend NodeAddedEvent...")

        # 2) Si pas trouvé, on écoute la scène pour savoir quand il apparaît
        if self._sceneHMDObserverId is None:
            @vtk.calldata_type(vtk.VTK_OBJECT)
            def _onNodeAdded(caller, event, addedNode):
                if (isinstance(addedNode, slicer.vtkMRMLTransformNode)
                        and addedNode.GetName() == "VirtualReality.HMD"):
                    print("[VR] 'VirtualReality.HMD' détecté, on connecte l'observer.")
                    # On n'a plus besoin d'écouter la scène
                    slicer.mrmlScene.RemoveObserver(self._sceneHMDObserverId)
                    self._sceneHMDObserverId = None
                    self._attachHMDObserver(addedNode)

            self._sceneHMDObserverId = slicer.mrmlScene.AddObserver(
                slicer.vtkMRMLScene.NodeAddedEvent,
                _onNodeAdded
            )
        

    # >>> NEW: bouton "B" droit (right_button2_click) -> Update Fiber (Slicer 5.12.3+).
    # Calldata type varies by SlicerVR build: vtkEventDataDevice3D.SafeDownCast returns
    # None for pure boolean actions. Use a press/release state flag instead so no
    # calldata inspection is needed at all.
    def _onUpdateFiberButtonEvent(self, caller, event):
        if not self._bButtonDown:
            self._bButtonDown = True
            if self.efr is not None:
                self.onSaveFiber()
            else:
                print("[VR] 'B' pressed but no cutting tool exists yet (use 'Create cube' or 'Create sphere' first).")
        else:
            self._bButtonDown = False  # release

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onAButtonEvent(self, caller, event, calldata):
        wasDown = self._aButtonDown
        self._aButtonDown = self._isButtonPress("a", calldata)
        if self._aButtonDown and not wasDown and self.keyboard.isOpen:
            self._keyboardPress()

    def setVoiceEnabled(self, enabled):
        if not enabled:
            self._setVoiceRecording(False)
            self._stopSpin("voice off")
            if self.voice is not None:
                self.voice.stop()
                self.voice = None
                print("[VR][voice] off")
            return None
        if self.voice is not None:
            return None
        try:
            missing = voice.missingPackages()
            if missing:
                print(f"[VR][voice] installing {', '.join(missing)}")
                slicer.util.pip_install(" ".join(missing))
            listener = voice.VoiceListener()
            listener.start()
        except Exception as error:
            print(f"[VR][voice] could not start: {error}")
            return str(error) or type(error).__name__
        self.voice = listener
        print(f"[VR][voice] on, microphone: {listener.microphone}")
        return None

    def _toggleVoice(self, source):
        if self.ui is None:
            print(f"[VR][voice] {source}: voice commands need the TractVR module panel.")
            return
        checkBox = self.ui.voiceCheckBox
        print(f"[VR][voice] {source}: switching voice commands {'off' if checkBox.checked else 'on'}.")
        checkBox.checked = not checkBox.checked
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _setVoiceRecording(self, recording):
        recording = bool(recording and self.voice is not None)
        if self.voice is not None:
            self.voice.setRecording(recording)
        self._voiceHud.setRecording(recording)

    def _voiceTick(self):
        if self.voice is None and not self._voiceHud.visible:
            return
        with self.profiler.timed("Voice: commands and indicator"):
            if self._vrRenderer is not None:
                self._voiceHud.attach(self._vrRenderer)
            while self.voice is not None:
                try:
                    command, heard = self.voice.commands.get_nowait()
                except queue.Empty:
                    break
                self.runVoiceCommand(command, heard)
            head = None
            worldPerMeter = 1.0
            if self._headTransformNode is not None and self._frameRenderWindow is not None:
                head = vtk.vtkMatrix4x4()
                self._headTransformNode.GetMatrixTransformToParent(head)
                physicalToWorld = vtk.vtkMatrix4x4()
                self._frameRenderWindow.GetPhysicalToWorldMatrix(physicalToWorld)
                worldPerMeter = _norm([physicalToWorld.GetElement(r, 0) for r in range(3)])
            self._voiceHud.tick(head, worldPerMeter)

    def runVoiceCommand(self, command, heard=""):
        if command is None:
            self.voiceUnknownCount += 1
            self._voiceHud.showText(voice.HUD_UNKNOWN_TEXT)
            print(f"[VR][voice] no command in '{heard}'")
            return
        self.voiceCommandCount += 1
        run, note = self._voiceSequence.resolve(command, time.monotonic())
        self._voiceHud.showText(note or (command if run == command else f"{command}: {run}"))
        print(f"[VR][voice] {command} (heard '{heard}')" + (f": {note}" if note else "")
              + (f", runs {run}" if run is not None and run != command else ""))
        if run is not None:
            self._voiceActions()[run]()
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _armStopRelabel(self):
        print("[VR][voice] say 'confirm' within "
              f"{voice_commands.CONFIRM_SECONDS:.0f} s to stop the headset session.")
        QTimer.singleShot(int(voice_commands.CONFIRM_SECONDS * 1000) + 100,
                          lambda: self.menu.isOpen and self._updateMenuLabels())

    def _voiceValueStep(self, step):
        if not self.menu.isOpen or not self._menuValueOpen():
            print("[VR][voice] increase, decrease: open a value panel with up and down arrows first, such as Thickness.")
            return
        self._menuStickUpDown(step)
        self._updateMenuLabels()

    def _voiceActions(self):
        actions = {
            "cube": lambda: self._createTool("cube"),
            "sphere": lambda: self._createTool("sphere"),
            "no tool": self._deactivateTool,
            "bigger": lambda: self._resizeActiveTool(TOOL_SIZE_STEP_MM),
            "smaller": lambda: self._resizeActiveTool(-TOOL_SIZE_STEP_MM),
            "further": lambda: (self._setToolFixed(False), self._voiceToolStep("Distance", 1)),
            "closer": lambda: (self._setToolFixed(False), self._voiceToolStep("Distance", -1)),
            "left": lambda: self._voiceSide(-1),
            "right": lambda: self._voiceSide(1),
            "fix": lambda: self._setToolFixed(True),
            "unfix": lambda: self._setToolFixed(False),
            "zoom in": lambda: self._zoom(ZOOM_STEP),
            "zoom out": lambda: self._zoom(1.0 / ZOOM_STEP),
            "keyboard mode": lambda: self._voiceInputMode(True),
            "mouse mode": lambda: self._voiceInputMode(True),
            "remotes mode": lambda: self._voiceInputMode(False),
            "bigger number": lambda: self._voiceToolStep("Number size", 1),
            "smaller number": lambda: self._voiceToolStep("Number size", -1),
            "positive": lambda: self._keepMode or self._toggleKeepMode(),
            "negative": lambda: self._keepMode and self._toggleKeepMode(),
            "update fiber": self._voiceUpdateFiber,
            "undo": self.undoCut,
            "save bundle": lambda: QTimer.singleShot(0, self.saveFiberBundleToFile),
            "fibers on": lambda: self._fibersShown or self._toggleFibersShown(),
            "fibers off": lambda: self._fibersShown and self._toggleFibersShown(),
            "number on": lambda: self._toolNumberShown or self._toggleToolNumber(),
            "number off": lambda: self._toolNumberShown and self._toggleToolNumber(),
            "axial": lambda: self._voicePlane("Axial"),
            "coronal": lambda: self._voicePlane("Coronal"),
            "sagittal": lambda: self._voicePlane("Sagittal"),
            "slice off": lambda: self._voicePlane(None),
            "slice up": lambda: self._voiceSlice(1),
            "slice down": lambda: self._voiceSlice(-1),
            "face slice": self._faceSliceToViewer,
            "other side": lambda: self._faceSliceToViewer(otherSide=True),
            "centre": self._recenterFiberBundleInView,
            "rotation": lambda: self._voiceRotation("rotation"),
            "quicker rotation": lambda: self._voiceRotation("quicker rotation"),
            "slower rotation": lambda: self._voiceRotation("slower rotation"),
            "stop rotation": lambda: self._stopSpin("voice"),
            "menu": self._toggleMenu,
            "hints": lambda: self._toggleHints("Voice"),
            "passthrough on": lambda: self._passthroughMode() or self._togglePassthrough("Voice"),
            "passthrough off": lambda: self._passthroughMode() and self._togglePassthrough("Voice"),
            "thicker": lambda: self._voiceFiberStep("Thickness", 1),
            "thinner": lambda: self._voiceFiberStep("Thickness", -1),
            "darker": lambda: self._voiceFiberStep("Darkness", 1),
            "lighter": lambda: self._voiceFiberStep("Darkness", -1),
            "more opaque": lambda: self._voiceFiberStep("Opacity", 1),
            "less opaque": lambda: self._voiceFiberStep("Opacity", -1),
            "load bundle": lambda: self._voiceLoad("bundle"),
            "load subject": lambda: self._voiceLoad("subject"),
            "stop session": self._armStopRelabel,
            "increase": lambda: self._voiceValueStep(-1),
            "decrease": lambda: self._voiceValueStep(1),
            "confirm": lambda: QTimer.singleShot(0, self.stopHeadsetSession),
            "commands": lambda: self._voiceOpenSub("Voice commands"),
            "voice off": lambda: QTimer.singleShot(0, lambda: self.voice is not None and self._toggleVoice("Voice")),
        }
        for scheme in fiber_colouring.SCHEMES:
            actions["colour " + scheme.lower()] = lambda scheme=scheme: self._voiceColour(scheme)
        for kind in ("structures", "surfaces"):
            for mode in STRUCTURE_MODES:
                actions[f"{kind} {mode.lower()}"] = lambda kind=kind, mode=mode: self._voiceAnatomyMode(kind, mode)
        for command in voice_commands.NAMED_COMMANDS:
            actions[command] = lambda command=command: self._voiceShowNamed(command)
        for command in voice_commands.MENU_ROW_COMMANDS:
            actions[command] = lambda command=command: self._voiceMenuRow(command)
        return actions

    def _voiceRotation(self, command):
        self._spinSpeed = voice_commands.rotationSpeed(command, self._spinSpeed)
        if self._getFiberPivotWorld() is None:
            print(f"[VR][voice] {command}: load a fiber bundle first.")
            return
        if not self._spinning:
            self._spinTickAt = None
        self._spinning = True
        self._voiceHud.showText(f"{command} {self._spinSpeed:.0f} deg/s")
        print(f"[VR][voice] {command}: the bundle spins at {self._spinSpeed:.1f} deg/s.")

    def _stopSpin(self, reason):
        if not self._spinning:
            return
        self._spinning = False
        self._spinTickAt = None
        print(f"[VR] Bundle rotation stopped: {reason}.")

    def _spinTick(self):
        now = time.monotonic()
        last, self._spinTickAt = self._spinTickAt, now
        if not self._spinning or last is None:
            return
        renderWindow = self._frameRenderWindow
        pivot = self._getFiberPivotWorld()
        if renderWindow is None or pivot is None:
            return
        up = _normalize(renderWindow.GetPhysicalViewUp())
        turn = vtk.vtkTransform()
        turn.PostMultiply()
        turn.Translate(-pivot[0], -pivot[1], -pivot[2])
        turn.RotateWXYZ(self._spinSpeed * min(now - last, 0.1), up[0], up[1], up[2])
        turn.Translate(pivot[0], pivot[1], pivot[2])
        self._rotateBundle(turn.GetMatrix())

    def _voiceFiberStep(self, name, step):
        before = self._fiberFeatures[name]
        self._stepFiberFeature(name, step, False)
        if self._fiberFeatures[name] == before:
            print(f"[VR][voice] fiber {name.lower()} is already at {self._fiberFeatureLabel(name)}.")

    def _voiceLoad(self, mode):
        self._voiceOpenSub("Load")
        if self.menu.subName == "Load":
            self.menu.sub.setHighlight(("bundle", "subject").index(mode))
            self._openBrowser(mode)

    def _voiceAnatomyReady(self, kind):
        if not self.anatomy.loaded():
            print(f"[VR][voice] {kind}: load a subject first.")
            return False
        if kind == "surfaces" and not self._surfacesAvailable():
            print(f"[VR][voice] surfaces: {self.anatomy.surfaceStatus}.")
            return False
        return True

    def _voiceAnatomyMode(self, kind, mode):
        if not self._voiceAnatomyReady(kind):
            return
        if kind == "structures":
            self.anatomy.setStructureMode(mode)
        else:
            self.anatomy.setSurfaceMode(mode)
        self._voiceAnatomyChanged(kind)

    def _voiceShowNamed(self, command):
        kind, show, names = voice_commands.namedTarget(command)
        if not self._voiceAnatomyReady(kind):
            return
        a = self.anatomy
        if kind == "structures":
            keys = {label for label, name, _ in a.structures if name in names}
        else:
            keys = {key for key, _ in a.surfaces() if key in names}
        if not keys:
            print(f"[VR][voice] {command}: this subject has no {' or '.join(sorted(names))}.")
            return
        if kind == "structures":
            a.showStructures(keys, show)
        else:
            a.showSurfaces(keys, show)
        self._voiceAnatomyChanged(kind)

    def _voiceAnatomyChanged(self, kind):
        a = self.anatomy
        if kind == "structures":
            shown = a.shownLabels()
            if self.menu.subName == "Structures":
                labels = [label for label, _, _ in a.structures]
                self._structureOrder = [l for l in labels if l in shown] + [l for l in labels if l not in shown]
            print(f"[VR][voice] Structures: {a.structureMode}, {len(shown)} shown")
        else:
            print(f"[VR][voice] Surfaces: {a.surfaceMode}, {len(a.shownSurfaces())} shown")
        self._showAnatomyChange()

    def _voiceToolStep(self, name, step):
        if self.activeTool is None:
            print(f"[VR][voice] {name.lower()}: create the cube or the sphere first.")
            return
        if name == "Number size" and not self._toolNumberShown:
            print("[VR][voice] number size: say 'number on' first.")
            return
        self._stepFeature(name, step, False)

    def _voiceSide(self, step):
        if self.activeTool is None:
            print("[VR][voice] left, right: create the cube or the sphere first.")
            return
        if not self._kmMode:
            print("[VR][voice] left, right: the tool moves sideways in Keyboard+Mouse mode only. With Keyboard+Mouse off it follows the left hand.")
            return
        self._setToolFixed(False)
        self._kmLateralMm = max(-km.LATERAL_MAX_MM, min(km.LATERAL_MAX_MM, self._kmLateralMm + step * km.VOICE_SIDE_STEP_MM))

    def _installHandMenu(self):
        module = getattr(slicer.modules, "virtualreality", None)
        folder = hand_menu.xrActionsFolder(module.path) if module is not None else None
        if folder is None:
            print("[VR] Hand menu gesture: the VirtualReality button list was not found.")
            return
        try:
            if hand_menu.install(folder):
                print(f"[VR] Hand menu gesture: the left hand menu pinch now opens the menu ({folder}).")
        except (OSError, ValueError) as error:
            print(f"[VR] Hand menu gesture: could not update {folder}: {error}")

    def _syncBackgroundAlpha(self, restore=False):
        renderer = self._vrRenderer
        if renderer is None:
            self._savedBackgroundAlpha = None
            return
        if restore or self._passthroughMode():
            if self._savedBackgroundAlpha is not None:
                renderer.SetBackgroundAlpha(self._savedBackgroundAlpha)
                self._savedBackgroundAlpha = None
        elif renderer.GetBackgroundAlpha() < 1.0:
            if self._savedBackgroundAlpha is None:
                self._savedBackgroundAlpha = renderer.GetBackgroundAlpha()
                print("[VR] Virtual room: background made opaque so passthrough never shows under the floor.")
            renderer.SetBackgroundAlpha(1.0)

    def _setToolFixed(self, fixed):
        if not fixed and self._unpinTool("unfix"):
            return
        if fixed and self._fiberPin is not None:
            print("[VR][tool] the fiber sphere is already fixed on its fiber.")
            return
        if fixed == self._kmFixed:
            return
        if fixed and not self._kmMode:
            print("[VR][voice] fix: the tool stays in place in Keyboard+Mouse mode only. With Keyboard+Mouse off it follows the left hand.")
            return
        self._kmFixed = fixed
        print(f"[VR][keys] tool {'fixed in space' if fixed else 'follows the view again'}")

    def _zoom(self, factor, quiet=False):
        pivot = self._getFiberPivotWorld()
        head = self._headTransformNode
        if pivot is None or head is None:
            print("[VR][voice] zoom: load a fiber bundle first.")
            return
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if renderWindow is None:
            return
        m = vtk.vtkMatrix4x4()
        head.GetMatrixTransformToParent(m)
        headPos = (m.GetElement(0, 3), m.GetElement(1, 3), m.GetElement(2, 3))
        delta = zoomShift(pivot, headPos, [-m.GetElement(r, 2) for r in range(3)], factor, self._passthroughMode())
        shift = vtk.vtkTransform()
        shift.Translate(*delta)
        currentMatrix = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(currentMatrix)
        newMatrix = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Multiply4x4(shift.GetMatrix(), currentMatrix, newMatrix)
        renderWindow.SetPhysicalToWorldMatrix(newMatrix)
        distance = _norm([p - h for p, h in zip(pivot, headPos)])
        if not quiet:
            print(f"[VR][voice] zoom: the bundle centre goes from {distance:.0f} mm to {distance * factor:.0f} mm.")

    def _voiceInputMode(self, on):
        self._kmWanted = on
        self._setKeyboardMouseMode(on, "Voice")

    def _voiceOpenSub(self, name):
        if not self.menu.isOpen:
            self._toggleMenu()
        if not self.menu.isOpen:
            return
        if self.menu.subName == name:
            return
        self._closeBrowser()
        self.menu.closeSub()
        self.menu.main.setHighlight(self.menu.mainRows.index(name))
        self._openSubmenu(name)

    def _voiceUpdateFiber(self):
        if self.efr is not None:
            self.onSaveFiber()
        else:
            print("[VR][voice] update fiber: no cutting tool exists yet.")

    def _voiceColour(self, scheme):
        if scheme == self._colourScheme and not self._colourStale():
            print(f"[VR][voice] Colouring by {scheme} is already active.")
            return
        self.setColourScheme(scheme)

    def _voicePlane(self, plane):
        if not self.anatomy.loaded():
            print("[VR][voice] load a subject before choosing an MRI plane.")
            return
        self.anatomy.setPlane(plane)
        print(f"[VR][voice] MRI {plane or 'Off'}: {self.anatomy.sliceLabel()}")
        self._showAnatomyChange()

    def _voiceSlice(self, direction):
        if self.anatomy.moveSlice(direction * VOICE_SLICE_STEP_MM):
            self._showAnatomyChange()
            print(f"[VR][anatomy] {self.anatomy.sliceLabel()}")

    def _toggleKeepMode(self):
        if self.activeTool is None:
            print("[VR][tool] no tool shown, the selection type stays. The Tool row or the left grip cycles cube, sphere and no tool.")
            return
        self._keepMode = not self._keepMode
        mode = "positive (green), keep the tracks it touches" if self._keepMode else "negative (red), delete the tracks it touches"
        self.activeTool.setColor(self._toolColor())
        self._configureFiberFilter()
        self._updateFiberDisplay()
        self._updateToolNumber()
        print(f"[VR][tool] tool is {mode}.")
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _toolColor(self):
        return TOOL_KEEP_COLOR if self._keepMode else TOOL_COLOR

    def _restartAllowed(self, source):
        now = time.monotonic()
        last = self._lastModeSwitchAt
        if last is not None and now - last < MODE_SWITCH_COOLDOWN_S:
            print(f"[VR] {source}: ignored, the headset restarted {now - last:.1f} s ago.")
            return False
        self._lastModeSwitchAt = now
        return True

    def _togglePassthrough(self, source):
        if self.ui is None:
            print(f"[VR] {source}: passthrough needs the TractVR module panel.")
            return
        checkBox = self.ui.passthroughCheckBox
        print(f"[VR] {source}: switching to {'the virtual room' if checkBox.checked else 'passthrough'}.")
        checkBox.checked = not checkBox.checked

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRightStickClickEvent(self, caller, event, calldata):
        self._onStickClick("right", calldata)

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onLeftStickClickEvent(self, caller, event, calldata):
        self._onStickClick("left", calldata)

    def _onStickClick(self, side, calldata):
        if not self._isButtonPress(side + "Stick", calldata):
            return
        if side == "left" and self.menu.isOpen and self._browserOpen():
            self._browserConfirm()
            return
        if side == "right":
            with self.profiler.timed("Right stick click: recentre bundle"):
                self._recenterFiberBundleInView()
        elif side == "left":
            self._faceSliceToViewer()

    def _faceSliceToViewer(self, otherSide=False):
        if self.menu.isOpen or self.anatomy.plane is None or self.anatomy.shiftNode is None:
            print("[VR] Left stick click: show an MRI plane and close the menu to face the slice.")
            return
        pivot = self._getFiberPivotWorld()
        head = self._headTransformNode
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if pivot is None or head is None or renderWindow is None:
            print("[VR] Left stick click: no fiber bundle or headset pose is available yet.")
            return
        m = vtk.vtkMatrix4x4()
        head.GetMatrixTransformToParent(m)
        headPos = (m.GetElement(0, 3), m.GetElement(1, 3), m.GetElement(2, 3))
        dataToWorld = vtk.vtkMatrix4x4()
        self.anatomy.shiftNode.GetMatrixTransformToWorld(dataToWorld)
        axes = tuple(tuple(dataToWorld.GetElement(r, c) for c in range(3)) for r in range(3))
        if otherSide:
            rotation = slice_facing.halfTurn(renderWindow.GetPhysicalViewUp())
        else:
            rotation = slice_facing.facingRotation(self.anatomy.plane, axes, pivot, headPos, renderWindow.GetPhysicalViewUp())
        if rotation is None:
            print("[VR] Left stick click: the slice direction is undefined.")
            return
        self._stopSpin("facing the slice")
        with self.profiler.timed("Left stick click: face slice"):
            turn = vtk.vtkMatrix4x4()
            for r in range(3):
                for c in range(3):
                    turn.SetElement(r, c, rotation[r][c])
                turn.SetElement(r, 3, pivot[r] - sum(rotation[r][c] * pivot[c] for c in range(3)))
            self._rotateBundle(turn)

    def _recenterFiberBundleInView(self):
        pivot = self._getFiberPivotWorld()
        head = self._headTransformNode
        if pivot is None or head is None:
            print("[VR] Right stick click: no fiber bundle or headset pose is available yet.")
            return
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        if renderWindow is None:
            return
        m = vtk.vtkMatrix4x4()
        head.GetMatrixTransformToParent(m)
        headPos = (m.GetElement(0, 3), m.GetElement(1, 3), m.GetElement(2, 3))
        forward = _normalize((-m.GetElement(0, 2), -m.GetElement(1, 2), -m.GetElement(2, 2)))
        distance = _norm([p - h for p, h in zip(pivot, headPos)])
        target = [h + f * distance for h, f in zip(headPos, forward)]
        delta = [p - t for p, t in zip(pivot, target)]
        if not self._passthroughMode():
            up = _normalize(renderWindow.GetPhysicalViewUp())
            rise = sum(d * u for d, u in zip(delta, up))
            delta = [d - rise * u for d, u in zip(delta, up)]
        shift = vtk.vtkTransform()
        shift.Translate(*delta)
        currentMatrix = vtk.vtkMatrix4x4()
        renderWindow.GetPhysicalToWorldMatrix(currentMatrix)
        newMatrix = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Multiply4x4(shift.GetMatrix(), currentMatrix, newMatrix)
        renderWindow.SetPhysicalToWorldMatrix(newMatrix)
        print(f"[VR] Right stick click: fiber bundle centred in view at {distance:.0f} mm.")

    # Layer 1 Menu3DEvent handler (Slicer 5.12.0): aborts the menu and calls onSaveFiber().
    # In Slicer 5.12.3 the SlicerVR manifest replaces the VTK one so Menu3DEvent never
    # fires for B; this observer is registered but never invoked.
    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onBButtonMenuEvent(self, caller, event, calldata):
        caller.GetCommand(self._menuSuppressObserverTag).AbortFlagOn()
        ed = vtk.vtkEventDataDevice3D.SafeDownCast(calldata)
        if not ed or ed.GetAction() != vtk.vtkEventDataAction.Press:
            return
        if self.efr is not None:
            self.onSaveFiber()
        else:
            print("[VR] 'B' pressed but no cutting tool exists yet (use 'Create cube' or 'Create sphere' first).")

    # >>> NEW: stick gauche (left_thumbstick) -> met a jour la position memorisee du stick. Cet
    # evenement ne se declenche que lorsque la valeur change (pas a chaque frame), donc on ne
    # fait QUE mettre en cache ici; c'est LeftAimPoseEvent (ci-dessous), qui se declenche a chaque
    # frame, qui rejoue la rotation a partir de cette valeur memorisee.
    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onLeftStickEvent(self, caller, event, calldata):
        # LeftThumbstickEvent calldata cannot be SafeDownCast to vtkEventDataDevice3D
        # (same limitation as RightButton2ClickEvent for the B button). Call
        # GetTrackPadPosition() directly on the Python-wrapped calldata object instead.
        if calldata is None:
            return
        try:
            pos = calldata.GetTrackPadPosition()
        except AttributeError:
            return
        x, y = pos[0], pos[1]
        if not (-1.0 <= x <= 1.0 and -1.0 <= y <= 1.0):
            return
        self._leftStickX, self._leftStickY = x, y

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRightStickEvent(self, caller, event, calldata):
        if self._rightStickObserverTag is not None:
            caller.GetCommand(self._rightStickObserverTag).AbortFlagOn()
        if calldata is None:
            return
        try:
            pos = calldata.GetTrackPadPosition()
        except AttributeError:
            return
        x, y = pos[0], pos[1]
        if -1.0 <= x <= 1.0 and -1.0 <= y <= 1.0:
            self._rightStickX, self._rightStickY = x, y

    def _vrViewNode(self):
        return slicer.modules.virtualreality.logic().GetVirtualRealityViewNode()

    def _takeOverFlying(self):
        viewNode = self._vrViewNode()
        if viewNode is None or not hasattr(viewNode, "GetMotionSpeed"):
            return
        if not self._flyingTakenOver and viewNode.GetMotionSpeed() > 0.0:
            self._flySpeed = viewNode.GetMotionSpeed()
        viewNode.SetMotionSpeed(0.0)
        self._flyingTakenOver = True

    def _restoreFlying(self):
        if not self._flyingTakenOver:
            return
        self._flyingTakenOver = False
        viewNode = self._vrViewNode()
        if viewNode is not None:
            viewNode.SetMotionSpeed(self._flySpeed)

    def _flyTick(self):
        now = time.monotonic()
        last, self._strafeTickAt = self._strafeTickAt, now
        x = self._rightStickX if abs(self._rightStickX) >= VR_STICK_DEADZONE else 0.0
        y = self._rightStickY if abs(self._rightStickY) >= VR_STICK_DEADZONE else 0.0
        if (x == 0.0 and y == 0.0) or last is None:
            return
        dt = min(now - last, 0.1)
        renderWindow = slicer.modules.virtualreality.viewWidget().renderWindow()
        head = self._headTransformNode
        if renderWindow is None or head is None:
            return
        up = _normalize(renderWindow.GetPhysicalViewUp())
        m = vtk.vtkMatrix4x4()
        head.GetMatrixTransformToParent(m)
        look = _normalize((-m.GetElement(0, 2), -m.GetElement(1, 2), -m.GetElement(2, 2)))
        if not self._passthroughMode():
            look = _levelled(look, up)
            if look is None:
                look = _levelled((m.GetElement(0, 1), m.GetElement(1, 1), m.GetElement(2, 1)), up)
            if look is None:
                return
        right = _cross(look, up)
        if _norm(right) < 1e-6 or _norm(look) < 1e-6:
            return
        right = _normalize(right)
        step = self._flySpeed * renderWindow.GetPhysicalScale() * dt
        move = [(look[i] * y + right[i] * x) * step for i in range(3)]
        t = renderWindow.GetPhysicalTranslation()
        renderWindow.SetPhysicalTranslation(t[0] - move[0], t[1] - move[1], t[2] - move[2])

    # >>> NEW: pose du controleur gauche (left_aim_pose) -> se declenche a chaque frame tant
    # que le controleur est suivi, peu importe si le stick a change. On l'utilise comme "tick"
    # pour rejouer la rotation en continu a partir de la derniere position memorisee du stick.
    # No @vtk.calldata_type decorator: LeftAimPoseEvent calldata type varies by SlicerVR build
    # and the decorator silently suppresses the callback when the type doesn't match VTK_OBJECT.
    def _onLeftControllerMoveEvent(self, caller=None, event=None):
        self._lastLeftPoseAt = time.monotonic()
        if not self._kmMode:
            self._frameTick()

    def _startFrameTimer(self):
        self._stopFrameTimer()
        self._frameTimer = QTimer()
        self._frameTimer.setInterval(KM_TICK_MS)
        self._frameTimer.timeout.connect(self._onFrameTimer)
        self._frameTimer.start()

    def _stopFrameTimer(self):
        if self._frameTimer is not None:
            self._frameTimer.stop()
            self._frameTimer = None

    def _onFrameTimer(self):
        if (self._kmMode or self._lastLeftPoseAt is None
                or time.monotonic() - self._lastLeftPoseAt > LEFT_POSE_IDLE_S):
            self._frameTick()

    def _frameTick(self):
        now = time.monotonic()
        motion = "stick turning bundle" if self._isRotating() else "bundle spinning" if self._spinning else "stick at rest"
        if now >= self._textCountAt:
            self._textCountAt = now + TEXT_COUNT_EVERY_S
            with self.profiler.timed("Text label count"):
                self._textCount = scene_text.visibleTextCount(self._vrRenderer)
        self.profiler.frame(f"{self._sceneLabel()}, {motion}")
        if now >= self._fileModelScanAt:
            self._fileModelScanAt = now + FILE_MODEL_SCAN_S
            with self.profiler.timed("File model scan"):
                self._logFileModels()
        with self.profiler.timed("Keyboard+Mouse: hook events"):
            self._inputTick()
        with self.profiler.timed("Remotes or hands: stillness check"):
            self._sourcesTick(now)
        with self.profiler.timed("Remotes or hands: controller models"):
            self._controllersTick()
        if self.menu.isOpen:
            with self.profiler.timed("Menu open: stick and placement"):
                self._menuTick()
            with self.profiler.timed("Menu open: right hand pointer"):
                self._menuPointTick()
            if self.keyboard.isOpen:
                with self.profiler.timed("Keyboard: right controller ray"):
                    self._keyboardTick()
        else:
            self._menuTabCross.reset()
            with self.profiler.timed("Left stick: turn bundle"):
                self._applyTurntableRotation(self._leftStickX, self._leftStickY)
        with self.profiler.timed("Voice rotation: spin bundle"):
            self._spinTick()
        rotating = self._isRotating() or self._spinning
        if self.anatomy.loaded() and rotating != self.anatomy.slicerViewsPaused:
            with self.profiler.timed("PC slice views: pause while turning" if rotating else "PC slice views: catch up after turning"):
                self.anatomy.pauseSlicerViews(rotating)
        self._sliceTick()
        self._syncBackgroundAlpha()
        self._pinchZoomTick()
        self._rightPinchTick()
        self._setVoiceRecording(not self.keyboard.isOpen)
        self._voiceTick()
        with self.profiler.timed("Command hints: follow the controllers"):
            self._hintsTick()
        with self.profiler.timed("Right stick: fly where you look"):
            self._flyTick()
        with self.profiler.timed("Tool follows the head" if self._kmMode else "Tool follows left controller"):
            self._followLeftController()

    def _sceneLabel(self):
        a = self.anatomy
        return (f"{'passthrough' if self._passthroughMode() else 'room'}, "
                f"MRI {a.plane.lower() if a.plane else 'off'}, "
                f"structures {a.structureMode.lower() if a.loaded() else 'off'} ({len(a.shownLabels())}), "
                f"surfaces {len(a.shownSurfaces()) if a.loaded() else 0}, "
                f"text labels {self._textCount}")

    def _isRotating(self):
        if self.menu.isOpen:
            return False
        return abs(self._leftStickX) >= VR_STICK_DEADZONE or abs(self._leftStickY) >= VR_STICK_DEADZONE

    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRightGripEvent(self, caller, event, calldata):
        caller.GetCommand(self._rightGripObserverTag).AbortFlagOn()
        if self._isButtonPress("rightGrip", calldata):
            with self.profiler.timed("Right grip: switch red and green"):
                self._toggleKeepMode()

    # >>> NEW: grip gauche (left_grip_click) -> modificateur de mode de rotation (roulis)
    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onRotationModifierEvent(self, caller, event, calldata):
        caller.GetCommand(self._rotationModifierObserverTag).AbortFlagOn()
        ed = vtk.vtkEventDataDevice3D.SafeDownCast(calldata)
        if not ed:
            return
        if ed.GetAction() == vtk.vtkEventDataAction.Press:
            self._modifierHeld = True
            self._gripRolled = False
        elif ed.GetAction() == vtk.vtkEventDataAction.Release:
            self._modifierHeld = False
            if not self._gripRolled:
                with self.profiler.timed("Left grip: cycle tool"):
                    self._cycleTool()

    # Slicer 5.12.0 fallback: Move3DEvent fires every frame for each tracked device
    # (HMD + both controllers). Filter for the left controller only. Use the event as
    # the per-frame rotation tick and attempt to read the thumbstick position from
    # GetTrackPadPosition(). In VTK builds where the thumbstick is a vector2 action
    # processed internally (no position in event data), values remain (0, 0) and the
    # deadzone guard in _applyTurntableRotation suppresses phantom rotation.
    @vtk.calldata_type(vtk.VTK_OBJECT)
    def _onVRMove3DFallback(self, caller, event, calldata):
        # Only updates the stick position cache — the QTimer provides the continuous tick.
        # Move3DEvent fires on value CHANGE, not every frame, so calling
        # _applyTurntableRotation here directly would only rotate on stick changes, not
        # while the stick is held steady.
        ed = vtk.vtkEventDataDevice3D.SafeDownCast(calldata)
        if not ed:
            return
        if int(ed.GetDevice()) != int(vtk.vtkEventDataDevice.LeftController):
            return
        pos = ed.GetTrackPadPosition()
        x, y = pos[0], pos[1]
        if -1.0 <= x <= 1.0 and -1.0 <= y <= 1.0:
            self._leftStickX, self._leftStickY = x, y

    # >>> NEW: centre (monde) du fiber bundle, utilisé comme pivot de rotation. Calculé une
    # fois puis mis en cache (le bundle n'est pas déplacé par la rotation, donc son centre
    # monde reste stable).
    def _getFiberPivotWorld(self):
        if self._fiberPivotWorld is None:
            if not self._ensureBundle():
                return None
            fbn = self.fbn
            polyData = fbn.GetPolyData()
            if polyData is None or polyData.GetNumberOfPoints() == 0:
                return None
            center = polyData.GetCenter()
            self._fiberPivotWorld = (center[0], center[1], center[2])
        toWorld = self._bundleToWorld()
        if toWorld is None:
            return self._fiberPivotWorld
        return tuple(_transformPoint(toWorld, self._fiberPivotWorld))

    # >>> NEW: direction "devant" du HMD (monde), projetée à l'horizontale (composante
    # verticale retirée) pour ne pas dépendre de l'inclinaison de la tête.
    def _getHMDForwardHorizontal(self, up):
        node = self._headTransformNode
        if node is None:
            return None
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToParent(m)
        fwd = (-m.GetElement(0, 2), -m.GetElement(1, 2), -m.GetElement(2, 2))
        d = _dot(fwd, up)
        horiz = (fwd[0] - d * up[0], fwd[1] - d * up[1], fwd[2] - d * up[2])
        if _norm(horiz) < 1e-6:
            return None
        return _normalize(horiz)

    # >>> NEW: applique un increment de rotation tourne-disque pour un echantillon (x,y) du
    # stick gauche. On fait tourner le MONDE (PhysicalToWorldMatrix) autour du centre du fiber
    # bundle plutot que de modifier la position du bundle lui-meme, afin que le bundle et le
    # cube ROI restent alignes l'un par rapport a l'autre pendant qu'ils semblent tourner
    # ensemble pour l'utilisateur. L'increment est proportionnel au temps reel ecoule depuis le
    # dernier echantillon, pas a un pas fixe, donc la vitesse reste correcte quelle que soit la
    # fréquence des evenements.
    def _applyTurntableRotation(self, x, y):
        now = time.perf_counter()
        lastTime = self._lastRotationTickTime
        self._lastRotationTickTime = now
        if lastTime is None:
            # Premier echantillon depuis le debut/la reprise de la session: on amorce juste
            # l'horloge, sans appliquer de rotation (on ne connait pas encore le dt réel).
            return
        dt = now - lastTime
        if dt <= 0 or dt > 0.25:
            # Le stick etait au repos (ou la frequence des evenements a saute) depuis un moment:
            # on ignore cet intervalle plutot que d'integrer un dt perime/anormalement grand.
            return

        if abs(x) < VR_STICK_DEADZONE:
            x = 0.0
        if abs(y) < VR_STICK_DEADZONE:
            y = 0.0
        if x == 0.0 and y == 0.0:
            return

        if not hasattr(slicer.modules, "virtualreality"):
            return
        vr = slicer.modules.virtualreality
        renderWindow = vr.viewWidget().renderWindow()
        if renderWindow is None:
            return

        pivot = self._getFiberPivotWorld()
        if pivot is None:
            return

        up = _normalize(renderWindow.GetPhysicalViewUp())
        camFwdHoriz = self._getHMDForwardHorizontal(up)
        if camFwdHoriz is None:
            return
        right = _normalize(_cross(camFwdHoriz, up))

        # We orbit the camera/world about the pivot rather than rotating the bundle
        # directly, so every angle here is the negative of what a direct object-rotation
        # would use: orbiting the camera by +angle makes the world appear to turn by -angle.
        orbit = vtk.vtkTransform()
        orbit.PostMultiply()
        orbit.Translate(-pivot[0], -pivot[1], -pivot[2])

        if self._modifierHeld:
            self._gripRolled = True
            # Left -> object appears to roll clockwise as the user faces it, about the
            # horizontal direction the user is currently looking.
            rollAngle = x * VR_ROLL_SPEED_DEG_PER_SEC * dt
            orbit.RotateWXYZ(rollAngle, camFwdHoriz[0], camFwdHoriz[1], camFwdHoriz[2])
        else:
            # Right -> turntable spins counterclockwise viewed from above (about real-world up).
            yawAngle = -x * VR_YAW_SPEED_DEG_PER_SEC * dt
            orbit.RotateWXYZ(yawAngle, up[0], up[1], up[2])
            # Stick pushed away from the user -> top of the object tilts away (about the
            # horizontal axis pointing to the user's right).
            pitchAngle = y * VR_PITCH_SPEED_DEG_PER_SEC * dt
            orbit.RotateWXYZ(pitchAngle, right[0], right[1], right[2])

        orbit.Translate(pivot[0], pivot[1], pivot[2])

        rotation = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Invert(orbit.GetMatrix(), rotation)
        self._rotateBundle(rotation)

    def disableSelection(self):
        nodeClasses = ("vtkMRMLScalarVolumeNode", "vtkMRMLFiberBundleNode", "vtkMRMLSegmentationNode")
        for className in nodeClasses:
            nodes = slicer.util.getNodes(className + "*")
            for node in nodes.values():
                node.SetSelectable(0)

    def onCubeCreate(self):
        self._createTool("cube")

    def onSphereCreate(self):
        self._createTool("sphere")

    def _createTool(self, kind):
        if kind in self.tools:
            self._activateTool(kind)
            return
        fiberBundle = slicer.mrmlScene.GetFirstNodeByClass("vtkMRMLFiberBundleNode")
        if fiberBundle is None:
            slicer.util.warningDisplay(f"Load a fiber bundle before clicking Create {kind}.")
            return
        self._ensureFiberFilter(fiberBundle)
        tool = CuttingTool(kind)
        tool.setVisible(False)
        if self._vrRenderer is not None:
            tool.attachVR(self._vrRenderer)
        tool.transformNode.AddObserver(
            slicer.vtkMRMLTransformNode.TransformModifiedEvent,
            lambda caller, event, tool=tool: self._onToolMoved(tool)
        )
        self.tools[kind] = tool
        print(f"[VR][tool] {kind} created")
        self._activateTool(kind)
        self._updateToolButtons()

    def _ensureFiberFilter(self, fiberBundle):
        if self.efr is not None and self.fbn is fiberBundle:
            return
        self.fbn = fiberBundle
        self._fibersShown = True
        self._cutHistory = []
        self._cutCurrent = None
        self._applyFiberWidth()
        self.implicitBool = vtk.vtkImplicitBoolean()
        self.implicitBool.SetOperationTypeToUnion()
        self.implicitBool.SetTransform(self._cutBundleTransform)
        self._bundleTransformNode = None
        self._syncCutBundleTransform()
        self.efr = self.fbn.GetExtractFromROI()
        self._ensureFadeNode()
        self._configureFiberFilter()
        self.fbn.SetSelectWithMarkups(True)
        self._rememberDirectionDisplay()
        if self._colourScheme != "Direction":
            self.setColourScheme(self._colourScheme)
        else:
            self._syncFadeColours(None)

    def _ensureFadeNode(self):
        if self._fadeNode is not None and slicer.mrmlScene.IsNodePresent(self._fadeNode):
            self._fadeNode.SetMeshConnection(self.fbn.GetMeshConnection())
            self._syncFadeMatrix()
            return
        line = self.fbn.GetLineDisplayNode()
        node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLFiberBundleNode", "TractVR faded fibers")
        node.SetHideFromEditors(True)
        node.SetSaveWithScene(False)
        node.SetSelectable(0)
        self._fadeExtract = node.GetExtractFromROI()
        self._fadeExtract.SetImplicitFunction(self.implicitBool)
        node.SetSelectWithMarkups(True)
        self._fadeExtract.SetImplicitFunction(self.implicitBool)
        node.SetMeshConnection(self.fbn.GetMeshConnection())
        node.CreateDefaultDisplayNodes()
        for i in range(node.GetNumberOfDisplayNodes()):
            node.GetNthDisplayNode(i).SetVisibility(False)
        fadeLine = node.GetLineDisplayNode()
        fadeLine.SetColorMode(line.GetColorMode())
        fadeLine.AddViewNodeID("TractVRNoView")
        fadeLine.SetVisibility(True)
        self._fadeNode = node
        self._fadeLut = vtk.vtkLookupTable()
        self._fadeLut.DeepCopy(line.GetColorNode().GetLookupTable())
        self._applyFadeBrightness()
        self._syncFadeMatrix()
        threeD = slicer.app.layoutManager().threeDWidget(0) if slicer.app.layoutManager() else None
        if threeD is not None:
            self._attachFade(threeD.threeDView().renderWindow().GetRenderers().GetFirstRenderer())
        if self._vrRenderer is not None:
            self._attachFade(self._vrRenderer)

    def _attachFade(self, renderer):
        if self._fadeNode is None or renderer is None or renderer in self._fadeActors:
            return
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(self._fadeNode.GetLineDisplayNode().GetOutputMeshConnection())
        mapper.SetLookupTable(self._fadeLut)
        mapper.SetScalarRange(self._fadeLut.GetRange())
        mapper.SetScalarModeToUsePointData()
        mapper.SetColorModeToMapScalars()
        mapper.ScalarVisibilityOn()
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.PickableOff()
        actor.SetUserMatrix(self._fadeMatrix)
        actor.GetProperty().SetLineWidth(self._fiberWidth())
        actor.GetProperty().SetOpacity(self._fadeOpacity())
        actor.SetVisibility(self.activeTool is not None)
        renderer.AddViewProp(actor)
        self._fadeActors[renderer] = actor

    def _detachFade(self, renderer):
        actor = self._fadeActors.pop(renderer, None)
        if actor is not None:
            renderer.RemoveViewProp(actor)

    def _syncFadeMatrix(self):
        toWorld = self._bundleToWorld()
        if toWorld is None:
            self._fadeMatrix.Identity()
        else:
            self._fadeMatrix.DeepCopy(toWorld)
        self._fadeMatrix.Modified()

    def _configureFiberFilter(self):
        keep = self._keepMode and self.activeTool is not None
        self.efr.SetImplicitFunction(self.implicitBool)
        self.efr.SetExtractInside(keep)
        self.efr.SetExtractBoundaryCells(keep)
        self.efr.Modified()
        if self._fadeExtract is not None:
            self._fadeExtract.SetImplicitFunction(self.implicitBool)
            self._fadeExtract.SetExtractInside(not keep)
            self._fadeExtract.SetExtractBoundaryCells(not keep)
            self._fadeExtract.Modified()
            shown = bool(self.activeTool is not None and self.fbn.GetLineDisplayNode().GetVisibility())
            for actor in self._fadeActors.values():
                actor.SetVisibility(shown)

    def _activateTool(self, kind):
        if kind != "sphere":
            self._fiberPin = None
        tool = self.tools[kind]
        previous = self.activeTool
        if previous is not tool:
            if previous is not None:
                previous.setVisible(False)
                self.implicitBool.RemoveFunction(previous.implicit)
            self.implicitBool.AddFunction(tool.implicit)
            tool.setVisible(True)
            self.activeTool = tool
            tool.setColor(self._toolColor())
            self._configureFiberFilter()
        self._followLeftController()
        self._syncSizeSlider()
        self._refreshCut(force=True)
        print(f"[VR][tool] {kind} active, {tool.size} mm")
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _cycleTool(self):
        self._fiberPin = None
        current = self.activeTool.kind if self.activeTool is not None else None
        following = TOOL_CYCLE[(TOOL_CYCLE.index(current) + 1) % len(TOOL_CYCLE)]
        if following is None:
            self._deactivateTool()
        else:
            self._createTool(following)

    def _deactivateTool(self):
        self._fiberPin = None
        tool = self.activeTool
        if tool is None:
            return
        tool.setVisible(False)
        self.implicitBool.RemoveFunction(tool.implicit)
        self.activeTool = None
        self._cutTimer.stop()
        self._appliedCut = None
        self._configureFiberFilter()
        self._updateFiberDisplay()
        self._updateToolNumber()
        print("[VR][tool] no tool, all fibers shown")
        if self.menu.isOpen:
            self._updateMenuLabels()

    def _onToolMoved(self, tool):
        if tool is self.activeTool and not self._cutTimer.isActive():
            self._cutTimer.start()
        if tool.kind == "cube":
            center = tool.center()
            last = self._cubeCountedCenter
            if last is None or _norm([c - l for c, l in zip(center, last)]) >= CUBE_MOVE_COUNT_MIN_MM:
                self.cubeMoveCount += 1
                self._cubeCountedCenter = center

    def _followLeftController(self):
        tool = self.activeTool
        if tool is None or self.vrInteractor is None:
            return
        if self._fiberPin is not None:
            toWorld = self._bundleToWorld()
            point = self._fiberPin["point"]
            center = list(_transformPoint(toWorld, point)) if toWorld is not None else list(point)
            rotation = [[1.0 if r == c else 0.0 for c in range(3)] for r in range(3)]
            if tool.follow(rotation, center) and not self._cutTimer.isActive():
                self._cutTimer.start()
            if self._toolNumberActor is not None and self._toolNumberWanted:
                self._toolNumberActor.SetPosition(center)
                self._hideToolNumberBehindMenu()
            return
        if self._kmMode:
            if self._kmFixed:
                return
            node = self._headTransformNode
        else:
            node = self._leftControllerNode
            if node is None or node.GetScene() is None:
                node = slicer.mrmlScene.GetFirstNodeByName(LEFT_CONTROLLER_NODE_NAME)
                self._leftControllerNode = node
        if node is None:
            return
        m = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(m)
        axes = [_normalize((m.GetElement(0, c), m.GetElement(1, c), m.GetElement(2, c))) for c in range(3)]
        if (0.0, 0.0, 0.0) in axes:
            return
        forward = [-a for a in axes[2]]
        offset = self._toolDistanceMm + tool.size / 2.0
        if self._kmMode:
            for i in range(3):
                m.SetElement(i, 3, m.GetElement(i, 3) + axes[0][i] * self._kmLateralMm)
        if tool.kind == "sphere":
            rotation = [[1.0 if r == c else 0.0 for c in range(3)] for r in range(3)]
        else:
            rotation = [[axes[c][r] for c in range(3)] for r in range(3)]
        center = [m.GetElement(i, 3) + forward[i] * offset for i in range(3)]
        if tool.follow(rotation, center) and not self._cutTimer.isActive():
            self._cutTimer.start()
        if self._toolNumberActor is not None and self._toolNumberWanted:
            self._toolNumberActor.SetPosition(center)
            self._hideToolNumberBehindMenu()

    def _setActiveToolSize(self, size):
        tool = self.activeTool
        if tool is None:
            return False
        size = _clampToolSize(size)
        if size == tool.size:
            return False
        tool.size = size
        tool.applyGeometry()
        self._followLeftController()
        self._refreshCut(force=True)
        return True

    def _refreshCut(self, force=False):
        tool = self.activeTool
        if tool is None or self.efr is None:
            return
        if tool.nodeBehind:
            with self.profiler.timed("Tool node catches up"):
                tool.catchUpNode()
        if not force and self._isRotating():
            self._cutTimer.start()
            return
        started = time.perf_counter()
        source = self.efr.GetInput()
        if self._fiberIndex is None or not self._fiberIndex.matches(source):
            self._fiberIndex = FiberIndex(source)
            self._appliedCut = None
        toWorld = self._bundleToWorld()
        cut = self._fiberIndex.fibersInside(tool, None if toWorld is None else np.array(
            [[toWorld.GetElement(r, c) for c in range(4)] for r in range(4)]))
        if not force and self._appliedCut is not None and np.array_equal(cut, self._appliedCut):
            self.profiler.add("Cut check, fibers unchanged", (time.perf_counter() - started) * 1000.0)
            return
        self._appliedCut = cut
        self._toolNumberCount = len(cut)
        self._updateToolNumber()
        tool.updateImplicit()
        self._syncCutBundleTransform()
        self.efr.Modified()
        if self._fadeExtract is not None:
            self._fadeExtract.Modified()
        self._updateFiberDisplay()
        self.profiler.add("Cut refresh, fibers changed", (time.perf_counter() - started) * 1000.0)

    def _bundleToWorld(self):
        if self.fbn is None or self.fbn.GetParentTransformNode() is None:
            return None
        matrix = vtk.vtkMatrix4x4()
        self.fbn.GetParentTransformNode().GetMatrixTransformToWorld(matrix)
        return matrix

    def _syncCutBundleTransform(self):
        toWorld = self._bundleToWorld()
        if toWorld is None:
            toWorld = vtk.vtkMatrix4x4()
        self._cutBundleTransform.SetMatrix(toWorld)
        self._syncFadeMatrix()

    def _ensureBundleTransform(self):
        if self.fbn is None:
            return None
        node = self._bundleTransformNode
        if node is not None and slicer.mrmlScene.IsNodePresent(node) and self.fbn.GetParentTransformNode() is node:
            return node
        node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode", "TractVR bundle rotation")
        previous = self.fbn.GetParentTransformNode()
        if previous is not None:
            node.SetAndObserveTransformNodeID(previous.GetID())
        self.fbn.SetAndObserveTransformNodeID(node.GetID())
        self.anatomy.setParent(node)
        self._bundleTransformNode = node
        return node

    def _rotateBundle(self, worldRotation):
        node = self._ensureBundleTransform()
        if node is None:
            return
        toWorld = vtk.vtkMatrix4x4()
        node.GetMatrixTransformToWorld(toWorld)
        rotated = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Multiply4x4(worldRotation, toWorld, rotated)
        parent = node.GetParentTransformNode()
        if parent is not None:
            fromWorld = vtk.vtkMatrix4x4()
            parent.GetMatrixTransformFromWorld(fromWorld)
            vtk.vtkMatrix4x4.Multiply4x4(fromWorld, rotated, rotated)
        node.SetMatrixTransformToParent(rotated)
        self._syncFadeMatrix()
        if not self._cutTimer.isActive():
            self._cutTimer.start()

    def _updateFiberDisplay(self):
        for node in (self.fbn, self._fadeNode):
            if node is None:
                continue
            for i in range(node.GetNumberOfDisplayNodes()):
                displayNode = node.GetNthDisplayNode(i)
                if displayNode.GetVisibility() and displayNode.GetOutputMeshConnection() is not None:
                    displayNode.GetOutputMeshConnection().GetProducer().Update()

    def _resizeActiveTool(self, delta):
        if self.activeTool is None:
            print("[VR][tool] X/Y: create the cube or the sphere first.")
            return
        size = self.activeTool.size
        if delta > 0:
            target = next((s for s in TOOL_SIZE_LADDER_MM if s > size), TOOL_MAX_SIZE_MM)
        else:
            target = next((s for s in reversed(TOOL_SIZE_LADDER_MM) if s < size), TOOL_MIN_SIZE_MM)
        if self._setActiveToolSize(target):
            self._syncSizeSlider()
        print(f"[VR][tool] {self.activeTool.kind} size {self.activeTool.size} mm")
        if self.menu.isOpen:
            self._updateMenuLabels()

    def onToolSizeChanged(self, value):
        self._setActiveToolSize(value)

    def _syncSizeSlider(self):
        if self.ui is None or self.activeTool is None:
            return
        slider = self.ui.sizeCube
        slider.blockSignals(True)
        slider.setValue(self.activeTool.size)
        slider.blockSignals(False)

    def _updateToolButtons(self):
        if self.ui is None:
            return
        self.ui.cubeButton.enabled = "cube" not in self.tools
        self.ui.sphereButton.enabled = "sphere" not in self.tools
        self.ui.saveFiber.enabled = bool(self.tools)

    def onSaveFiber(self):
        if self.efr is None:
            return
        started = time.perf_counter()
        if self.activeTool is not None:
            self._cutTimer.stop()
            self.activeTool.catchUpNode()
            self.activeTool.updateImplicit()
        self._syncCutBundleTransform()
        self.efr.Update()
        outputPD = self.efr.GetOutput()
        if (self._keepMode and self.activeTool is not None and outputPD.GetNumberOfCells() == 0
                and self.fbn.GetPolyData().GetNumberOfCells() > 1):
            print("[VR] B ignored: the green tool touches no fiber, so B would delete the whole bundle.")
            return
        if self.activeTool is not None:
            self.activeTool.flash()
        self.updateClickCount += 1

        previous = self._cutCurrent
        if previous is None:
            previous = vtk.vtkPolyData()
            previous.DeepCopy(self.fbn.GetPolyData())
        if outputPD.GetNumberOfLines() != previous.GetNumberOfLines():
            self._cutHistory.append(previous)
        polyCopy = vtk.vtkPolyData()
        polyCopy.DeepCopy(outputPD)
        fields = polyCopy.GetFieldData()
        for name in (COLOUR_TABLE_FIELD, COLOUR_SCHEME_FIELD, COLOUR_HERE_FIELD):
            fields.RemoveArray(name)
            source = previous.GetFieldData().GetAbstractArray(name)
            if source is not None and name != COLOUR_HERE_FIELD:
                fields.AddArray(source)
        self._showBundlePolyData(polyCopy)
        self.profiler.add("B: update fiber", (time.perf_counter() - started) * 1000.0)

    def _showBundlePolyData(self, polyData):
        passThrough = vtk.vtkPassThrough()
        passThrough.SetInputData(polyData)
        passThrough.Update()
        self._cutCurrent = polyData
        self.fbn.SetMeshConnection(passThrough.GetOutputPort())
        self.efr = self.fbn.GetExtractFromROI()
        self._ensureFadeNode()
        self._configureFiberFilter()
        self._fiberIndex = None
        self._appliedCut = None
        self._showColours(polyData)
        self._updateFiberDisplay()

    def undoCut(self):
        if self.efr is None or not self._cutHistory:
            print("[VR][undo] nothing to undo.")
            return
        started = time.perf_counter()
        polyData = self._cutHistory.pop()
        self._showBundlePolyData(polyData)
        self._refreshCut(force=True)
        if self.activeTool is not None:
            self.activeTool.flash(color=UNDO_FLASH_COLOR)
        self.undoClickCount += 1
        self.profiler.add("A+X: undo cut", (time.perf_counter() - started) * 1000.0)
        print(f"[VR][undo] last cut undone: {polyData.GetNumberOfLines()} fibers, {len(self._cutHistory)} more cuts can be undone.")

       # >>> NEW: nettoyage des observeurs VR
    def _teardownVRSensors(self):
        self._stopFrameTimer()
        self._setKeyboardMouseMode(False, "the headset session stopped")
        self._kmWanted = False
        if self.inputHook.running:
            self.inputHook.stop()
            print("[VR][keys] hook off, the headset session stopped")
        self._setVoiceRecording(False)
        self._voiceHud.detach()
        self.keyboard.close()
        self._closeBrowser()
        self._restoreFlying()
        self._detachFrameObservers()
        self._teardownRoom()
        self._leftStickX = 0.0
        self._leftStickY = 0.0
        self._rightStickX = self._rightStickY = 0.0
        self._strafeTickAt = None
        self._modifierHeld = False
        self._fiberPivotWorld = None
        self._lastRotationTickTime = None
        self._stopSpin("headset session stopped")
        self._updateFiberObserverTag = None
        self._menuSuppressObserverTag = None
        self._bButtonDown = False
        self._aButtonDown = False
        self._aChord = False
        self._leftStickObserverTag = None
        self._rotationModifierObserverTag = None
        self._propGrabSuppressTag = None
        self._leftControllerNode = None
        self._leftButtonDown.clear()
        if self._rotationTimer is not None:
            self._rotationTimer.stop()
            self._rotationTimer = None

        if self.vrInteractor and self._buttonObserversIds:
            for oid in self._buttonObserversIds:
                try:
                    self.vrInteractor.RemoveObserver(oid)
                except Exception:
                    pass
            self._buttonObserversIds.clear()
        if self._headTransformNode and self._hmdObserverId:
            try:
                self._headTransformNode.RemoveObserver(self._hmdObserverId)
            except Exception:
                pass
            self._hmdObserverId = None
        self._headTransformNode = None
        self.vrInteractor = None    

        if self._sceneHMDObserverId is not None:
            try:
                slicer.mrmlScene.RemoveObserver(self._sceneHMDObserverId)
            except Exception:
                pass
            self._sceneHMDObserverId = None
           
    def onEndTask(self):
        
            
        if self.timeRunning:
            self.endTime = time.perf_counter()
            self.timeRunning = False
            duration = self.endTime - self.startTime
            if self.fbn:
                numFibers = self.fbn.GetFilteredPolyData().GetNumberOfLines()
                print(f"Nombre de fibres restantes : {numFibers}")
            else:
                print("Aucune fibre chargée.")
                numFibers = -1

            print(f"Durée totale : {duration:.2f} secondes")
            print(f"Nombre de clics sur 'Update' : {self.updateClickCount}")
            print(f"Nombre d'annulations : {self.undoClickCount}")
            print(f"Nombre de déplacements du cube : {self.cubeMoveCount}")

            # >>> NEW: print métriques VR
            print(f"[VR] Press: {self.buttonPressCount} | Release: {self.buttonReleaseCount} | Interactions: {self.interactionCount}")
            print(f"[VR] HMD distance: {self.hmdDistance_mm:.1f} mm | rotation: {self.hmdRotation_deg:.1f}°")
            self.profiler.report("session", self.profiler.session)

            self.saveResultsToFile(duration, self.updateClickCount, self.undoClickCount, self.cubeMoveCount, numFibers,self.buttonPressCount,
                self.buttonReleaseCount,
                self.interactionCount,
                self.hmdDistance_mm,
                self.hmdRotation_deg,
                self.voiceCommandCount,
                self.voiceUnknownCount,
                self.mouseKeyboardCount)
        else:
            print("Le chronomètre n'était pas actif.")

        self._teardownVRSensors()

    def getLogFilePath(self):
        modulePath = os.path.dirname(__file__)
        logFolderPath = os.path.join(modulePath, "..", "Resources", "Logs")
        os.makedirs(logFolderPath, exist_ok=True)
        logFilePath = os.path.join(logFolderPath, "tractvrV1_log.csv")
        return logFilePath

    # def saveResultsToFile(self, duration, updateClicks, moveCount, numFibers):
    #     logFile = self.getLogFilePath()
    #     fileExists = os.path.isfile(logFile)
    #     timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    #     with open(logFile, mode="a", newline="") as f:
    #         writer = csv.writer(f)
    #         if not fileExists:
    #             writer.writerow(["Horodatage", "Durée (s)", "Nb Update", "Nb Déplacements Cube", "Fibres restantes"])
    #         writer.writerow([timestamp, f"{duration:.2f}", updateClicks, moveCount, numFibers])
    #         print(f"[DEBUG] Chemin de fichier : {logFile}")

    def saveResultsToFile(self, duration, updateClicks, undoClicks, moveCount, numFibers,
                          vrPress, vrRelease, vrInteractions, hmdDistMM, hmdRotDeg, voiceCommands=0, voiceUnknown=0,
                          mouseKeyboard=0):
        logFile = self.getLogFilePath()
        self._addUndoColumn(logFile)
        self._renameLogColumn(logFile, OLD_MOUSE_KEYBOARD_LOG_COLUMN, MOUSE_KEYBOARD_LOG_COLUMN)
        self._addLogColumns(logFile, VOICE_LOG_COLUMNS + (MOUSE_KEYBOARD_LOG_COLUMN,))
        fileExists = os.path.isfile(logFile)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open(logFile, mode="a", newline="") as f:
            writer = csv.writer(f)
            if not fileExists:
                writer.writerow([
                    "Horodatage",
                    "Durée (s)",
                    "Nb Update",
                    "Nb Undo",
                    "Nb Déplacements Cube",
                    "Fibres restantes",
                    "VR Press",
                    "VR Release",
                    "VR Interactions",
                    "HMD distance (mm)",
                    "HMD rotation (deg)",
                    *VOICE_LOG_COLUMNS,
                    MOUSE_KEYBOARD_LOG_COLUMN
                ])
            writer.writerow([
                timestamp,
                f"{duration:.2f}",
                updateClicks,
                undoClicks,
                moveCount,
                numFibers,
                vrPress,
                vrRelease,
                vrInteractions,
                f"{hmdDistMM:.1f}",
                f"{hmdRotDeg:.1f}",
                voiceCommands,
                voiceUnknown,
                mouseKeyboard
            ])
            print(f"[DEBUG] Chemin de fichier : {logFile}")

    @staticmethod
    def _renameLogColumn(logFile, old, new):
        if not os.path.isfile(logFile):
            return
        with open(logFile, newline="") as f:
            rows = list(csv.reader(f))
        if not rows or old not in rows[0] or new in rows[0]:
            return
        rows[0][rows[0].index(old)] = new
        with open(logFile, mode="w", newline="") as f:
            csv.writer(f).writerows(rows)

    @staticmethod
    def _addLogColumns(logFile, columns):
        if not os.path.isfile(logFile):
            return
        with open(logFile, newline="") as f:
            rows = list(csv.reader(f))
        missing = [column for column in columns if rows and column not in rows[0]]
        if not missing:
            return
        rows[0].extend(missing)
        width = len(rows[0])
        for row in rows[1:]:
            row.extend([""] * (width - len(row)))
        with open(logFile, mode="w", newline="") as f:
            csv.writer(f).writerows(rows)

    @staticmethod
    def _addUndoColumn(logFile):
        if not os.path.isfile(logFile):
            return
        with open(logFile, newline="") as f:
            rows = list(csv.reader(f))
        if not rows or "Nb Undo" in rows[0] or "Nb Update" not in rows[0]:
            return
        at = rows[0].index("Nb Update") + 1
        for i, row in enumerate(rows):
            if len(row) >= at:
                row.insert(at, "Nb Undo" if i == 0 else "")
        with open(logFile, mode="w", newline="") as f:
            csv.writer(f).writerows(rows)




#
# TractVRTest
#


class TractVRV1Test(ScriptedLoadableModuleTest):
    """
    This is the test case for your scripted module.
    Uses ScriptedLoadableModuleTest base class, available at:
    https://github.com/Slicer/Slicer/blob/main/Base/Python/slicer/ScriptedLoadableModule.py
    """

    def setUp(self):
        """Do whatever is needed to reset the state - typically a scene clear will be enough."""
        slicer.mrmlScene.Clear()

    def runTest(self):
        """Run as few or as many tests as needed here."""
        self.setUp()
        self.test_TractVRV1()

    def test_TractVRV1(self):
        """Ideally you should have several levels of tests.  At the lowest level
        tests should exercise the functionality of the logic with different inputs
        (both valid and invalid).  At higher levels your tests should emulate the
        way the user would interact with your code and confirm that it still works
        the way you intended.
        One of the most important features of the tests is that it should alert other
        developers when their changes will have an impact on the behavior of your
        module.  For example, if a developer removes a feature that you depend on,
        your test should break so they know that the feature is needed.
        """

        self.delayDisplay("Starting the test")

        # Get/create input data

        import SampleData

        # registerSampleData()
        # inputVolume = SampleData.downloadSample("TractVR1")
        self.delayDisplay("Loaded test data set")

        # inputScalarRange = inputVolume.GetImageData().GetScalarRange()
        # self.assertEqual(inputScalarRange[0], 0)
        # self.assertEqual(inputScalarRange[1], 695)

        outputVolume = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLScalarVolumeNode")
        threshold = 100

        # Test the module logic

        logic = TractVRV1Logic()

        # Test algorithm with non-inverted threshold
        # logic.process(inputVolume, outputVolume, threshold, True)
        # outputScalarRange = outputVolume.GetImageData().GetScalarRange()
        # self.assertEqual(outputScalarRange[0], inputScalarRange[0])
        # self.assertEqual(outputScalarRange[1], threshold)

        # # Test algorithm with inverted threshold
        # logic.process(inputVolume, outputVolume, threshold, False)
        # outputScalarRange = outputVolume.GetImageData().GetScalarRange()
        # self.assertEqual(outputScalarRange[0], inputScalarRange[0])
        # self.assertEqual(outputScalarRange[1], inputScalarRange[1])

        self.delayDisplay("Test passed")
