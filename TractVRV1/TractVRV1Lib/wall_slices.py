import math

import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

WALL_PLANES = ("Axial", "Coronal", "Sagittal")
WALL_ORDERS = {"A/C/S": ("Axial", "Coronal", "Sagittal"), "S/A/C": ("Sagittal", "Axial", "Coronal"),
               "C/S/A": ("Coronal", "Sagittal", "Axial")}
WALL_OUTLINE_SAMPLES_PER_PX = 2
WALL_VIEW_AXES = {
    "Sagittal": ((1, -1), (2, 1), 0),
    "Coronal": ((0, -1), (2, 1), 1),
    "Axial": ((0, -1), (1, 1), 2),
}
WALL_VIEW_SIZE_M = 1.85
WALL_VIEW_GAP_M = 0.1
WALL_VIEW_CENTRE_HEIGHT_M = 1.5
WALL_VIEW_OFFSET_M = 0.01
WALL_FRAME_OFFSET_M = 0.005
WALL_FRAME_M = 0.025
WALL_PLANE_RGB = {"Axial": (243, 74, 51), "Coronal": (110, 176, 75), "Sagittal": (237, 213, 76)}
WALL_NUMBER_M = 0.09
WALL_NUMBER_FONT_PX = 48
WALL_NUMBER_MARGIN_M = 0.03
WALL_LINE_PX = 2
WALL_STRUCTURE_OPACITY = 0.5


def _flatActor(source, color):
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(source.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetAmbient(1.0)
    prop.SetDiffuse(0.0)
    prop.SetSpecular(0.0)
    actor.PickableOff()
    actor.SetVisibility(False)
    return actor


class _View:
    def __init__(self, plane):
        self.quad = vtk.vtkPlaneSource()
        self.frameQuad = vtk.vtkPlaneSource()
        self.texture = vtk.vtkTexture()
        self.texture.InterpolateOn()
        self.texture.RepeatOff()
        self.texture.EdgeClampOn()
        self.image = None
        self.actor = _flatActor(self.quad, (1.0, 1.0, 1.0))
        self.actor.SetTexture(self.texture)
        color = tuple(c / 255.0 for c in WALL_PLANE_RGB[plane])
        self.frame = _flatActor(self.frameQuad, color)
        self.number = vtk.vtkTextActor3D()
        prop = self.number.GetTextProperty()
        prop.SetFontSize(WALL_NUMBER_FONT_PX)
        prop.SetColor(*color)
        prop.SetBold(True)
        prop.SetJustificationToRight()
        prop.SetVerticalJustificationToBottom()
        self.number.SetScale(WALL_NUMBER_M / WALL_NUMBER_FONT_PX)
        self.number.PickableOff()
        self.number.SetVisibility(False)
        self.centre = (0.0, 0.0, 0.0)
        self.base = None
        self.baseKey = None
        self.width = self.height = 1

    def place(self, centre):
        self.centre = centre
        self._shape()

    def _shape(self):
        scale = WALL_VIEW_SIZE_M / max(self.width, self.height)
        w, h = self.width * scale / 2.0, self.height * scale / 2.0
        x, y, z = self.centre
        for quad, grow, depth in ((self.quad, 0.0, z), (self.frameQuad, WALL_FRAME_M, z - (WALL_VIEW_OFFSET_M - WALL_FRAME_OFFSET_M))):
            quad.SetOrigin(x - w - grow, y - h - grow, depth)
            quad.SetPoint1(x + w + grow, y - h - grow, depth)
            quad.SetPoint2(x - w - grow, y + h + grow, depth)
            quad.Update()
        self.number.SetPosition(x + w - WALL_NUMBER_MARGIN_M, y - h + WALL_NUMBER_MARGIN_M, z + WALL_FRAME_OFFSET_M)

    def show(self, rgb):
        height, width = rgb.shape[:2]
        if (width, height) != (self.width, self.height):
            self.width, self.height = width, height
            self._shape()
        image = vtk.vtkImageData()
        image.SetDimensions(width, height, 1)
        scalars = numpy_to_vtk(np.ascontiguousarray(rgb.reshape(-1, 3)), deep=True)
        scalars.SetNumberOfComponents(3)
        image.GetPointData().SetScalars(scalars)
        self.image = image
        self.texture.SetInputData(image)
        self.texture.Modified()


class WallSlices:
    def __init__(self):
        self.views = {plane: _View(plane) for plane in WALL_PLANES}
        self.actors = []
        for view in self.views.values():
            self.actors += [view.frame, view.actor, view.number]

    def place(self, wallZ, floorY, order):
        step = WALL_VIEW_SIZE_M + WALL_VIEW_GAP_M
        for i, plane in enumerate(WALL_ORDERS[order]):
            x = (i - (len(WALL_PLANES) - 1) / 2.0) * step
            self.views[plane].place((x, floorY + WALL_VIEW_CENTRE_HEIGHT_M, wallZ + WALL_VIEW_OFFSET_M))

    def refresh(self, anatomy):
        if not anatomy.loaded():
            for actor in self.actors:
                actor.SetVisibility(False)
            return
        selected = anatomy.plane
        for plane, view in self.views.items():
            key = (round(anatomy.position[plane], 3), frozenset(anatomy.shownLabels()), frozenset(anatomy.shownSurfaces()))
            if view.baseKey != key:
                view.base = self._slice(anatomy, plane)
                view.baseKey = key
            rgb = view.base.copy()
            if selected is not None and selected != plane:
                self._markSlice(rgb, anatomy, plane, selected)
            view.show(rgb)
            view.actor.SetVisibility(True)
            view.number.SetInput(anatomy.sliceNumber(plane))
            view.number.SetVisibility(True)
            view.frame.SetVisibility(plane == selected)

    @staticmethod
    def _grid(anatomy, plane):
        (h, hSign), (v, vSign), n = WALL_VIEW_AXES[plane]
        lower, upper = anatomy.lower, anatomy.upper
        width = int(math.ceil(upper[h] - lower[h])) + 1
        height = int(math.ceil(upper[v] - lower[v])) + 1
        origin = [0.0, 0.0, 0.0]
        origin[h] = upper[h] if hSign < 0 else lower[h]
        origin[v] = upper[v] if vSign < 0 else lower[v]
        origin[n] = anatomy.position[plane]
        return (h, hSign), (v, vSign), n, width, height, origin

    def _slice(self, anatomy, plane):
        (h, hSign), (v, vSign), n, width, height, origin = self._grid(anatomy, plane)
        axes = vtk.vtkMatrix4x4()
        for row in range(3):
            axes.SetElement(row, 0, hSign if row == h else 0.0)
            axes.SetElement(row, 1, vSign if row == v else 0.0)
            axes.SetElement(row, 2, 1.0 if row == n else 0.0)
            axes.SetElement(row, 3, origin[row])
        grey = self._resample(anatomy.volume, axes, width, height, linear=True)
        display = anatomy.volume.GetDisplayNode()
        window = max(display.GetWindow(), 1e-6)
        low = display.GetLevel() - window / 2.0
        grey = np.clip((grey - low) / window, 0.0, 1.0) * 255.0
        rgb = np.repeat(grey[:, :, None], 3, axis=2)
        shown = anatomy.shownLabels()
        if shown and anatomy.labelVolume is not None:
            labels = self._resample(anatomy.labelVolume, axes, width, height, linear=False).astype(int)
            colors = {label: color for label, _, color in anatomy.structures if label in shown}
            lookup = np.zeros((max(labels.max(), max(colors)) + 1, 3))
            alpha = np.zeros(lookup.shape[0])
            for label, color in colors.items():
                lookup[label] = color
                alpha[label] = WALL_STRUCTURE_OPACITY
            a = alpha[labels][:, :, None]
            rgb = rgb * (1.0 - a) + lookup[labels] * a
        for key in anatomy.shownSurfaces():
            model = anatomy.surfaceNodes[key]
            color = [c * 255.0 for c in model.GetDisplayNode().GetColor()]
            self._drawOutline(rgb, model.GetPolyData(), color, (h, hSign), (v, vSign), n, origin)
        return rgb.astype(np.uint8)

    @staticmethod
    def _drawOutline(rgb, polyData, color, horizontal, vertical, n, origin):
        (h, hSign), (v, vSign) = horizontal, vertical
        normal = [0.0, 0.0, 0.0]
        normal[n] = 1.0
        plane = vtk.vtkPlane()
        plane.SetOrigin(origin)
        plane.SetNormal(normal)
        cutter = vtk.vtkCutter()
        cutter.SetCutFunction(plane)
        cutter.SetInputData(polyData)
        cutter.Update()
        cut = cutter.GetOutput()
        if cut.GetNumberOfPoints() == 0 or cut.GetNumberOfLines() == 0:
            return
        points = vtk_to_numpy(cut.GetPoints().GetData())
        lines = cut.GetLines()
        connectivity = vtk_to_numpy(lines.GetConnectivityArray())
        offsets = vtk_to_numpy(lines.GetOffsetsArray())
        index = np.arange(len(connectivity) - 1)
        index = index[np.isin(index + 1, offsets[1:-1], invert=True)]
        start, end = points[connectivity[index]], points[connectivity[index + 1]]
        cols = np.stack([(start[:, h] - origin[h]) * hSign, (end[:, h] - origin[h]) * hSign], axis=1)
        rows = np.stack([(start[:, v] - origin[v]) * vSign, (end[:, v] - origin[v]) * vSign], axis=1)
        length = np.max(np.abs(np.concatenate([cols[:, 1:] - cols[:, :1], rows[:, 1:] - rows[:, :1]], axis=1)))
        t = np.linspace(0.0, 1.0, int(math.ceil(length * WALL_OUTLINE_SAMPLES_PER_PX)) + 2)[None, :]
        c = np.rint(cols[:, :1] + (cols[:, 1:] - cols[:, :1]) * t).astype(int).ravel()
        r = np.rint(rows[:, :1] + (rows[:, 1:] - rows[:, :1]) * t).astype(int).ravel()
        height, width = rgb.shape[:2]
        inside = (c >= 0) & (c < width) & (r >= 0) & (r < height)
        rgb[r[inside], c[inside]] = color

    @staticmethod
    def _resample(volume, axes, width, height, linear):
        rasToIjk = vtk.vtkMatrix4x4()
        volume.GetRASToIJKMatrix(rasToIjk)
        toIjk = vtk.vtkTransform()
        toIjk.SetMatrix(rasToIjk)
        reslice = vtk.vtkImageReslice()
        reslice.SetInputData(volume.GetImageData())
        reslice.SetResliceTransform(toIjk)
        reslice.SetResliceAxes(axes)
        reslice.SetOutputSpacing(1.0, 1.0, 1.0)
        reslice.SetOutputOrigin(0.0, 0.0, 0.0)
        reslice.SetOutputExtent(0, width - 1, 0, height - 1, 0, 0)
        if linear:
            reslice.SetInterpolationModeToLinear()
        else:
            reslice.SetInterpolationModeToNearestNeighbor()
        reslice.Update()
        values = vtk_to_numpy(reslice.GetOutput().GetPointData().GetScalars())
        return values.reshape(height, width).astype(float)

    def _markSlice(self, rgb, anatomy, plane, selected):
        (h, hSign), (v, vSign), n, width, height, origin = self._grid(anatomy, plane)
        target = WALL_VIEW_AXES[selected][2]
        position = anatomy.position[selected]
        half = WALL_LINE_PX // 2
        line = WALL_PLANE_RGB[selected]
        if target == h:
            column = int(round((position - origin[h]) * hSign))
            rgb[:, max(0, column - half):min(width, column - half + WALL_LINE_PX)] = line
        elif target == v:
            row = int(round((position - origin[v]) * vSign))
            rgb[max(0, row - half):min(height, row - half + WALL_LINE_PX), :] = line
