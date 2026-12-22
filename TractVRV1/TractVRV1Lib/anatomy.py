import math
import os

import numpy
import vtk

import slicer

T1_FILE = os.path.join("mri", "T1.mgz")
ASEG_FILE = os.path.join("mri", "aseg.mgz")
DEFAULT_FEW_LABELS = (17, 53, 18, 54)
STRUCTURE_MODES = ("None", "Some", "All")
ASEG_LABELS = {
    2: ("Left-Cerebral-White-Matter", (245, 245, 245)),
    3: ("Left-Cerebral-Cortex", (205, 62, 78)),
    4: ("Left-Lateral-Ventricle", (120, 18, 134)),
    5: ("Left-Inf-Lat-Vent", (196, 58, 250)),
    7: ("Left-Cerebellum-White-Matter", (220, 248, 164)),
    8: ("Left-Cerebellum-Cortex", (230, 148, 34)),
    10: ("Left-Thalamus", (0, 118, 14)),
    11: ("Left-Caudate", (122, 186, 220)),
    12: ("Left-Putamen", (236, 13, 176)),
    13: ("Left-Pallidum", (12, 48, 255)),
    14: ("3rd-Ventricle", (204, 182, 142)),
    15: ("4th-Ventricle", (42, 204, 164)),
    16: ("Brain-Stem", (119, 159, 176)),
    17: ("Left-Hippocampus", (220, 216, 20)),
    18: ("Left-Amygdala", (103, 255, 255)),
    24: ("CSF", (60, 60, 60)),
    26: ("Left-Accumbens-area", (255, 165, 0)),
    28: ("Left-VentralDC", (165, 42, 42)),
    30: ("Left-vessel", (160, 32, 240)),
    31: ("Left-choroid-plexus", (0, 200, 200)),
    41: ("Right-Cerebral-White-Matter", (245, 245, 245)),
    42: ("Right-Cerebral-Cortex", (205, 62, 78)),
    43: ("Right-Lateral-Ventricle", (120, 18, 134)),
    44: ("Right-Inf-Lat-Vent", (196, 58, 250)),
    46: ("Right-Cerebellum-White-Matter", (220, 248, 164)),
    47: ("Right-Cerebellum-Cortex", (230, 148, 34)),
    49: ("Right-Thalamus", (0, 118, 14)),
    50: ("Right-Caudate", (122, 186, 220)),
    51: ("Right-Putamen", (236, 13, 176)),
    52: ("Right-Pallidum", (13, 48, 255)),
    53: ("Right-Hippocampus", (220, 216, 20)),
    54: ("Right-Amygdala", (103, 255, 255)),
    58: ("Right-Accumbens-area", (255, 165, 0)),
    60: ("Right-VentralDC", (165, 42, 42)),
    62: ("Right-vessel", (160, 32, 240)),
    63: ("Right-choroid-plexus", (0, 200, 221)),
    72: ("5th-Ventricle", (120, 190, 150)),
    77: ("WM-hypointensities", (200, 70, 255)),
    78: ("Left-WM-hypointensities", (255, 148, 10)),
    79: ("Right-WM-hypointensities", (255, 148, 10)),
    80: ("non-WM-hypointensities", (164, 108, 226)),
    81: ("Left-non-WM-hypointensities", (164, 108, 226)),
    82: ("Right-non-WM-hypointensities", (164, 108, 226)),
    85: ("Optic-Chiasm", (234, 169, 30)),
    251: ("CC_Posterior", (0, 0, 64)),
    252: ("CC_Mid_Posterior", (0, 0, 112)),
    253: ("CC_Central", (0, 0, 160)),
    254: ("CC_Mid_Anterior", (0, 0, 208)),
    255: ("CC_Anterior", (0, 0, 255)),
}
UNKNOWN_LABEL_COLOR = (180, 180, 180)
STRUCTURE_OPACITY = 0.5
MRI_DATA_THRESHOLD_RATIO = 0.05
STRUCTURE_SMOOTHING_ITERATIONS = 20
PLANE_AXES = {"Axial": (0, 1, 2), "Coronal": (0, 2, 1), "Sagittal": (1, 2, 0)}
SHIFT_NODE_NAME = "TractVR anatomy shift"
SURFACE_FOLDER = "surf"
SURFACE_FILE_TYPE = "FreeSurfer model"
SURFACES = (
    ("lh.pial", "Left pial", (205, 62, 78)),
    ("rh.pial", "Right pial", (205, 62, 78)),
    ("lh.orig", "Left orig", (245, 245, 245)),
    ("rh.orig", "Right orig", (245, 245, 245)),
)
DEFAULT_FEW_SURFACES = ("lh.pial", "rh.pial")
SURFACE_KEEP_RATIO = 0.25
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
        self.structures = []
        self.structureMode = "Some"
        self.fewLabels = set(DEFAULT_FEW_LABELS)
        self.surfaceNodes = {}
        self.surfaceMode = "None"
        self.fewSurfaces = set(DEFAULT_FEW_SURFACES)
        self.surfaceStatus = "no anatomy"
        self.surfaceMessages = []
        self.slicerViewsPaused = False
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
        plane, mode, few = self.plane, self.structureMode, self.fewLabels
        surfaceMode, fewSurfaces = self.surfaceMode, self.fewSurfaces
        self.remove()
        self.plane, self.structureMode, self.fewLabels = plane, mode, few
        self.surfaceMode, self.fewSurfaces = surfaceMode, fewSurfaces
        self.volume = slicer.util.loadVolume(t1Path, {"name": "T1"})
        aseg = slicer.util.loadLabelVolume(asegPath, {"name": "aseg", "show": False})
        self.shiftNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode", SHIFT_NODE_NAME)
        self.labelVolume = aseg
        self.nodes = [self.volume, aseg, self.shiftNode]
        self._measureVolume()
        self._centreOn(bundleNode)
        self.pauseSlicerViews(False)
        self.structures = _presentStructures(aseg)
        self.structureNodes = {label: self._structureModel(aseg, label, name, color) for label, name, color in self.structures}
        self.nodes += list(self.structureNodes.values())
        self._loadSurfaces(folder)
        self._buildSlice()
        self.position = {name: (self.dataLower[n] + self.dataUpper[n]) / 2.0 for name, (_, _, n) in PLANE_AXES.items()}
        self._applyStructures()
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

    def sliceNumber(self, plane):
        n = PLANE_AXES[plane][2]
        count = int(round(self.dataUpper[n] - self.dataLower[n])) + 1
        index = int(round(self.position[plane] - self.dataLower[n])) + 1
        return f"{index}/{count}"

    def sliceLabel(self):
        if self.plane is None:
            return "No slice"
        return f"{self.plane} {self.sliceNumber(self.plane)}"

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

    def slicePlaneWorld(self):
        if self.plane is None or self.sliceNode is None or self.shiftNode is None:
            return None
        n = _unit(PLANE_AXES[self.plane][2])
        centre = list(self._plane.GetCenter())
        toWorld = vtk.vtkMatrix4x4()
        self.shiftNode.GetMatrixTransformToWorld(toWorld)
        origin = toWorld.MultiplyPoint(centre + [1.0])[:3]
        tip = toWorld.MultiplyPoint([centre[i] + n[i] for i in range(3)] + [1.0])[:3]
        return list(origin), [tip[i] - origin[i] for i in range(3)]

    def shownLabels(self):
        if self.structureMode == "All":
            return {label for label, _, _ in self.structures}
        if self.structureMode == "Some":
            return {label for label, _, _ in self.structures if label in self.fewLabels}
        return set()

    def cycleStructureMode(self):
        self.structureMode = STRUCTURE_MODES[(STRUCTURE_MODES.index(self.structureMode) + 1) % len(STRUCTURE_MODES)]
        self._applyStructures()

    def toggleStructure(self, label):
        self.structureMode, self.fewLabels = _toggled(self.structureMode, self.fewLabels,
                                                      [l for l, _, _ in self.structures], label)
        self._applyStructures()

    def setStructureMode(self, mode):
        self.structureMode = mode
        self._applyStructures()

    def showStructures(self, labels, show):
        self.structureMode, self.fewLabels = _shownChanged(self.structureMode, self.fewLabels,
                                                           [l for l, _, _ in self.structures], set(labels), show)
        self._applyStructures()

    def pauseSlicerViews(self, paused):
        self.slicerViewsPaused = paused
        if self.shiftNode is None:
            return
        for node in (self.volume, self.labelVolume):
            node.SetAndObserveTransformNodeID(None if paused else self.shiftNode.GetID())
        for model in self.surfaceNodes.values():
            model.GetDisplayNode().SetVisibility2D(not paused)

    def surfaces(self):
        return [(key, name) for key, name, _ in SURFACES if key in self.surfaceNodes]

    def shownSurfaces(self):
        return _shown(self.surfaceMode, self.fewSurfaces, [key for key, _ in self.surfaces()])

    def cycleSurfaceMode(self):
        self.surfaceMode = STRUCTURE_MODES[(STRUCTURE_MODES.index(self.surfaceMode) + 1) % len(STRUCTURE_MODES)]
        self._applySurfaces()

    def toggleSurface(self, key):
        self.surfaceMode, self.fewSurfaces = _toggled(self.surfaceMode, self.fewSurfaces,
                                                      [k for k, _ in self.surfaces()], key)
        self._applySurfaces()

    def setSurfaceMode(self, mode):
        self.surfaceMode = mode
        self._applySurfaces()

    def showSurfaces(self, keys, show):
        self.surfaceMode, self.fewSurfaces = _shownChanged(self.surfaceMode, self.fewSurfaces,
                                                           [k for k, _ in self.surfaces()], set(keys), show)
        self._applySurfaces()

    def _applySurfaces(self):
        shown = self.shownSurfaces()
        for key, model in self.surfaceNodes.items():
            model.GetDisplayNode().SetVisibility(key in shown)

    def _loadSurfaces(self, folder):
        self.surfaceMessages = []
        if not hasattr(slicer.modules, "nibabelmodelio"):
            self.surfaceStatus = "no extension"
            self.surfaceMessages.append("FreeSurfer surfaces skipped: install the SlicerFreeSurfer extension.")
            return
        for key, name, color in SURFACES:
            path = os.path.join(folder, SURFACE_FOLDER, key)
            if not os.path.exists(path):
                self.surfaceMessages.append(f"FreeSurfer surface missing: {path}")
                continue
            try:
                model = slicer.util.loadNodeFromFile(path, SURFACE_FILE_TYPE)
            except Exception as error:
                self.surfaceMessages.append(f"FreeSurfer surface {key} not loaded: {error}")
                continue
            model.SetName(name)
            model.SetAndObservePolyData(_thinned(model.GetPolyData()))
            display = model.GetDisplayNode()
            display.SetColor(*[c / 255.0 for c in color])
            display.SetOpacity(STRUCTURE_OPACITY)
            display.SetVisibility2D(not self.slicerViewsPaused)
            model.SetAndObserveTransformNodeID(self.shiftNode.GetID())
            self.surfaceNodes[key] = model
            self.nodes.append(model)
        self.surfaceStatus = None if self.surfaceNodes else "no surfaces"
        self._applySurfaces()

    def _applyStructures(self):
        shown = self.shownLabels()
        for label, model in self.structureNodes.items():
            model.GetDisplayNode().SetVisibility(label in shown)


def _shown(mode, few, keys):
    if mode == "All":
        return set(keys)
    if mode == "Some":
        return {k for k in keys if k in few}
    return set()


def _toggled(mode, few, keys, key):
    return _modeFor(_shown(mode, few, keys) ^ {key}, few, keys)


def _shownChanged(mode, few, keys, wanted, show):
    shown = _shown(mode, few, keys)
    return _modeFor(shown | wanted if show else shown - wanted, few, keys)


def _modeFor(shown, few, keys):
    if not shown:
        return "None", few
    if shown == set(keys):
        return "All", few
    return "Some", shown


def _thinned(polyData):
    decimate = vtk.vtkQuadricDecimation()
    decimate.SetInputData(polyData)
    decimate.SetTargetReduction(1.0 - SURFACE_KEEP_RATIO)
    decimate.VolumePreservationOn()
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputConnection(decimate.GetOutputPort())
    normals.SplittingOff()
    normals.ConsistencyOn()
    normals.Update()
    return normals.GetOutput()


def _presentStructures(aseg):
    labels = [int(v) for v in numpy.unique(slicer.util.arrayFromVolume(aseg)) if v != 0]
    found = {label: ASEG_LABELS.get(label, (f"Label {label}", UNKNOWN_LABEL_COLOR)) for label in labels}
    byName = {name: label for label, (name, _) in found.items()}

    def order(label):
        name = found[label][0]
        if name.startswith("Right-") and "Left-" + name[len("Right-"):] in byName:
            return (byName["Left-" + name[len("Right-"):]], 1)
        return (label, 0)

    return [(label, *found[label]) for label in sorted(found, key=order)]
