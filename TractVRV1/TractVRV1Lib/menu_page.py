import time
from collections import namedtuple

import vtk
from vtk.util import numpy_support

PAGE_PX_PER_M = 8000.0
PAGE_BAND_ROWS = 48
PAGE_TILE_ROWS = 8
PAGE_MAX_TILES = 8
PAGE_FONT_FAMILY = "Segoe UI"

Row = namedtuple("Row", "text color sizePx leftPx rightPx split bold words")
Word = namedtuple("Word", "xPx text color sizePx")


def px(metres):
    return int(round(metres * PAGE_PX_PER_M))


def splitValue(text):
    label, sep, value = text.partition(": ")
    if not sep or not label.strip() or not value.strip():
        return text, ""
    return label, value


class QtRowPainter:
    def __init__(self, family=PAGE_FONT_FAMILY):
        import qt
        import slicer
        self._qt = qt
        self._utils = slicer.qMRMLUtils()
        self._family = family
        self._image = vtk.vtkImageData()

    def _font(self, sizePx, bold):
        font = self._qt.QFont(self._family)
        font.setPixelSize(sizePx)
        font.setBold(bold)
        return font

    def _color(self, color, alpha=255):
        return self._qt.QColor(*[int(round(c * 255)) for c in color[:3]], alpha)

    def paint(self, row, widthPx, heightPx):
        qt = self._qt
        image = qt.QImage(widthPx, heightPx, qt.QImage.Format_ARGB32)
        image.fill(self._color(row.color, 0))
        painter = qt.QPainter(image)
        painter.setRenderHint(qt.QPainter.TextAntialiasing, True)
        painter.setRenderHint(qt.QPainter.Antialiasing, True)
        font = self._font(row.sizePx, row.bold)
        metrics = qt.QFontMetrics(font)
        painter.setFont(font)
        painter.setPen(self._color(row.color))
        span = max(0, row.rightPx - row.leftPx)
        middle = qt.Qt.AlignVCenter
        label, value = splitValue(row.text) if row.split else (row.text, "")
        labelText = metrics.elidedText(label, qt.Qt.ElideRight, span)
        painter.drawText(qt.QRect(row.leftPx, 0, span, heightPx), middle | qt.Qt.AlignLeft, labelText)
        if value:
            gap = metrics.horizontalAdvance("  ")
            room = max(0, span - metrics.horizontalAdvance(labelText) - gap)
            painter.drawText(qt.QRect(row.leftPx, 0, span, heightPx), middle | qt.Qt.AlignRight,
                             metrics.elidedText(value, qt.Qt.ElideRight, room))
        for word in row.words:
            painter.setFont(self._font(word.sizePx, False))
            painter.setPen(self._color(word.color))
            painter.drawText(qt.QRect(word.xPx, 0, max(0, widthPx - word.xPx), heightPx),
                             middle | qt.Qt.AlignLeft, word.text)
        painter.end()
        self._utils.qImageToVtkImageData(image, self._image)
        scalars = numpy_support.vtk_to_numpy(self._image.GetPointData().GetScalars())
        return scalars.reshape(heightPx, widthPx, -1)


class _Tile:
    def __init__(self, z):
        self.image = vtk.vtkImageData()
        self.pixels = None
        self.texture = vtk.vtkTexture()
        self.texture.SetInputData(self.image)
        self.texture.InterpolateOn()
        self.texture.MipmapOff()
        self.texture.SetMaximumAnisotropicFiltering(8.0)
        self.texture.RepeatOff()
        self.texture.EdgeClampOn()
        self.z = z
        self.points = vtk.vtkPoints()
        self.tcoords = vtk.vtkFloatArray()
        self.tcoords.SetNumberOfComponents(2)
        self.quads = vtk.vtkCellArray()
        self.polyData = vtk.vtkPolyData()
        self.polyData.SetPoints(self.points)
        self.polyData.SetPolys(self.quads)
        self.polyData.GetPointData().SetTCoords(self.tcoords)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(self.polyData)
        self.actor = vtk.vtkActor()
        self.actor.SetMapper(mapper)
        self.actor.SetTexture(self.texture)
        prop = self.actor.GetProperty()
        prop.SetColor(1.0, 1.0, 1.0)
        prop.SetAmbient(1.0)
        prop.SetDiffuse(0.0)
        prop.SetSpecular(0.0)
        self.actor.PickableOff()
        self.actor.SetVisibility(False)

    def allocate(self, widthPx, heightPx):
        self.image.SetDimensions(widthPx, heightPx, 1)
        self.image.AllocateScalars(vtk.VTK_UNSIGNED_CHAR, 4)
        scalars = self.image.GetPointData().GetScalars()
        self.pixels = numpy_support.vtk_to_numpy(scalars).reshape(heightPx, widthPx, 4)
        self.pixels[:] = 0
        self.image.Modified()

    def clearQuads(self):
        self.points.Reset()
        self.tcoords.Reset()
        self.quads.Reset()

    def addQuad(self, half, top, bottom, vTop, vBottom):
        first = self.points.GetNumberOfPoints()
        for x, y, u, v in ((-half, bottom, 0.0, vBottom), (half, bottom, 1.0, vBottom),
                           (half, top, 1.0, vTop), (-half, top, 0.0, vTop)):
            self.points.InsertNextPoint(x, y, self.z)
            self.tcoords.InsertNextTuple2(u, v)
        self.quads.InsertNextCell(4, [first, first + 1, first + 2, first + 3])

    def finishQuads(self):
        self.points.Modified()
        self.tcoords.Modified()
        self.quads.Modified()
        self.polyData.Modified()
        self.actor.SetVisibility(self.quads.GetNumberOfCells() > 0)


class Page:
    def __init__(self, widthM, rowM, z, painter=None):
        self.widthM = widthM
        self.rowM = rowM
        self.widthPx = px(widthM)
        self.rowPx = px(rowM)
        self.painter = painter
        self.slots = 0
        self.painted = {}
        self.segments = []
        self.tiles = [_Tile(z) for _ in range(PAGE_MAX_TILES)]
        self.actors = [tile.actor for tile in self.tiles]
        self._allocated = False

    def resize(self, slots):
        if slots == self.slots and self._allocated:
            return False
        if slots > PAGE_TILE_ROWS * PAGE_MAX_TILES:
            raise ValueError(f"menu page of {slots} rows is over {PAGE_TILE_ROWS * PAGE_MAX_TILES}")
        self.slots = slots
        self.painted = {}
        if self.painter is not None:
            for index in range(self._tileCount()):
                self.tiles[index].allocate(self.widthPx, PAGE_TILE_ROWS * self.rowPx)
        self._allocated = True
        return True

    def _tileCount(self):
        return (self.slots + PAGE_TILE_ROWS - 1) // PAGE_TILE_ROWS

    def block(self, slot):
        tile = self.tiles[slot // PAGE_TILE_ROWS]
        row = slot % PAGE_TILE_ROWS
        height = PAGE_TILE_ROWS * self.rowPx
        return tile, height - (row + 1) * self.rowPx, height - row * self.rowPx

    def pixels(self, slot):
        tile, low, high = self.block(slot)
        return None if tile.pixels is None else tile.pixels[low:high]

    def move(self, firstSlot, count, step):
        moved = {}
        if step and abs(step) < count:
            before = {}
            for slot in range(firstSlot, firstSlot + count):
                source = slot + step
                if firstSlot <= source < firstSlot + count and source in self.painted:
                    moved[slot] = self.painted[source]
                    block = self.pixels(source)
                    if block is not None:
                        before[slot] = block.copy()
            for slot, block in before.items():
                self.pixels(slot)[:] = block
                self.block(slot)[0].image.Modified()
        for slot in range(firstSlot, firstSlot + count):
            self.painted.pop(slot, None)
        self.painted.update(moved)

    def update(self, rows):
        started = time.perf_counter()
        changed = [slot for slot, row in rows.items() if self.painted.get(slot) != row]
        for slot in changed:
            row = rows[slot]
            block = self.pixels(slot) if self.painter is not None else None
            if block is not None:
                block[:] = 0 if row is None else self.painter.paint(row, self.widthPx, self.rowPx)
                self.block(slot)[0].image.Modified()
            self.painted[slot] = row
        return len(changed), (time.perf_counter() - started) * 1000.0

    def show(self, segments):
        self.segments = [segment for segment in segments if segment[1] > 0]
        for tile in self.tiles:
            tile.clearQuads()
        half = self.widthM / 2.0
        height = float(PAGE_TILE_ROWS * self.rowPx)
        for slot, count, top in self.segments:
            end = slot + count
            while slot < end:
                tileEnd = min(end, (slot // PAGE_TILE_ROWS + 1) * PAGE_TILE_ROWS)
                tile, low, high = self.block(slot)
                rows = tileEnd - slot
                vTop = high / height
                vBottom = (high - rows * self.rowPx) / height
                tile.addQuad(half, top, top - rows * self.rowM, vTop, vBottom)
                top -= rows * self.rowM
                slot = tileEnd
        for tile in self.tiles:
            tile.finishQuads()

    def setOpacity(self, opacity):
        for tile in self.tiles:
            tile.actor.GetProperty().SetOpacity(opacity)
