import math

import vtk

MENU_MAIN_ROWS = ("MRI", "Structures", "Passthrough")
MENU_MRI_ROWS = ("Off", "Coronal", "Sagittal", "Axial")
MENU_GAP_ABOVE_HAND_M = 0.04
MENU_WIDTH_M = 0.14
MENU_SUB_WIDTH_M = 0.10
MENU_SUB_GAP_M = 0.006
MENU_ROW_M = 0.022
MENU_TEXT_M = 0.012
MENU_TEXT_FONT_PX = 48
MENU_BACKGROUND = (0.12, 0.12, 0.14)
MENU_HIGHLIGHT = (0.15, 0.35, 0.75)
MENU_TEXT = (1.0, 1.0, 1.0)
MENU_TITLE_TEXT = (1.0, 0.85, 0.3)


def _box(width, height, depth, center, color):
    source = vtk.vtkCubeSource()
    source.SetXLength(width)
    source.SetYLength(height)
    source.SetZLength(depth)
    source.SetCenter(center)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(source.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().SetAmbient(1.0)
    actor.GetProperty().SetDiffuse(0.0)
    actor.PickableOff()
    return actor, source


def _text(position, color):
    actor = vtk.vtkTextActor3D()
    prop = actor.GetTextProperty()
    prop.SetFontSize(MENU_TEXT_FONT_PX)
    prop.SetColor(*color)
    prop.SetVerticalJustificationToCentered()
    actor.SetScale(MENU_TEXT_M / MENU_TEXT_FONT_PX)
    actor.SetPosition(position)
    actor.PickableOff()
    return actor


class _Panel:
    def __init__(self, width, maxRows):
        self.width = width
        self.highlight = 0
        self.rowCount = 0
        self.height = 0.0
        self.matrix = vtk.vtkMatrix4x4()
        self._left = -width / 2.0 + 0.008
        self.background, self._backgroundSource = _box(
            width, MENU_ROW_M, 0.004, (0.0, 0.0, -0.002), MENU_BACKGROUND)
        self.highlightBar, self._highlightSource = _box(
            width - 0.006, MENU_ROW_M * 0.9, 0.001, (0.0, 0.0, 0.0005), MENU_HIGHLIGHT)
        self.title = _text((self._left, 0.0, 0.002), MENU_TITLE_TEXT)
        self.rows = [_text((self._left, 0.0, 0.002), MENU_TEXT) for _ in range(maxRows)]
        self.actors = [self.background, self.highlightBar, self.title] + self.rows
        for actor in self.actors:
            actor.SetUserMatrix(self.matrix)

    def _rowY(self, row):
        return self.height / 2.0 - (row + 0.5) * MENU_ROW_M

    def setLabels(self, title, rows):
        self.rowCount = len(rows)
        self.height = (self.rowCount + 1) * MENU_ROW_M
        self._backgroundSource.SetYLength(self.height)
        self.title.SetInput(title)
        self.title.SetPosition(self._left, self._rowY(0), 0.002)
        for i, actor in enumerate(self.rows):
            shown = i < self.rowCount
            actor.SetVisibility(shown)
            actor.SetInput(rows[i] if shown else "")
            actor.SetPosition(self._left, self._rowY(i + 1), 0.002)
        self.setHighlight(self.highlight)

    def setHighlight(self, row):
        self.highlight = row % self.rowCount
        self._highlightSource.SetCenter(0.0, self._rowY(self.highlight + 1), 0.0005)


class VRMenu:
    def __init__(self):
        self.isOpen = False
        self.subOpen = False
        self.pose = vtk.vtkMatrix4x4()
        self.main = _Panel(MENU_WIDTH_M, len(MENU_MAIN_ROWS))
        self.sub = _Panel(MENU_SUB_WIDTH_M, len(MENU_MRI_ROWS))
        self.renderer = None
        self.main.setLabels("", MENU_MAIN_ROWS)
        self.sub.setLabels("", MENU_MRI_ROWS)

    @property
    def active(self):
        return self.sub if self.subOpen else self.main

    def move(self, step):
        self.active.setHighlight(self.active.highlight + step)

    def open(self, renderer):
        self.close()
        for actor in self.main.actors:
            renderer.AddViewProp(actor)
        self.renderer = renderer
        self.isOpen = True

    def openSub(self, highlight):
        self.sub.setHighlight(highlight)
        if self.renderer is not None and not self.subOpen:
            for actor in self.sub.actors:
                self.renderer.AddViewProp(actor)
        self.subOpen = True
        self._layout()

    def closeSub(self):
        if self.renderer is not None and self.subOpen:
            for actor in self.sub.actors:
                self.renderer.RemoveViewProp(actor)
        self.subOpen = False

    def close(self):
        self.closeSub()
        if self.renderer is not None:
            for actor in self.main.actors:
                self.renderer.RemoveViewProp(actor)
        self.renderer = None
        self.isOpen = False

    def place(self, handWorld, headWorld, upWorld, worldPerMeter):
        above = MENU_GAP_ABOVE_HAND_M + self.main.height / 2.0
        center = [handWorld[i] + upWorld[i] * above * worldPerMeter for i in range(3)]
        toHead = [headWorld[i] - center[i] for i in range(3)]
        length = math.sqrt(sum(c * c for c in toHead))
        if length < 1e-6:
            return
        z = [c / length for c in toHead]
        x = [upWorld[1] * z[2] - upWorld[2] * z[1], upWorld[2] * z[0] - upWorld[0] * z[2], upWorld[0] * z[1] - upWorld[1] * z[0]]
        xLength = math.sqrt(sum(c * c for c in x))
        if xLength < 1e-6:
            return
        x = [c / xLength for c in x]
        y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
        for r in range(3):
            self.pose.SetElement(r, 0, x[r] * worldPerMeter)
            self.pose.SetElement(r, 1, y[r] * worldPerMeter)
            self.pose.SetElement(r, 2, z[r] * worldPerMeter)
            self.pose.SetElement(r, 3, center[r])
        self._layout()

    def _layout(self):
        self.main.matrix.DeepCopy(self.pose)
        self.main.matrix.Modified()
        offset = vtk.vtkMatrix4x4()
        offset.SetElement(0, 3, (self.main.width + self.sub.width) / 2.0 + MENU_SUB_GAP_M)
        offset.SetElement(1, 3, (self.main.height - self.sub.height) / 2.0)
        vtk.vtkMatrix4x4.Multiply4x4(self.pose, offset, self.sub.matrix)
        self.sub.matrix.Modified()
