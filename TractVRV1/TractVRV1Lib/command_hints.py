import math
from collections import namedtuple

import vtk

HintState = namedtuple("HintState", "menuOpen browserOpen keyboardOpen tool sliceShown")

REMOTES = "remotes"
HANDS = "hands"

TEXT_M = 0.015
FONT_PX = 72
CHAR_M = TEXT_M * 0.62
ROW_M = 0.0275
PAD_M = 0.005
COLUMN_X_M = 0.055
COLUMN_TOP_Y_M = 0.03
COLUMN_Z_M = 0.05
CARD_ABOVE_M = 0.10
CARD_TOWARD_EYE_M = 0.03
POOL = 8
BACKGROUND = (0.12, 0.12, 0.14)
BACKGROUND_OPACITY = 1.0
TEXT = (1.0, 1.0, 1.0)
LEADER = (0.85, 0.85, 0.9)
LEADER_PX = 2.0

RIGHT_ANCHORS_M = {
    "stick": (-0.012, 0.004, 0.060),
    "stickClick": (-0.012, 0.004, 0.060),
    "B": (-0.002, 0.004, 0.042),
    "A": (0.010, 0.000, 0.052),
    "trigger": (0.000, -0.030, 0.020),
    "grip": (-0.016, -0.045, 0.065),
}
LEFT_ANCHORS_M = {
    "menu": (0.012, -0.004, 0.078),
    "stick": (0.012, 0.004, 0.060),
    "stickClick": (0.012, 0.004, 0.060),
    "Y": (0.002, 0.004, 0.042),
    "X": (-0.010, 0.000, 0.052),
    "trigger": (0.000, -0.030, 0.020),
    "grip": (0.016, -0.045, 0.065),
}
ANCHORS_M = {"left": LEFT_ANCHORS_M, "right": RIGHT_ANCHORS_M}
BUTTON_NAMES = {"stick": "Stick", "stickClick": "Stick click", "A": "A", "B": "B", "X": "X", "Y": "Y",
                "trigger": "Trigger", "grip": "Grip", "menu": "Menu"}


def remoteLabels(state):
    left, right = [], []
    left.append(("menu", "close menu" if state.menuOpen else "menu"))
    left.append(("stick", "move in menu, right picks" if state.menuOpen else "turn bundle"))
    if state.menuOpen and state.browserOpen:
        left.append(("stickClick", "confirm"))
    elif state.sliceShown and not state.menuOpen:
        left.append(("stickClick", "face slice"))
    if state.tool:
        left.append(("Y", "grow tool"))
    if state.menuOpen and state.browserOpen:
        left.append(("X", "close explorer"))
    elif state.tool:
        left.append(("X", "shrink tool, with A held: undo"))
    else:
        left.append(("X", "with A held: undo"))
    if state.sliceShown:
        left.append(("trigger", "slice down"))
    left.append(("grip", "cycle tool, held + stick: roll"))

    right.append(("stick", "fly"))
    right.append(("stickClick", "recentre"))
    if state.tool:
        right.append(("B", "apply cut"))
    if state.keyboardOpen:
        right.append(("A", "type key"))
    if state.menuOpen:
        right.append(("trigger", "pick row" + (", away: slice up" if state.sliceShown else "")))
    elif state.sliceShown:
        right.append(("trigger", "slice up"))
    if state.tool:
        right.append(("grip", "red / green"))
    return {"left": left, "right": right}


def handCards(state):
    left = ["Pinch: close menu" if state.menuOpen else "Pinch: menu", "Both pinches: zoom, turn, move"]
    right = []
    if state.menuOpen:
        right.append("Point + pinch: pick row")
    right.append("Pinch: pin fiber")
    right.append("Hold pinch: recentre")
    if state.sliceShown:
        right.append("Pinch + circles: slice")
    return {"left": left, "right": right}


def columnLayout(side, labels):
    anchors = ANCHORS_M[side]
    direction = -1.0 if side == "left" else 1.0
    placed = []
    for row, (button, text) in enumerate(labels):
        line = f"{BUTTON_NAMES[button]}: {text}"
        width = len(line) * CHAR_M + 2 * PAD_M
        y = COLUMN_TOP_Y_M - row * ROW_M
        nearX = direction * COLUMN_X_M
        centreX = nearX + direction * width / 2.0
        placed.append({"text": line, "width": width, "centre": (centreX, y, 0.0),
                       "near": (nearX, y, 0.0), "anchor": anchors[button]})
    return placed


def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return None if n < 1e-9 else [c / n for c in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def headAxes(head):
    axes = []
    for c in range(3):
        axis = _unit([head.GetElement(r, c) for r in range(3)])
        if axis is None:
            return None
        axes.append(axis)
    return axes


def viewMatrix(centre, head, scale, matrix):
    axes = headAxes(head)
    if axes is None:
        return False
    for r in range(3):
        for c in range(3):
            matrix.SetElement(r, c, axes[c][r] * scale)
        matrix.SetElement(r, 3, centre[r])
    matrix.Modified()
    return True


def poseMatrix(pose, scale, matrix):
    for c in range(3):
        axis = _unit([pose.GetElement(r, c) for r in range(3)])
        if axis is None:
            return False
        for r in range(3):
            matrix.SetElement(r, c, axis[r] * scale)
    for r in range(3):
        matrix.SetElement(r, 3, pose.GetElement(r, 3))
    matrix.Modified()
    return True


def poseToWorld(pose, local, scale):
    axes = headAxes(pose)
    if axes is None:
        return None
    return [pose.GetElement(r, 3) + sum(axes[c][r] * local[c] for c in range(3)) * scale for r in range(3)]


def worldToView(point, origin, axes, scale):
    d = [point[i] - origin[i] for i in range(3)]
    return [sum(axes[c][i] * d[i] for i in range(3)) / scale for c in range(3)]


class _Label:
    def __init__(self, matrix):
        self.box = vtk.vtkCubeSource()
        self.box.SetZLength(0.001)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(self.box.GetOutputPort())
        self.background = vtk.vtkActor()
        self.background.SetMapper(mapper)
        prop = self.background.GetProperty()
        prop.SetColor(*BACKGROUND)
        prop.SetOpacity(BACKGROUND_OPACITY)
        prop.SetAmbient(1.0)
        prop.SetDiffuse(0.0)
        self.text = vtk.vtkTextActor3D()
        textProp = self.text.GetTextProperty()
        textProp.SetFontSize(FONT_PX)
        textProp.SetColor(*TEXT)
        textProp.BoldOn()
        textProp.SetVerticalJustificationToCentered()
        self.text.SetScale(TEXT_M / FONT_PX)
        self.actors = [self.background, self.text]
        for actor in self.actors:
            actor.PickableOff()
            actor.SetUserMatrix(matrix)
            actor.SetVisibility(False)

    def show(self, text, left, centreY, width, z):
        self.box.SetXLength(width)
        self.box.SetYLength(ROW_M * 0.9)
        self.box.SetCenter(left + width / 2.0, centreY, z - 0.0006)
        self.text.SetInput(text)
        self.text.SetPosition(left + PAD_M, centreY, z)
        for actor in self.actors:
            actor.SetVisibility(True)

    def hide(self):
        for actor in self.actors:
            actor.SetVisibility(False)


class _Group:
    def __init__(self):
        self.matrix = vtk.vtkMatrix4x4()
        self.labels = [_Label(self.matrix) for _ in range(POOL)]
        self.leaderPoints = vtk.vtkPoints()
        self.leaderData = vtk.vtkPolyData()
        self.leaderData.SetPoints(self.leaderPoints)
        self.leaderData.SetLines(vtk.vtkCellArray())
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(self.leaderData)
        self.leaders = vtk.vtkActor()
        self.leaders.SetMapper(mapper)
        prop = self.leaders.GetProperty()
        prop.SetColor(*LEADER)
        prop.SetLineWidth(LEADER_PX)
        prop.SetAmbient(1.0)
        prop.SetDiffuse(0.0)
        self.leaders.PickableOff()
        self.leaders.SetUserMatrix(self.matrix)
        self.leaders.SetVisibility(False)
        self.actors = [self.leaders] + [a for label in self.labels for a in label.actors]
        self.content = None
        self.visible = False
        self.anchors = []

    def setColumn(self, side, labels):
        if self.content == ("column", side, tuple(labels)):
            return
        self.content = ("column", side, tuple(labels))
        placed = columnLayout(side, labels)[:POOL]
        self.anchors = [item["anchor"] for item in placed]
        points = vtk.vtkPoints()
        lines = vtk.vtkCellArray()
        for i, label in enumerate(self.labels):
            if i >= len(placed):
                label.hide()
                continue
            item = placed[i]
            left = item["centre"][0] - item["width"] / 2.0
            label.show(item["text"], left, item["centre"][1], item["width"], item["centre"][2])
            a = points.InsertNextPoint(*item["near"])
            b = points.InsertNextPoint(*item["anchor"])
            lines.InsertNextCell(2, [a, b])
        self.leaderData.SetPoints(points)
        self.leaderData.SetLines(lines)
        self.leaderData.Modified()
        self.leaders.SetVisibility(self.visible)

    def setCard(self, lines):
        if self.content == ("card", tuple(lines)):
            return
        self.content = ("card", tuple(lines))
        width = max(len(line) for line in lines) * CHAR_M + 2 * PAD_M
        top = (len(lines) - 1) * ROW_M / 2.0
        for i, label in enumerate(self.labels):
            if i < len(lines):
                label.show(lines[i], -width / 2.0, top - i * ROW_M, width, 0.0)
            else:
                label.hide()
        self.anchors = []
        self.leaderData.SetLines(vtk.vtkCellArray())
        self.leaderData.Modified()
        self.leaders.SetVisibility(False)

    def placeLeaderEnds(self, pose, origin, axes, scale):
        points = self.leaderData.GetPoints()
        for i, anchor in enumerate(self.anchors):
            world = poseToWorld(pose, anchor, scale)
            if world is None:
                return
            points.SetPoint(2 * i + 1, *worldToView(world, origin, axes, scale))
        points.Modified()
        self.leaderData.Modified()

    def setVisible(self, visible, leaders):
        self.visible = visible
        self.leaders.SetVisibility(visible and leaders)
        for label in self.labels:
            shown = visible and label.text.GetInput() and self._inUse(label)
            for actor in label.actors:
                actor.SetVisibility(bool(shown))

    def _inUse(self, label):
        content = self.content
        if content is None:
            return False
        count = len(content[2]) if content[0] == "column" else len(content[1])
        return self.labels.index(label) < min(count, POOL)


class CommandHints:
    def __init__(self):
        self.groups = {side: _Group() for side in ("left", "right")}
        self.renderer = None
        self.kind = REMOTES

    def attach(self, renderer):
        if self.renderer is renderer:
            return
        self.detach()
        for group in self.groups.values():
            for actor in group.actors:
                renderer.AddViewProp(actor)
        self.renderer = renderer

    def detach(self):
        if self.renderer is None:
            return
        for group in self.groups.values():
            for actor in group.actors:
                self.renderer.RemoveViewProp(actor)
        self.renderer = None

    def hide(self):
        for group in self.groups.values():
            group.setVisible(False, False)

    def update(self, state, poses, head, worldPerMeter):
        axes = headAxes(head)
        if axes is None:
            self.hide()
            return
        eye = [head.GetElement(r, 3) for r in range(3)]
        up = axes[1]
        if self.kind == REMOTES:
            content = remoteLabels(state)
        else:
            content = handCards(state)
        for side, group in self.groups.items():
            pose = poses.get(side)
            if pose is None:
                group.setVisible(False, False)
                continue
            if self.kind == REMOTES:
                group.setColumn(side, content[side])
                origin = poseToWorld(pose, (0.0, 0.0, COLUMN_Z_M), worldPerMeter)
                placed = origin is not None and viewMatrix(origin, head, worldPerMeter, group.matrix)
                if placed:
                    group.placeLeaderEnds(pose, origin, axes, worldPerMeter)
            else:
                group.setCard(content[side])
                hand = [pose.GetElement(r, 3) for r in range(3)]
                towardEye = _unit([eye[i] - hand[i] for i in range(3)]) or [0.0, 0.0, 0.0]
                centre = [hand[i] + (up[i] * CARD_ABOVE_M + towardEye[i] * CARD_TOWARD_EYE_M) * worldPerMeter
                          for i in range(3)]
                placed = viewMatrix(centre, head, worldPerMeter, group.matrix)
            group.setVisible(placed, self.kind == REMOTES)
