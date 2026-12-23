import math
from collections import namedtuple

import vtk

from TractVRV1Lib import menu_page

MENU_MAIN_ROWS = ("MRI", "Structures", "Surfaces", "Tool features", "Fiber features", "Passthrough", "Input mode", "Load", "Save fiber bundle", "Voice commands", "Hints", "Stop session")
MENU_KEYS_ROW = "Keyboard+Mouse keys"
MENU_WIDTH_M = 0.19
MENU_SUB_WIDTHS_M = {"MRI": 0.17, "Structures": 0.24, "Surfaces": 0.17, "Save fiber bundle": 0.27, "Load": 0.27, "Tool features": 0.19, "Fiber features": 0.18, "Voice commands": 0.34, MENU_KEYS_ROW: 0.30}
MENU_SUB_VISIBLE_ROWS = {"MRI": 2, "Structures": 12, "Surfaces": 5, "Save fiber bundle": 3, "Load": 2, "Tool features": 6, "Fiber features": 5, "Voice commands": 10, MENU_KEYS_ROW: 12}
MENU_DETAIL_VISIBLE_ROWS = {"Fiber features": 5, "Load": 12, "Save fiber bundle": 12}
MENU_DETAIL_WIDTHS_M = {"Load": 0.34, "Save fiber bundle": 0.34}
MENU_FOOTER_SCALE = 0.8
MENU_DETAIL_Z_M = 0.005
MENU_FADED_OPACITY = 0.5
MENU_SUB_GAP_M = 0.006
MENU_ROW_M = 0.0264
MENU_TEXT_M = 0.012
MENU_TEXT_FONT_PX = 48
MENU_BACKGROUND = (0.12, 0.12, 0.14)
MENU_HIGHLIGHT = (0.15, 0.35, 0.75)
MENU_TEXT = (1.0, 1.0, 1.0)
MENU_TEXT_OFF = (0.6, 0.6, 0.6)
MENU_BAND = (0.3, 0.3, 0.32)
MENU_TITLE_TEXT = (1.0, 0.85, 0.3)
MENU_DIVIDER = (0.6, 0.6, 0.62)
MENU_DIVIDER_M = 0.0008
MENU_HIGHLIGHT_INSET_M = 0.003
MENU_TAB_WIDTH_M = 0.008
MENU_RAY_COLOR = (0.9, 0.9, 1.0)
MENU_RAY_LENGTH_M = 1.5
MENU_RAY_WIDTH_PX = 3.0
MENU_BACK_ZONE_M = 0.004
MENU_TAB_FIRE_SEEN_M = 0.005
MENU_TAB_GROW_SEEN_M = 0.03
MENU_TAB_GROW_MAX = 1.3
MENU_TAB_REST_S = 0.1
MENU_PANEL_DEPTH = {"main": 0, "sub": 1, "detail": 2}
MENU_PAGE_Z_M = 0.0018
MENU_TEXT_LEFT_M = 0.008
MENU_VALUE_GAP_M = 0.004
MENU_PLAIN_SUBS = ("Voice commands", MENU_KEYS_ROW)

MenuPoint = namedtuple("MenuPoint", "panel item back upper")
MENU_TAB_INSET_RATIO = 0.2
MENU_TAB_RADIUS_M = 0.002
MENU_TAB_Z_M = 0.0015
MENU_TAB_CONTOUR_Z_M = 0.0017
MENU_TAB_CONTOUR = (1.0, 1.0, 1.0)
MENU_TAB_CONTOUR_PX = 2.0
MENU_TAB_OFF = (0.85, 0.15, 0.15)
MENU_TAB_OPENS = MENU_TITLE_TEXT
MENU_TAB_CHANGES = (0.2, 0.8, 0.3)
MENU_TAB_FEW = (1.0, 0.55, 0.1)
MENU_TAB_BACK = MENU_HIGHLIGHT
MENU_TAB_CLOSES = MENU_BACKGROUND
MENU_ARROW_WIDTH_M = 0.008
MENU_ARROW_HEIGHT_M = 0.006
MENU_ARROW_GAP_M = 0.0015
MENU_ARROW_FROM_TAB_M = 0.012
MENU_ARROW_Z_M = 0.002
EXPLORER_COLOR = MENU_TITLE_TEXT
EXPLORER_CONTOUR_PX = 3.0
EXPLORER_CONTOUR_Z_M = 0.0019
EXPLORER_ICON_RADIUS_M = 0.0055
EXPLORER_ICON_DOT_M = 0.002
EXPLORER_ICON_LINE_PX = 2.0
EXPLORER_ICON_Z_M = 0.002
EXPLORER_WORD_GAP_M = 0.003
EXPLORER_CLOSE_WORD_M = 0.03
EXPLORER_PICK_WORD_M = 0.034
EXPLORER_GROUP_GAP_M = 0.008


def menuCentre(headPos, look, headUp, up, ahead):
    def level(v):
        along = sum(v[i] * up[i] for i in range(3))
        flat = [v[i] - along * up[i] for i in range(3)]
        n = math.sqrt(sum(c * c for c in flat))
        return None if n < 1e-6 else [c / n for c in flat]

    facing = level(look)
    if facing is None:
        lookingDown = sum(look[i] * up[i] for i in range(3)) < 0.0
        facing = level(headUp if lookingDown else [-c for c in headUp])
    if facing is None:
        return None
    return [headPos[i] + facing[i] * ahead for i in range(3)]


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


def _tabOutline(edgeX, direction, height):
    tipX = edgeX + direction * MENU_TAB_WIDTH_M
    tipY = height / 2.0 - height * MENU_TAB_INSET_RATIO
    corners = [(edgeX, -height / 2.0), (tipX, -tipY), (tipX, tipY), (edgeX, height / 2.0)]
    outline = [corners[0]]
    for i in (1, 2):
        corner, before, after = corners[i], corners[i - 1], corners[i + 1]
        ends = []
        for other in (before, after):
            dx, dy = other[0] - corner[0], other[1] - corner[1]
            length = math.hypot(dx, dy)
            ends.append((corner[0] + dx / length * MENU_TAB_RADIUS_M, corner[1] + dy / length * MENU_TAB_RADIUS_M))
        for k in range(7):
            t = k / 6.0
            outline.append(tuple((1 - t) ** 2 * ends[0][j] + 2 * (1 - t) * t * corner[j] + t * t * ends[1][j] for j in range(2)))
    outline.append(corners[3])
    return outline


def _outlinePolyData(outline, z, closedLine):
    points = vtk.vtkPoints()
    for x, y in outline:
        points.InsertNextPoint(x, y, z)
    cells = vtk.vtkCellArray()
    if closedLine:
        cell = vtk.vtkPolyLine()
        ids = list(range(len(outline))) + [0]
    else:
        cell = vtk.vtkPolygon()
        ids = list(range(len(outline)))
    cell.GetPointIds().SetNumberOfIds(len(ids))
    for i, pointId in enumerate(ids):
        cell.GetPointIds().SetId(i, pointId)
    cells.InsertNextCell(cell)
    polyData = vtk.vtkPolyData()
    polyData.SetPoints(points)
    if closedLine:
        polyData.SetLines(cells)
    else:
        polyData.SetPolys(cells)
    return polyData


def _flatActor(polyData, color):
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(polyData)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetAmbient(1.0)
    prop.SetDiffuse(0.0)
    actor.PickableOff()
    return actor


def _disc(radius, center, z, color, filled):
    source = vtk.vtkRegularPolygonSource()
    source.SetNumberOfSides(32)
    source.SetRadius(radius)
    source.SetCenter(center[0], center[1], z)
    source.SetGeneratePolygon(filled)
    source.SetGeneratePolyline(not filled)
    source.Update()
    actor = _flatActor(source.GetOutput(), color)
    actor.GetProperty().SetLineWidth(EXPLORER_ICON_LINE_PX)
    return actor


def _cross(center, half, z, color):
    cx, cy = center
    points = vtk.vtkPoints()
    for x, y in ((cx - half, cy - half), (cx + half, cy + half), (cx - half, cy + half), (cx + half, cy - half)):
        points.InsertNextPoint(x, y, z)
    lines = vtk.vtkCellArray()
    lines.InsertNextCell(2, [0, 1])
    lines.InsertNextCell(2, [2, 3])
    polyData = vtk.vtkPolyData()
    polyData.SetPoints(points)
    polyData.SetLines(lines)
    actor = _flatActor(polyData, color)
    actor.GetProperty().SetLineWidth(EXPLORER_ICON_LINE_PX)
    return actor



class TabCross:
    def __init__(self, seenPerLocal=1.0):
        self.fireM = MENU_TAB_FIRE_SEEN_M / seenPerLocal
        self.growM = MENU_TAB_GROW_SEEN_M / seenPerLocal
        self.reset()

    def reset(self):
        self.panel = None
        self.row = None
        self.armed = False
        self._since = None
        self._rested = None

    def update(self, panelName, hit, halfWidth, halfHeight, row=None, now=0.0):
        if panelName != self.panel:
            self.reset()
            self.panel = panelName
        if hit is None:
            self.reset()
            self.panel = panelName
            return None, (1.0, 1.0), None
        x, y = hit
        inside = abs(x) <= halfWidth and abs(y) <= halfHeight
        if row != self.row:
            self.row = row
            self.armed = False
            self._since = None
        if abs(y) > halfHeight:
            self.armed = False
            self._since = None
            self._rested = None
        elif inside:
            if self._since is None:
                self._since = now
            self._rested = now - self._since
            if self._rested >= MENU_TAB_REST_S - 1e-9:
                self.armed = True
        else:
            self._since = None
        past = not inside and abs(y) <= halfHeight and abs(x) >= halfWidth + self.fireM - 1e-12
        side = "left" if x < 0 else "right"
        if not self.armed:
            blocked = None
            if past and self._rested is not None:
                blocked = (side, self._rested)
                self._rested = None
            return None, (1.0, 1.0), blocked
        if past:
            self.armed = False
            self._rested = None
            return side, (1.0, 1.0), None
        grow = []
        for sign in (-1.0, 1.0):
            t = (sign * x - halfWidth + self.growM) / (self.growM + self.fireM)
            grow.append(1.0 + (MENU_TAB_GROW_MAX - 1.0) * min(max(t, 0.0), 1.0))
        return None, tuple(grow), None


def backTarget(point, activeName, highlights):
    if point is None or point.item is None or point.panel not in MENU_PANEL_DEPTH:
        return None
    if MENU_PANEL_DEPTH[point.panel] >= MENU_PANEL_DEPTH[activeName]:
        return None
    if point.item == highlights.get(point.panel):
        return None
    return (point.panel, point.item)


class _ExplorerMarks:
    def __init__(self, width):
        self._contourPoints = vtk.vtkPoints()
        self._contourPoints.SetNumberOfPoints(4)
        ring = vtk.vtkCellArray()
        ring.InsertNextCell(5, [0, 1, 2, 3, 0])
        self._contourData = vtk.vtkPolyData()
        self._contourData.SetPoints(self._contourPoints)
        self._contourData.SetLines(ring)
        self.contour = _flatActor(self._contourData, EXPLORER_COLOR)
        self.contour.GetProperty().SetLineWidth(EXPLORER_CONTOUR_PX)
        right = width / 2.0 - MENU_HIGHLIGHT_INSET_M
        closeX = right - EXPLORER_CLOSE_WORD_M - EXPLORER_WORD_GAP_M - EXPLORER_ICON_RADIUS_M
        stickX = (closeX - EXPLORER_ICON_RADIUS_M - EXPLORER_GROUP_GAP_M - EXPLORER_PICK_WORD_M
                  - EXPLORER_WORD_GAP_M - EXPLORER_ICON_RADIUS_M)
        self.left = stickX - EXPLORER_ICON_RADIUS_M
        self.icons = [
            _disc(EXPLORER_ICON_RADIUS_M, (stickX, 0.0), EXPLORER_ICON_Z_M, EXPLORER_COLOR, False),
            _disc(EXPLORER_ICON_DOT_M, (stickX, 0.0), EXPLORER_ICON_Z_M, EXPLORER_COLOR, True),
            _disc(EXPLORER_ICON_RADIUS_M, (closeX, 0.0), EXPLORER_ICON_Z_M, EXPLORER_COLOR, True),
            _cross((closeX, 0.0), EXPLORER_ICON_RADIUS_M * 0.45, EXPLORER_ICON_Z_M + 0.0002, MENU_BACKGROUND),
        ]
        wordX = EXPLORER_ICON_RADIUS_M + EXPLORER_WORD_GAP_M
        self.pickText = ""
        self.pickX = stickX + wordX
        self.closeX = closeX + wordX
        self.actors = [self.contour] + self.icons
        self.setVisible(False)

    def setVisible(self, visible):
        for actor in self.actors:
            actor.SetVisibility(visible)

    def visible(self):
        return bool(self.contour.GetVisibility())

    def fit(self, width, height, titleY):
        for i, (x, y) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            self._contourPoints.SetPoint(i, x * width / 2.0, y * height / 2.0, EXPLORER_CONTOUR_Z_M)
        self._contourPoints.Modified()
        self._contourData.Modified()
        for actor in self.actors[1:]:
            position = list(actor.GetPosition())
            actor.SetPosition(position[0], titleY, position[2])


def _arrow(centerX, direction):
    halfWidth = MENU_ARROW_WIDTH_M / 2.0
    base = direction * MENU_ARROW_GAP_M
    tip = base + direction * MENU_ARROW_HEIGHT_M
    outline = [(centerX - halfWidth, base), (centerX + halfWidth, base), (centerX, tip)]
    if direction < 0:
        outline.reverse()
    return _flatActor(_outlinePolyData(outline, MENU_ARROW_Z_M, False), MENU_TEXT)


class _Tab:
    def __init__(self, edgeX, direction, height):
        outline = _tabOutline(edgeX, direction, height)
        self.edgeX = edgeX
        self.scale = 1.0
        self.fill = _flatActor(_outlinePolyData(outline, MENU_TAB_Z_M, False), MENU_BACKGROUND)
        self.contour = _flatActor(_outlinePolyData(outline, MENU_TAB_CONTOUR_Z_M, True), MENU_TAB_CONTOUR)
        self.contour.GetProperty().SetLineWidth(MENU_TAB_CONTOUR_PX)
        self.actors = [self.fill, self.contour]

    def setVisible(self, visible):
        for actor in self.actors:
            actor.SetVisibility(visible)

    def visible(self):
        return bool(self.fill.GetVisibility())

    def setColor(self, color):
        self.fill.GetProperty().SetColor(*color)

    def color(self):
        return self.fill.GetProperty().GetColor()

    def setY(self, y):
        for actor in self.actors:
            actor.SetPosition(0.0, y, 0.0)

    def setScale(self, scale):
        if scale == self.scale:
            return
        self.scale = scale
        for actor in self.actors:
            actor.SetOrigin(self.edgeX, 0.0, 0.0)
            actor.SetScale(scale, scale, 1.0)


class _Panel:
    def __init__(self, width, visibleRows, painter=None, split=False):
        self.width = width
        self.split = split
        self.onPaint = None
        self.titleText = ""
        self.footerText = None
        self._bandStart = 0
        self.visibleRows = visibleRows
        self.highlight = 0
        self.first = 0
        self.items = []
        self.rowCount = 0
        self.height = 0.0
        self.matrix = vtk.vtkMatrix4x4()
        self._left = -width / 2.0 + MENU_TEXT_LEFT_M
        self.page = menu_page.Page(width, MENU_ROW_M, MENU_PAGE_Z_M, painter)
        self.background, self._backgroundSource = _box(
            width, MENU_ROW_M, 0.004, (0.0, 0.0, -0.002), MENU_BACKGROUND)
        self.highlightBar, self._highlightSource = _box(
            width - 2 * MENU_HIGHLIGHT_INSET_M, MENU_ROW_M * 0.9, 0.001, (0.0, 0.0, 0.0005), MENU_HIGHLIGHT)
        self.band, self._bandSource = _box(
            width - 2 * MENU_HIGHLIGHT_INSET_M, MENU_ROW_M * 0.9, 0.0004, (0.0, 0.0, 0.0002), MENU_BAND)
        self.divider, self._dividerSource = _box(
            width - 2 * MENU_HIGHLIGHT_INSET_M, MENU_DIVIDER_M, 0.0002, (0.0, 0.0, 0.0012), MENU_DIVIDER)
        self.colors = []
        self.bandItem = None
        self.pinned = 0
        barEdge = width / 2.0 - MENU_HIGHLIGHT_INSET_M
        self.leftTab = _Tab(-barEdge, 1.0, MENU_ROW_M * 0.9)
        self.rightTab = _Tab(barEdge, -1.0, MENU_ROW_M * 0.9)
        arrowX = barEdge - MENU_TAB_WIDTH_M - MENU_ARROW_FROM_TAB_M
        self.upArrow = _arrow(arrowX, 1.0)
        self.downArrow = _arrow(arrowX, -1.0)
        self.arrows = [self.upArrow, self.downArrow]
        for actor in self.arrows:
            actor.SetVisibility(False)
        self.explorer = _ExplorerMarks(width)
        self.actors = ([self.background, self.band, self.highlightBar, self.divider]
                       + self.leftTab.actors + self.rightTab.actors + self.arrows + self.page.actors
                       + self.explorer.actors)
        for actor in self.actors:
            actor.SetUserMatrix(self.matrix)

    def setOpacity(self, opacity):
        for actor in self.actors:
            actor.GetProperty().SetOpacity(opacity)

    def _rowY(self, row):
        return self.height / 2.0 - (row + 0.5) * MENU_ROW_M

    def _slots(self):
        shown = min(self.rowCount, self.visibleRows)
        pinned = min(self.pinned, shown)
        return list(range(pinned)) + [self.first + k for k in range(shown - pinned)]

    def pointAt(self, x, y):
        slot = int(math.floor((self.height / 2.0 - y) / MENU_ROW_M)) - 1
        slots = self._slots()
        item = slots[slot] if 0 <= slot < len(slots) else None
        back = x <= -self.width / 2.0 + MENU_HIGHLIGHT_INSET_M + MENU_TAB_WIDTH_M + MENU_BACK_ZONE_M
        return item, back, y > self._rowY(slot + 1)

    def shownItems(self):
        return self._slots()

    def scrollEdge(self, item):
        slots = self._slots()
        window = slots[min(self.pinned, len(slots)):]
        if not window:
            return 0
        if item == window[0] and self.first > self.pinned:
            return -1
        if item == window[-1] and self.first + len(window) < self.rowCount:
            return 1
        return 0

    def setLabels(self, title, items, colors=None, bandItem=None, pinned=0, footer=None):
        self.pinned = pinned
        self.items = list(items)
        self.colors = list(colors) if colors else [MENU_TEXT] * len(self.items)
        self.bandItem = bandItem
        self.rowCount = len(self.items)
        shown = min(self.rowCount, self.visibleRows)
        self.height = (shown + 1 + (1 if footer else 0)) * MENU_ROW_M
        self._backgroundSource.SetYLength(self.height)
        self.titleText = title
        self.footerText = footer or None
        self.explorer.fit(self.width, self.height, self._rowY(0))
        self.setHighlight(self.highlight)

    def setArrows(self, visible=True):
        for actor in self.arrows:
            actor.SetVisibility(visible)

    def setHighlight(self, row):
        self.highlight = row % self.rowCount if self.rowCount else 0
        shown = min(self.rowCount, self.visibleRows)
        pinned = min(self.pinned, shown)
        window = shown - pinned
        if self.highlight >= pinned:
            if self.highlight < self.first:
                self.first = self.highlight
            elif self.highlight >= self.first + window:
                self.first = self.highlight - window + 1
        self.first = max(pinned, min(self.first, self.rowCount - window))
        slots = self._slots()
        self._refreshPage(shown, pinned, window)
        bandShown = self.bandItem is not None and self.bandItem in slots
        self.band.SetVisibility(bandShown)
        if bandShown:
            self._bandSource.SetCenter(0.0, self._rowY(slots.index(self.bandItem) + 1), 0.0002)
        self.divider.SetVisibility(pinned > 0)
        if pinned:
            self._dividerSource.SetCenter(0.0, self._rowY(pinned + 1) + MENU_ROW_M / 2.0, 0.0012)
        y = self._rowY((slots.index(self.highlight) if self.highlight in slots else 0) + 1)
        self._highlightSource.SetCenter(0.0, y, 0.0005)
        self.leftTab.setY(y)
        self.rightTab.setY(y)
        for actor in self.arrows:
            actor.SetPosition(0.0, y, 0.0)

    def _row(self, text, color, split, scale=1.0, bold=False, rightM=None, words=()):
        if rightM is None:
            rightM = self.width / 2.0 - MENU_HIGHLIGHT_INSET_M
            if split:
                rightM -= MENU_TAB_WIDTH_M + MENU_VALUE_GAP_M
        return menu_page.Row(text, tuple(color), menu_page.px(MENU_TEXT_M * scale),
                             menu_page.px(MENU_TEXT_LEFT_M), menu_page.px(rightM + self.width / 2.0),
                             split, bold, tuple(words))

    def _titleRow(self):
        marks = self.explorer
        if not marks.visible():
            return self._row(self.titleText, MENU_TITLE_TEXT, False, bold=True)
        size = menu_page.px(MENU_TEXT_M * MENU_FOOTER_SCALE)
        words = [menu_page.Word(menu_page.px(x + self.width / 2.0), text, tuple(MENU_TEXT_OFF), size)
                 for x, text in ((marks.pickX, marks.pickText), (marks.closeX, "close"))]
        return self._row(self.titleText, MENU_TITLE_TEXT, False, bold=True,
                         rightM=marks.left - MENU_VALUE_GAP_M, words=words)

    def _itemRow(self, item):
        return self._row(self.items[item], self.colors[item], self.split)

    def _refreshPage(self, shown, pinned, window):
        scrolled = self.rowCount - pinned
        capacity = min(scrolled, max(menu_page.PAGE_BAND_ROWS, window))
        full = self.page.resize(pinned + 2 + capacity)
        start = self._bandStart
        if self.first < start or self.first + window > start + capacity:
            start = self.first - (capacity - window) // 2
        start = max(pinned, min(start, self.rowCount - capacity))
        band = pinned + 2
        if not full and start != self._bandStart:
            self.page.move(band, capacity, start - self._bandStart)
        self._bandStart = start
        rows = {0: self._titleRow(), pinned + 1: None if self.footerText is None else self._row(
            self.footerText, MENU_TEXT_OFF, False, MENU_FOOTER_SCALE)}
        for item in range(pinned):
            rows[1 + item] = self._itemRow(item)
        for item in range(self.first, self.first + window):
            rows[band + item - start] = self._itemRow(item)
        count, ms = self.page.update(rows)
        if count and self.onPaint is not None:
            kind = "full paint" if full else "explorer folder paint" if self.explorer.visible() else "row repaint"
            self.onPaint(f"Menu page: {kind}", ms)
        top = self.height / 2.0
        segments = [(0, 1 + pinned, top), (band + self.first - start, window, top - (1 + pinned) * MENU_ROW_M)]
        if self.footerText is not None:
            segments.append((pinned + 1, 1, top - (1 + shown) * MENU_ROW_M))
        self.page.show(segments)


class VRMenu:
    def __init__(self, painter=None, onPaint=None):
        self.isOpen = False
        self.subName = None
        self.activeHit = None
        self.pose = vtk.vtkMatrix4x4()
        self.mainRows = MENU_MAIN_ROWS
        self.main = _Panel(MENU_WIDTH_M, len(MENU_MAIN_ROWS) + 1, painter, split=True)
        self.subs = {name: _Panel(width, MENU_SUB_VISIBLE_ROWS[name], painter, split=name not in MENU_PLAIN_SUBS)
                     for name, width in MENU_SUB_WIDTHS_M.items()}
        self.details = {name: _Panel(MENU_DETAIL_WIDTHS_M.get(name, width), MENU_DETAIL_VISIBLE_ROWS.get(name, 1), painter)
                        for name, width in MENU_SUB_WIDTHS_M.items()}
        for panel in [self.main, *self.subs.values(), *self.details.values()]:
            panel.onPaint = onPaint
        self.detailRightTabs = None
        self.detailLeftTab = MENU_TAB_BACK
        self.detailOpen = False
        self.renderer = None
        self.mainRightTabs = {}
        self.subRightTabs = []
        self.main.setLabels("", MENU_MAIN_ROWS)
        self._rayPoints = vtk.vtkPoints()
        self._rayPoints.SetNumberOfPoints(2)
        line = vtk.vtkCellArray()
        line.InsertNextCell(2, [0, 1])
        self._rayData = vtk.vtkPolyData()
        self._rayData.SetPoints(self._rayPoints)
        self._rayData.SetLines(line)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(self._rayData)
        self.ray = vtk.vtkActor()
        self.ray.SetMapper(mapper)
        self.ray.GetProperty().SetColor(*MENU_RAY_COLOR)
        self.ray.GetProperty().SetLineWidth(MENU_RAY_WIDTH_PX)
        self.ray.GetProperty().SetAmbient(1.0)
        self.ray.GetProperty().SetDiffuse(0.0)
        self.ray.PickableOff()
        self.ray.SetVisibility(False)

    @property
    def subOpen(self):
        return self.subName is not None

    @property
    def sub(self):
        return self.subs[self.subName] if self.subName else None

    @property
    def detail(self):
        return self.details[self.subName] if self.subName else None

    @property
    def active(self):
        if self.detailOpen:
            return self.detail
        return self.sub if self.subOpen else self.main

    def move(self, step, wrap=True):
        target = self.active.highlight + step
        if not wrap and not 0 <= target < self.active.rowCount:
            return False
        self.active.setHighlight(target)
        self._updateTabs()
        return True

    def setRightTabs(self, mainTabs, subTabs, detailTabs=None):
        self.mainRightTabs = dict(mainTabs)
        self.subRightTabs = list(subTabs)
        self.detailRightTabs = None if detailTabs is None else list(detailTabs)
        self._updateTabs()
        self._layout()

    def _updateTabs(self):
        self.main.leftTab.setVisible(not self.subOpen)
        right = self.mainRightTabs.get(self.mainRows[self.main.highlight % len(self.mainRows)], MENU_TAB_OFF)
        self.main.rightTab.setVisible(not self.subOpen and right is not None)
        if right is not None:
            self.main.rightTab.setColor(right)
        sub = self.sub
        if sub is None:
            return
        sub.leftTab.setColor(MENU_TAB_BACK)
        sub.leftTab.setVisible(not self.detailOpen)
        color = self.subRightTabs[sub.highlight] if sub.highlight < len(self.subRightTabs) else None
        sub.rightTab.setVisible(color is not None and not self.detailOpen)
        if color is not None:
            sub.rightTab.setColor(color)
        if self.detailOpen:
            detail = self.detail
            detail.leftTab.setVisible(self.detailLeftTab is not None)
            if self.detailLeftTab is not None:
                detail.leftTab.setColor(self.detailLeftTab)
            if self.detailRightTabs is None:
                color = MENU_TAB_CLOSES
            else:
                color = self.detailRightTabs[detail.highlight] if detail.highlight < len(self.detailRightTabs) else None
            detail.rightTab.setVisible(color is not None)
            if color is not None:
                detail.rightTab.setColor(color)

    @property
    def activeName(self):
        if self.detailOpen:
            return "detail"
        return "sub" if self.subOpen else "main"

    def highlights(self):
        return {name: panel.highlight for name, panel in self.openPanels()}

    def openPanels(self):
        panels = [("main", self.main)]
        if self.subOpen:
            panels.append(("sub", self.sub))
        if self.detailOpen:
            panels.append(("detail", self.detail))
        return panels

    def point(self, origin, direction, worldPerMeter):
        best = None
        self.activeHit = None
        activeName = self.activeName
        for name, panel in self.openPanels():
            toLocal = vtk.vtkMatrix4x4()
            vtk.vtkMatrix4x4.Invert(panel.matrix, toLocal)
            o = toLocal.MultiplyPoint(tuple(origin) + (1.0,))
            t = toLocal.MultiplyPoint(tuple(origin[i] + direction[i] for i in range(3)) + (1.0,))
            d = [t[i] - o[i] for i in range(3)]
            if d[2] >= 0.0 or o[2] <= 0.0:
                continue
            s = -o[2] / d[2]
            x, y = o[0] + s * d[0], o[1] + s * d[1]
            if name == activeName:
                self.activeHit = (x, y)
            if abs(x) <= panel.width / 2.0 and abs(y) <= panel.height / 2.0 and (best is None or s < best[0]):
                best = (s, name, panel, x, y)
        norm = math.sqrt(sum(c * c for c in direction)) or 1.0
        length = best[0] * norm if best else MENU_RAY_LENGTH_M * worldPerMeter
        self._rayPoints.SetPoint(0, origin)
        self._rayPoints.SetPoint(1, [origin[i] + direction[i] / norm * length for i in range(3)])
        self._rayPoints.Modified()
        self._rayData.Modified()
        self.ray.SetVisibility(True)
        if best is None:
            return None
        _, name, panel, x, y = best
        item, back, upper = panel.pointAt(x, y)
        return MenuPoint(name, item, back, upper)

    def hideRay(self):
        self.ray.SetVisibility(False)

    def covers(self, eye, point, marginWorld):
        panels = [self.main]
        if self.subOpen:
            panels.append(self.sub)
        if self.detailOpen:
            panels.append(self.detail)
        for panel in panels:
            toLocal = vtk.vtkMatrix4x4()
            vtk.vtkMatrix4x4.Invert(panel.matrix, toLocal)
            e = toLocal.MultiplyPoint(tuple(eye) + (1.0,))
            p = toLocal.MultiplyPoint(tuple(point) + (1.0,))
            if e[2] <= 0.0 or p[2] >= 0.0:
                continue
            t = e[2] / (e[2] - p[2])
            scale = math.sqrt(sum(panel.matrix.GetElement(r, 0) ** 2 for r in range(3)))
            margin = marginWorld / scale if scale > 0.0 else 0.0
            if (abs(e[0] + t * (p[0] - e[0])) <= panel.width / 2.0 + margin
                    and abs(e[1] + t * (p[1] - e[1])) <= panel.height / 2.0 + margin):
                return True
        return False

    def open(self, renderer):
        self.close()
        for actor in self.main.actors + [self.ray]:
            renderer.AddViewProp(actor)
        self.ray.SetVisibility(False)
        self.renderer = renderer
        self.isOpen = True
        self._updateTabs()

    def openSub(self, name, highlight):
        if self.subName != name:
            self.closeSub()
            if self.renderer is not None:
                for actor in self.subs[name].actors:
                    self.renderer.AddViewProp(actor)
            self.subName = name
        self.sub.first = self.sub.pinned
        self.sub.setHighlight(highlight)
        self._updateTabs()
        self._layout()

    def openDetail(self, title, items, colors=None, highlight=0, rightTabs=None, footer=None, explorerWord=None,
                   leftTab=MENU_TAB_BACK):
        if not self.detailOpen and self.renderer is not None:
            for actor in self.detail.actors:
                self.renderer.AddViewProp(actor)
        self.detailOpen = True
        self.detailRightTabs = None if rightTabs is None else list(rightTabs)
        self.detailLeftTab = leftTab
        self.detail.explorer.setVisible(explorerWord is not None)
        self.detail.explorer.pickText = explorerWord or ""
        self.sub.setOpacity(MENU_FADED_OPACITY)
        self.detail.setArrows(False)
        self.detail.first = 0
        self.detail.setLabels(title, items, colors, footer=footer)
        self.detail.setHighlight(highlight)
        self._updateTabs()
        self._layout()

    def closeDetail(self):
        if self.detailOpen and self.renderer is not None:
            for actor in self.detail.actors:
                self.renderer.RemoveViewProp(actor)
        if self.detailOpen:
            self.sub.setOpacity(1.0)
            self.detail.explorer.setVisible(False)
        self.detailOpen = False
        self.detailRightTabs = None
        self.detailLeftTab = MENU_TAB_BACK
        self._updateTabs()

    def closeSub(self):
        self.closeDetail()
        if self.renderer is not None and self.subOpen:
            for actor in self.sub.actors:
                self.renderer.RemoveViewProp(actor)
        self.subName = None
        self._updateTabs()

    def close(self):
        self.closeSub()
        if self.renderer is not None:
            for actor in self.main.actors + [self.ray]:
                self.renderer.RemoveViewProp(actor)
        self.ray.SetVisibility(False)
        self.renderer = None
        self.isOpen = False

    def place(self, center, headWorld, upWorld, worldPerMeter):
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
        sub = self.sub
        if sub is None:
            return
        offset = vtk.vtkMatrix4x4()
        offset.SetElement(0, 3, (self.main.width + sub.width) / 2.0 + MENU_SUB_GAP_M)
        offset.SetElement(1, 3, (self.main.height - sub.height) / 2.0)
        vtk.vtkMatrix4x4.Multiply4x4(self.pose, offset, sub.matrix)
        sub.matrix.Modified()
        if not self.detailOpen:
            return
        detail = self.detail
        offset.SetElement(0, 3, offset.GetElement(0, 3) + (detail.width - sub.width) / 2.0)
        offset.SetElement(2, 3, MENU_DETAIL_Z_M)
        rowY = sub._rowY(sub.highlight - sub.first + sub.pinned + 1) if sub.highlight >= sub.pinned else sub._rowY(sub.highlight + 1)
        offset.SetElement(1, 3, offset.GetElement(1, 3) + rowY - detail._rowY(1))
        vtk.vtkMatrix4x4.Multiply4x4(self.pose, offset, detail.matrix)
        detail.matrix.Modified()
