import importlib
import os
import sys

MODULES = ("vtkRenderingVR", "vtkRenderingOpenXR")


def wrapperFolder(paths):
    for path in paths:
        trimmed = os.path.normpath(path)
        if "SlicerVirtualReality" not in trimmed or os.path.basename(trimmed) != "qt-loadable-modules":
            continue
        candidate = os.path.normpath(os.path.join(trimmed, "..", "..", "..", "bin", "Python", "vtkmodules"))
        if os.path.isdir(candidate):
            return candidate
    return None


def load(paths=None):
    folder = wrapperFolder(sys.path if paths is None else paths)
    if folder is None:
        return None
    import vtkmodules
    if folder not in vtkmodules.__path__:
        vtkmodules.__path__.append(folder)
    for name in MODULES:
        importlib.import_module("vtkmodules." + name)
    return folder
