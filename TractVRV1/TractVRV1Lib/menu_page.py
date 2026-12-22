import time
from collections import namedtuple

import vtk
from vtk.util import numpy_support

PAGE_PX_PER_M = 4000.0
PAGE_BAND_ROWS = 48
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


class Page:
    def __init__(self, widthM, rowM, z, painter=None):
        self.widthM = widthM
        self.rowM = rowM
        self.widthPx = px(widthM)
        self.rowPx = px(rowM)
        self.painter = painter
        self.slots = 0
        self.painted = {}
        self.image = vtk.vtkImageData()
        self._pixels = None
        self.texture = vtk.vtkTexture()
        self.texture.SetInputData(self.image)
        self.texture.InterpolateOn()
        self.texture.MipmapOn()
        self.texture.SetMaximumAnisotropicFiltering(8.0)
        self.texture.RepeatOff()
        self.texture.EdgeClampOn()
        self._z = z
        self._points = vtk.vtkPoints()
        self._tcoords = vtk.vtkFloatArray()
        self._tcoords.SetNumberOfComponents(2)
        self._quads = vtk.vtkCellArray()
        self.polyData = vtk.vtkPolyData()
        self.polyData.SetPoints(self._points)
        self.polyData.SetPolys(self._quads)
        self.polyData.GetPointData().SetTCoords(self._tcoords)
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

    def resize(self, slots):
        if slots == self.slots and self._pixels is not None:
            return False
        self.slots = slots
        self.painted = {}
        self.image.SetDimensions(self.widthPx, max(1, slots) * self.rowPx, 1)
        self.image.AllocateScalars(vtk.VTK_UNSIGNED_CHAR, 4)
        scalars = self.image.GetPointData().GetScalars()
        self._pixels = numpy_support.vtk_to_numpy(scalars).reshape(max(1, slots) * self.rowPx, self.widthPx, 4)
        self._pixels[:] = 0
        self.image.Modified()
        return True

    def _block(self, slot):
        height = self.slots * self.rowPx
        return height - (slot + 1) * self.rowPx, height - slot * self.rowPx

    def move(self, firstSlot, count, step):
        if not step or abs(step) >= count:
            for slot in range(firstSlot, firstSlot + count):
                self.painted.pop(slot, None)
            return
        moved = {}
        before = None if self._pixels is None else self._pixels.copy()
        for slot in range(firstSlot, firstSlot + count):
            source = slot + step
            if firstSlot <= source < firstSlot + count and source in self.painted:
                moved[slot] = self.painted[source]
                if before is not None:
                    low, high = self._block(slot)
                    sourceLow, sourceHigh = self._block(source)
                    self._pixels[low:high] = before[sourceLow:sourceHigh]
        for slot in range(firstSlot, firstSlot + count):
            self.painted.pop(slot, None)
        self.painted.update(moved)
        self.image.Modified()

    def update(self, rows):
        started = time.perf_counter()
        changed = [slot for slot, row in rows.items() if self.painted.get(slot) != row]
        for slot in changed:
            row = rows[slot]
            if self.painter is not None and self._pixels is not None:
                low, high = self._block(slot)
                if row is None:
                    self._pixels[low:high] = 0
                else:
                    self._pixels[low:high] = self.painter.paint(row, self.widthPx, self.rowPx)
            self.painted[slot] = row
        if changed:
            self.image.Modified()
        return len(changed), (time.perf_counter() - started) * 1000.0

    def show(self, segments):
        self._points.Reset()
        self._tcoords.Reset()
        self._quads.Reset()
        height = float(max(1, self.slots) * self.rowPx)
        half = self.widthM / 2.0
        for slot, count, top in segments:
            if count <= 0:
                continue
            bottom = top - count * self.rowM
            vTop = (height - slot * self.rowPx) / height
            vBottom = (height - (slot + count) * self.rowPx) / height
            first = self._points.GetNumberOfPoints()
            for x, y, u, v in ((-half, bottom, 0.0, vBottom), (half, bottom, 1.0, vBottom),
                               (half, top, 1.0, vTop), (-half, top, 0.0, vTop)):
                self._points.InsertNextPoint(x, y, self._z)
                self._tcoords.InsertNextTuple2(u, v)
            self._quads.InsertNextCell(4, [first, first + 1, first + 2, first + 3])
        self._points.Modified()
        self._tcoords.Modified()
        self._quads.Modified()
        self.polyData.Modified()
