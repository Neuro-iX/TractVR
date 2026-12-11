import math
import os

import numpy
import vtk

import slicer

T1_FILE = os.path.join("mri", "T1.mgz")
ASEG_FILE = os.path.join("mri", "aseg.mgz")
STRUCTURES = (
    (17, "Left-Hippocampus", (220, 216, 20)),
    (53, "Right-Hippocampus", (220, 216, 20)),
    (18, "Left-Amygdala", (103, 255, 255)),
    (54, "Right-Amygdala", (103, 255, 255)),
)
STRUCTURE_OPACITY = 0.5
MRI_DATA_THRESHOLD_RATIO = 0.05
STRUCTURE_SMOOTHING_ITERATIONS = 20
PLANE_AXES = {"Axial": (0, 1, 2), "Coronal": (0, 2, 1), "Sagittal": (1, 2, 0)}
SHIFT_NODE_NAME = "TractVR anatomy shift"
SLICE_NODE_NAME = "TractVR T1 slice"


def _unit(axis):
    v = [0.0, 0.0, 0.0]
    v[axis] = 1.0
    return v


class AnatomyOverlay:
    def __init__(self):
        self.nodes = []
        self.shiftNode = None
        self.volume = None
        self.labelVolume = None
        self.structureNodes = []
        self.sliceNode = None
        self.plane = None
        self.position = {}
        self.structuresVisible = True
        self.lower = self.upper = None
        self.dataLower = self.dataUpper = None
        self._reslice = None
        self._plane = None

    def loaded(self):
        return self.volume is not None

    def load(self, folder, bundleNode=None):
        t1Path = os.path.join(folder, T1_FILE)
        asegPath = os.path.join(folder, ASEG_FILE)
        missing = [p for p in (t1Path, asegPath) if not os.path.exists(p)]
        if missing:
            return f"Missing {', '.join(missing)}"
        plane, visible = self.plane, self.structuresVisible
        self.remove()
        self.plane, self.structuresVisible = plane, visible
        self.volume = slicer.util.loadVolume(t1Path, {"name": "T1"})
        aseg = slicer.util.loadLabelVolume(asegPath, {"name": "aseg", "show": False})
        self.shiftNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode", SHIFT_NODE_NAME)
        self.labelVolume = aseg
        self.nodes = [self.volume, aseg, self.shiftNode]
        self._measureVolume()
        self._centreOn(bundleNode)
        for node in (self.volume, aseg):
            node.SetAndObserveTransformNodeID(self.shiftNode.GetID())
        self.structureNodes = [self._structureModel(aseg, *s) for s in STRUCTURES]
        self.nodes += self.structureNodes
        self._buildSlice()
        self.position = {name: (self.dataLower[n] + self.dataUpper[n]) / 2.0 for name, (_, _, n) in PLANE_AXES.items()}
        self.setStructuresVisible(self.structuresVisible)
        self.setPlane(self.plane)
        return None

    def remove(self):
        for node in self.nodes:
            if node.GetScene() is not None:
                slicer.mrmlScene.RemoveNode(node)
        self.__init__()

    def setParent(self, transformNode):
        if self.shiftNode is not None:
            self.shiftNode.SetAndObserveTransformNodeID(transformNode.GetID() if transformNode else None)

    def _measureVolume(self):
        ijkToRas = vtk.vtkMatrix4x4()
        self.volume.GetIJKToRASMatrix(ijkToRas)
        dims = self.volume.GetImageData().GetDimensions()
        corners = [ijkToRas.MultiplyPoint((i, j, k, 1.0))[:3]
                   for i in (0, dims[0] - 1) for j in (0, dims[1] - 1) for k in (0, dims[2] - 1)]
        self.lower = [min(c[a] for c in corners) for a in range(3)]
        self.upper = [max(c[a] for c in corners) for a in range(3)]
        intensities = slicer.util.arrayFromVolume(self.volume)
        voxels = numpy.argwhere(intensities > MRI_DATA_THRESHOLD_RATIO * intensities.max())
        if len(voxels) == 0:
            self.dataLower, self.dataUpper = list(self.lower), list(self.upper)
            return
        (kLow, jLow, iLow), (kHigh, jHigh, iHigh) = voxels.min(axis=0), voxels.max(axis=0)
        dataCorners = [ijkToRas.MultiplyPoint((i, j, k, 1.0))[:3]
                       for i in (iLow, iHigh) for j in (jLow, jHigh) for k in (kLow, kHigh)]
        self.dataLower = [min(c[a] for c in dataCorners) for a in range(3)]
        self.dataUpper = [max(c[a] for c in dataCorners) for a in range(3)]

    def _centreOn(self, bundleNode):
        polyData = bundleNode.GetPolyData() if bundleNode is not None else None
        if polyData is None or polyData.GetNumberOfPoints() == 0:
            return
        bundleCentre = polyData.GetCenter()
        shift = vtk.vtkTransform()
        shift.Translate(*[bundleCentre[a] - (self.lower[a] + self.upper[a]) / 2.0 for a in range(3)])
        self.shiftNode.SetMatrixTransformToParent(shift.GetMatrix())
        self.setParent(bundleNode.GetParentTransformNode())

    def _structureModel(self, aseg, label, name, color):
        surface = vtk.vtkDiscreteFlyingEdges3D()
        surface.SetInputData(aseg.GetImageData())
        surface.SetValue(0, label)
        surface.ComputeScalarsOff()
        smooth = vtk.vtkWindowedSincPolyDataFilter()
        smooth.SetInputConnection(surface.GetOutputPort())
        smooth.SetNumberOfIterations(STRUCTURE_SMOOTHING_ITERATIONS)
        smooth.SetPassBand(0.05)
        smooth.NonManifoldSmoothingOn()
        smooth.NormalizeCoordinatesOn()
        ijkToRas = vtk.vtkMatrix4x4()
        aseg.GetIJKToRASMatrix(ijkToRas)
        toRas = vtk.vtkTransform()
        toRas.SetMatrix(ijkToRas)
        place = vtk.vtkTransformPolyDataFilter()
        place.SetInputConnection(smooth.GetOutputPort())
        place.SetTransform(toRas)
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputConnection(place.GetOutputPort())
        normals.AutoOrientNormalsOn()
        normals.SplittingOff()
        normals.Update()
        model = slicer.modules.models.logic().AddModel(normals.GetOutput())
        model.SetName(name)
        display = model.GetDisplayNode()
        display.SetColor(*[c / 255.0 for c in color])
        display.SetOpacity(STRUCTURE_OPACITY)
        display.SetVisibility2D(False)
        model.SetAndObserveTransformNodeID(self.shiftNode.GetID())
        return model

    def _buildSlice(self):
        self._reslice = vtk.vtkImageReslice()
        self._reslice.SetInputData(self.volume.GetImageData())
        rasToIjk = vtk.vtkMatrix4x4()
        self.volume.GetRASToIJKMatrix(rasToIjk)
        toIjk = vtk.vtkTransform()
        toIjk.SetMatrix(rasToIjk)
        self._reslice.SetResliceTransform(toIjk)
        self._reslice.SetInterpolationModeToLinear()
        self._reslice.SetOutputSpacing(1.0, 1.0, 1.0)
        self._reslice.SetOutputOrigin(0.0, 0.0, 0.0)
        volumeDisplay = self.volume.GetDisplayNode()
        grey = vtk.vtkImageMapToWindowLevelColors()
        grey.SetInputConnection(self._reslice.GetOutputPort())
        grey.SetWindow(volumeDisplay.GetWindow())
        grey.SetLevel(volumeDisplay.GetLevel())
        grey.SetOutputFormatToLuminance()
        self._plane = vtk.vtkPlaneSource()
        self.sliceNode = slicer.modules.models.logic().AddModel(self._plane.GetOutputPort())
        self.sliceNode.SetName(SLICE_NODE_NAME)
        display = self.sliceNode.GetDisplayNode()
        display.SetTextureImageDataConnection(grey.GetOutputPort())
        display.SetInterpolateTexture(True)
        display.SetColor(1.0, 1.0, 1.0)
        display.SetAmbient(1.0)
        display.SetDiffuse(0.0)
        display.SetSpecular(0.0)
        display.SetBackfaceCulling(False)
        display.SetScalarVisibility(False)
        display.SetVisibility2D(False)
        self.sliceNode.SetAndObserveTransformNodeID(self.shiftNode.GetID())
        self.nodes.append(self.sliceNode)

    def setPlane(self, plane):
        self.plane = plane
        if self.sliceNode is None:
            return
        self.sliceNode.GetDisplayNode().SetVisibility(plane is not None)
        if plane is not None:
            self._updateSlice()

    def moveSlice(self, stepMm):
        if self.plane is None or self.sliceNode is None:
            return False
        n = PLANE_AXES[self.plane][2]
        position = min(self.dataUpper[n], max(self.dataLower[n], self.position[self.plane] + stepMm))
        if position == self.position[self.plane]:
            return False
        self.position[self.plane] = position
        self._updateSlice()
        return True

    def sliceLabel(self):
        if self.plane is None:
            return "No slice"
        n = PLANE_AXES[self.plane][2]
        count = int(round(self.dataUpper[n] - self.dataLower[n])) + 1
        index = int(round(self.position[self.plane] - self.dataLower[n])) + 1
        return f"{self.plane} {index}/{count}"

    def _updateSlice(self):
        u, v, n = PLANE_AXES[self.plane]
        corner = list(self.lower)
        corner[n] = self.position[self.plane]
        sizes = [int(math.ceil(self.upper[a] - self.lower[a])) + 1 for a in (u, v)]
        axes = vtk.vtkMatrix4x4()
        for row in range(3):
            axes.SetElement(row, 0, _unit(u)[row])
            axes.SetElement(row, 1, _unit(v)[row])
            axes.SetElement(row, 2, _unit(n)[row])
            axes.SetElement(row, 3, corner[row])
        self._reslice.SetResliceAxes(axes)
        self._reslice.SetOutputExtent(0, sizes[0] - 1, 0, sizes[1] - 1, 0, 0)
        point1 = list(corner)
        point1[u] += sizes[0] - 1
        point2 = list(corner)
        point2[v] += sizes[1] - 1
        self._plane.SetOrigin(corner)
        self._plane.SetPoint1(point1)
        self._plane.SetPoint2(point2)
        self._plane.Update()

    def setStructuresVisible(self, visible):
        self.structuresVisible = visible
        for model in self.structureNodes:
            model.GetDisplayNode().SetVisibility(visible)
