import time

import vtk

from TractVRV1Lib.vr_menu import (MENU_BACKGROUND, MENU_HIGHLIGHT, MENU_TAB_CHANGES, MENU_TAB_OFF, MENU_TEXT,
                                  MENU_TEXT_FONT_PX, MENU_TITLE_TEXT, _box)

KEY_M = 0.03
KEY_GAP_M = 0.004
KEY_TEXT_M = 0.014
FIELD_TEXT_M = 0.016
MARGIN_M = 0.01
KEY_COLOR = (0.22, 0.22, 0.25)
RAY_COLOR = (0.9, 0.9, 1.0)
RAY_LENGTH_M = 0.8
RAY_WIDTH_PX = 3.0
NAME_MAX_CHARS = 60
FLASH_S = 0.15
FLASH_COLOR = MENU_TAB_CHANGES
BACK, CAPS, CLEAR, CANCEL, DONE = "Back", "Caps", "Clear", "Cancel", "Done"
ROWS = (
    tuple((c, 1.0) for c in "1234567890-"),
    tuple((c, 1.0) for c in "qwertyuiop_"),
    tuple((c, 1.0) for c in "asdfghjkl") + ((BACK, 2.0),),
    ((CAPS, 1.5),) + tuple((c, 1.0) for c in "zxcvbnm") + ((CLEAR, 2.5),),
    ((CANCEL, 3.0), (" ", 5.0), (DONE, 3.0)),
)
ROW_UNITS = 11.0
SPECIAL_COLORS = {DONE: MENU_TAB_CHANGES, CANCEL: MENU_TAB_OFF}
PC_KEYBOARD_HINT = "PC keyboard: Enter saves, Esc cancels"


def layout():
    pitch = KEY_M + KEY_GAP_M
    width = ROW_UNITS * pitch - KEY_GAP_M
    rows = len(ROWS) + 1
    height = rows * pitch - KEY_GAP_M
    keys = []
    for r, row in enumerate(ROWS):
        y = height / 2.0 - (r + 1.5) * pitch + KEY_GAP_M / 2.0
        x = -width / 2.0
        for label, units in row:
            w = units * pitch - KEY_GAP_M
            if label != " ":
                keys.append((label, x + w / 2.0, y, w, KEY_M))
            x += units * pitch
    return keys, width + 2 * MARGIN_M, height + 2 * MARGIN_M, height / 2.0 - pitch / 2.0 + KEY_GAP_M / 2.0


def keyAt(keys, x, y):
    for label, cx, cy, w, h in keys:
        if abs(x - cx) <= w / 2.0 + KEY_GAP_M / 2.0 and abs(y - cy) <= h / 2.0 + KEY_GAP_M / 2.0:
            return label
    return None


class NameEditor:
    def __init__(self, text):
        self.text = text or ""
        self.caps = False

    def press(self, key):
        if key == DONE:
            return DONE
        if key == CANCEL:
            return CANCEL
        if key == BACK:
            self.text = self.text[:-1]
        elif key == CLEAR:
            self.text = ""
        elif key == CAPS:
            self.caps = not self.caps
        elif key and len(self.text) < NAME_MAX_CHARS:
            self.text += key.upper() if self.caps else key
        return None


class VRKeyboard:
    def __init__(self):
        self.keys, self.width, self.height, self.fieldY = layout()
        self.matrix = vtk.vtkMatrix4x4()
        self.renderer = None
        self.editor = None
        self.hovered = None
        self.background, _ = _box(self.width, self.height, 0.004, (0.0, 0.0, -0.002), MENU_BACKGROUND)
        self.hoverBar, self._hoverSource = _box(KEY_M, KEY_M, 0.001, (0.0, 0.0, 0.0012), MENU_HIGHLIGHT)
        self.hoverBar.SetVisibility(False)
        self.keyActors = {}
        self.keyBoxes = {}
        self.flashed = None
        self._flashUntil = 0.0
        actors = [self.background, self.hoverBar]
        for label, cx, cy, w, h in self.keys:
            box, _ = _box(w, h, 0.002, (cx, cy, 0.0), KEY_COLOR)
            self.keyBoxes[label] = box
            text = _keyText(label, cx, cy, SPECIAL_COLORS.get(label, MENU_TEXT), KEY_TEXT_M)
            self.keyActors[label] = text
            actors += [box, text]
        self.field = _keyText("", -self.width / 2.0 + MARGIN_M, self.fieldY, MENU_TITLE_TEXT, FIELD_TEXT_M, centred=False)
        pitch = KEY_M + KEY_GAP_M
        self.fieldOnly = False
        self.fieldHeight = 2 * pitch - KEY_GAP_M + 2 * MARGIN_M
        self.fieldBackground, _ = _box(self.width, self.fieldHeight, 0.004, (0.0, self.fieldY - pitch / 2.0, -0.002),
                                       MENU_BACKGROUND)
        self.hint = _keyText(PC_KEYBOARD_HINT, -self.width / 2.0 + MARGIN_M, self.fieldY - pitch, MENU_TEXT, KEY_TEXT_M,
                             centred=False)
        self.fieldBackground.SetVisibility(False)
        self.hint.SetVisibility(False)
        self._placement = None
        actors += [self.field, self.fieldBackground, self.hint]
        for actor in actors:
            actor.SetUserMatrix(self.matrix)
        self.actors = actors
        self._rayPoints = vtk.vtkPoints()
        self._rayPoints.SetNumberOfPoints(2)
        line = vtk.vtkCellArray()
        line.InsertNextCell(2, [0, 1])
        rayData = vtk.vtkPolyData()
        rayData.SetPoints(self._rayPoints)
        rayData.SetLines(line)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(rayData)
        self.ray = vtk.vtkActor()
        self.ray.SetMapper(mapper)
        self.ray.GetProperty().SetColor(*RAY_COLOR)
        self.ray.GetProperty().SetLineWidth(RAY_WIDTH_PX)
        self.ray.GetProperty().SetAmbient(1.0)
        self.ray.GetProperty().SetDiffuse(0.0)
        self.ray.PickableOff()
        self._rayData = rayData

    @property
    def isOpen(self):
        return self.renderer is not None

    def open(self, renderer, text):
        self.close()
        self.editor = NameEditor(text)
        self.renderer = renderer
        for actor in self.actors + [self.ray]:
            renderer.AddViewProp(actor)
        self.ray.SetVisibility(False)
        self._showText()

    def close(self):
        if self.renderer is not None:
            for actor in self.actors + [self.ray]:
                self.renderer.RemoveViewProp(actor)
        self.renderer = None
        self.hovered = None
        self.hoverBar.SetVisibility(False)
        self._endFlash()

    def showFieldOnly(self, on):
        self.fieldOnly = on
        for actor in [self.background] + list(self.keyBoxes.values()) + list(self.keyActors.values()):
            actor.SetVisibility(not on)
        self.fieldBackground.SetVisibility(on)
        self.hint.SetVisibility(on)
        if on:
            self.hovered = None
            self.hoverBar.SetVisibility(False)
            self.ray.SetVisibility(False)
        if self._placement is not None:
            self.placeAbove(*self._placement)

    def placeAbove(self, pose, bottomY):
        self._placement = (pose, bottomY)
        if self.fieldOnly:
            pitch = KEY_M + KEY_GAP_M
            self.place(pose, bottomY + self.fieldHeight / 2.0 - (self.fieldY - pitch / 2.0))
        else:
            self.place(pose, bottomY + self.height / 2.0)

    def place(self, pose, centreY):
        offset = vtk.vtkMatrix4x4()
        offset.SetElement(1, 3, centreY)
        vtk.vtkMatrix4x4.Multiply4x4(pose, offset, self.matrix)
        self.matrix.Modified()

    def point(self, origin, direction, worldPerMeter):
        if self.fieldOnly:
            self.ray.SetVisibility(False)
            return None
        toLocal = vtk.vtkMatrix4x4()
        vtk.vtkMatrix4x4.Invert(self.matrix, toLocal)
        o = toLocal.MultiplyPoint(tuple(origin) + (1.0,))
        tip = [origin[i] + direction[i] for i in range(3)]
        t = toLocal.MultiplyPoint(tuple(tip) + (1.0,))
        d = [t[i] - o[i] for i in range(3)]
        hit, length = None, RAY_LENGTH_M * worldPerMeter
        if d[2] < 0.0 and o[2] > 0.0:
            s = -o[2] / d[2]
            hx, hy = o[0] + s * d[0], o[1] + s * d[1]
            if abs(hx) <= self.width / 2.0 and abs(hy) <= self.height / 2.0:
                hit = keyAt(self.keys, hx, hy)
                length = s * sum(c * c for c in direction) ** 0.5
        self._setHover(hit)
        if self.flashed is not None and time.monotonic() >= self._flashUntil:
            self._endFlash()
        norm = sum(c * c for c in direction) ** 0.5 or 1.0
        end = [origin[i] + direction[i] / norm * length for i in range(3)]
        self._rayPoints.SetPoint(0, origin)
        self._rayPoints.SetPoint(1, end)
        self._rayPoints.Modified()
        self._rayData.Modified()
        self.ray.SetVisibility(True)
        return hit

    def press(self, key=None):
        key = key or self.hovered
        if self.editor is None or key is None:
            return None
        result = self.editor.press(key)
        self._showText()
        self._endFlash()
        self.flashed = key if key in self.keyBoxes else key.lower() if key.lower() in self.keyBoxes else None
        self._flashUntil = time.monotonic() + FLASH_S
        if self.flashed is not None:
            self.keyBoxes[self.flashed].GetProperty().SetColor(*FLASH_COLOR)
        self.hoverBar.SetVisibility(False)
        return result

    def text(self):
        return self.editor.text if self.editor is not None else ""

    def _endFlash(self):
        if self.flashed is not None:
            self.keyBoxes[self.flashed].GetProperty().SetColor(*KEY_COLOR)
        self.flashed = None

    def _setHover(self, label):
        self.hovered = label
        if label is None or label == self.flashed:
            self.hoverBar.SetVisibility(False)
            return
        for key, cx, cy, w, h in self.keys:
            if key == label:
                self._hoverSource.SetXLength(w)
                self._hoverSource.SetCenter(cx, cy, 0.0012)
                self.hoverBar.SetVisibility(True)
                return

    def _showText(self):
        caps = self.editor is not None and self.editor.caps
        for label, actor in self.keyActors.items():
            if len(label) == 1:
                actor.SetInput(label.upper() if caps else label)
        self.keyActors[CAPS].GetTextProperty().SetColor(*(MENU_TAB_CHANGES if caps else MENU_TEXT))
        self.field.SetInput(f"Name: {self.text()}_")


def _keyText(label, x, y, color, size, centred=True):
    actor = vtk.vtkTextActor3D()
    prop = actor.GetTextProperty()
    prop.SetFontSize(MENU_TEXT_FONT_PX)
    prop.SetColor(*color)
    prop.SetVerticalJustificationToCentered()
    if centred:
        prop.SetJustificationToCentered()
    actor.SetScale(size / MENU_TEXT_FONT_PX)
    actor.SetInput(label)
    actor.SetPosition(x, y, 0.002)
    actor.PickableOff()
    return actor
