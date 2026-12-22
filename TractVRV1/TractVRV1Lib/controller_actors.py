import os

import vtk

from TractVRV1Lib import hand_model
from TractVRV1Lib.command_hints import poseMatrix

REMOTE_FOLDER = "meta_quest_touch_plus"
HANDS, REMOTES = "hands", "remotes"


def remoteModelPath(modelsFolder, side):
    return os.path.join(modelsFolder, REMOTE_FOLDER, f"{side}.glb")


def wantedKinds(modes, hidden):
    return {side: (None if hidden else mode) for side, mode in modes.items()}


def _readGlb(path):
    reader = vtk.vtkGLTFReader()
    reader.SetFileName(path)
    reader.Update()
    merge = vtk.vtkCompositeDataGeometryFilter()
    merge.SetInputConnection(reader.GetOutputPort())
    merge.Update()
    texture = reader.GetTexture(0).GetVTKTexture() if reader.GetNumberOfTextures() else None
    poly = merge.GetOutput()
    flipTextureV(poly)
    return poly, texture


def flipTextureV(poly):
    tcoords = poly.GetPointData().GetTCoords()
    if tcoords is None:
        return
    for i in range(tcoords.GetNumberOfTuples()):
        u, v = tcoords.GetTuple2(i)
        tcoords.SetTuple2(i, u, 1.0 - v)
    tcoords.Modified()


def _triangle():
    points = vtk.vtkPoints()
    for p in hand_model.TRIANGLE:
        points.InsertNextPoint(*p)
    cells = vtk.vtkCellArray()
    cells.InsertNextCell(3, (0, 1, 2))
    poly = vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    return poly


def _actor(poly, texture=None, color=None):
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(poly)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetPickable(False)
    actor.SetVisibility(False)
    actor.SetUserMatrix(vtk.vtkMatrix4x4())
    if texture is not None:
        actor.SetTexture(texture)
    if color is not None:
        actor.GetProperty().SetColor(*color[:3])
    actor.GetProperty().BackfaceCullingOff()
    return actor


class ControllerActors:
    def __init__(self):
        self.renderer = None
        self.actors = {}

    def build(self, modelsFolder):
        renderer = self.renderer
        self.detach()
        self.actors = {}
        for side in ("left", "right"):
            kinds = {HANDS: _actor(_triangle(), color=hand_model.COLOR)}
            path = remoteModelPath(modelsFolder, side)
            if os.path.isfile(path):
                poly, texture = _readGlb(path)
                kinds[REMOTES] = _actor(poly, texture)
            self.actors[side] = kinds
        if renderer is not None:
            self.attach(renderer)
        return all(REMOTES in kinds for kinds in self.actors.values())

    def attach(self, renderer):
        if self.renderer is renderer:
            return
        self.detach()
        for kinds in self.actors.values():
            for actor in kinds.values():
                renderer.AddViewProp(actor)
        self.renderer = renderer

    def detach(self):
        if self.renderer is not None:
            for kinds in self.actors.values():
                for actor in kinds.values():
                    self.renderer.RemoveViewProp(actor)
        self.renderer = None

    def update(self, wanted, poses, worldPerMeter):
        for side, kinds in self.actors.items():
            pose = poses.get(side)
            for kind, actor in kinds.items():
                show = pose is not None and wanted.get(side) == kind
                if show:
                    show = poseMatrix(pose, worldPerMeter, actor.GetUserMatrix())
                if bool(actor.GetVisibility()) != show:
                    actor.SetVisibility(show)
