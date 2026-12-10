import math

import vtk

MENU_MAIN_ROWS = ("MRI", "Structures", "Mode")
MENU_MRI_ROWS = ("Off", "Coronal", "Sagittal", "Axial")
MENU_MAX_ROWS = max(len(MENU_MAIN_ROWS), len(MENU_MRI_ROWS))
MENU_GAP_ABOVE_HAND_M = 0.02
MENU_WIDTH_M = 0.14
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


class VRMenu:
    def __init__(self):
        self.isOpen = False
        self.highlight = 0
        self.rowCount = 0
        self.height = 0.0
        self.pose = vtk.vtkMatrix4x4()
        self._left = -MENU_WIDTH_M / 2.0 + 0.008
        self.background, self._backgroundSource = _box(
            MENU_WIDTH_M, MENU_ROW_M, 0.004, (0.0, 0.0, -0.002), MENU_BACKGROUND)
        self.highlightBar, self._highlightSource = _box(
            MENU_WIDTH_M - 0.006, MENU_ROW_M * 0.9, 0.001, (0.0, 0.0, 0.0005), MENU_HIGHLIGHT)
        self.title = _text((self._left, 0.0, 0.002), MENU_TITLE_TEXT)
        self.rows = [_text((self._left, 0.0, 0.002), MENU_TEXT) for _ in range(MENU_MAX_ROWS)]
        self.actors = [self.background, self.highlightBar, self.title] + self.rows
        for actor in self.actors:
            actor.SetUserMatrix(self.pose)
        self.renderer = None
        self.setLabels("", MENU_MAIN_ROWS)
        self.setHighlight(0)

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

    def move(self, step):
        self.setHighlight(self.highlight + step)

    def open(self, renderer):
        self.close()
        for actor in self.actors:
            renderer.AddViewProp(actor)
        self.renderer = renderer
        self.isOpen = True

    def close(self):
        if self.renderer is not None:
            for actor in self.actors:
                self.renderer.RemoveViewProp(actor)
        self.renderer = None
        self.isOpen = False

    def place(self, handWorld, headWorld, upWorld, worldPerMeter):
        above = MENU_GAP_ABOVE_HAND_M + self.height / 2.0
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
        self.pose.Modified()
