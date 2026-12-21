import json
import math
import os
import shutil
import struct

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
FIT_KEY = "tractvrFit"
QUEST_FOLDER = "meta_quest_touch_plus"
HANDS = ("left", "right")
FIT_SETTINGS = (("TractVR/ControllerModelPitchDeg", 45.0),
                ("TractVR/ControllerModelDownMm", 15.0),
                ("TractVR/ControllerModelBackMm", 55.0),
                ("TractVR/ControllerModelSizePct", 110.0))
NO_FIT = (0.0, 0.0, 0.0, 100.0)
FIT_DEFAULTS_KEY = "TractVR/ControllerFitDefaults"
FIT_DEFAULTS_VERSION = 2


def fullFit(fit):
    fit = tuple(float(v) for v in fit)
    return fit + NO_FIT[len(fit):]


def fitMatrix(fit):
    degrees, downMm, backMm, sizePct = fullFit(fit)
    k = sizePct / 100.0
    c, s = k * math.cos(math.radians(degrees)), k * math.sin(math.radians(degrees))
    return [k, 0.0, 0.0, 0.0,
            0.0, c, s, 0.0,
            0.0, -s, c, 0.0,
            0.0, -downMm / 1000.0, backMm / 1000.0, 1.0]


def _read(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, _, _ = struct.unpack_from("<III", data, 0)
    length, kind = struct.unpack_from("<II", data, 12)
    if magic != GLB_MAGIC or kind != JSON_CHUNK:
        raise ValueError(f"{path} is not a binary glTF file")
    return json.loads(data[20:20 + length]), data[20 + length:]


def _write(path, document, rest):
    body = json.dumps(document, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    header = struct.pack("<III", GLB_MAGIC, 2, 20 + len(body) + len(rest)) + struct.pack("<II", len(body), JSON_CHUNK)
    with open(path, "wb") as f:
        f.write(header + body + rest)


def glbFit(path):
    document, _ = _read(path)
    extras = document["nodes"][0].get("extras", {})
    fit = extras.get(FIT_KEY)
    if fit is None and "tractvrPitchDeg" in extras:
        fit = [extras["tractvrPitchDeg"]]
    return None if fit is None else fullFit(fit)


def fitGlb(source, target, fit):
    document, rest = _read(source)
    root = document["nodes"][0]
    root["matrix"] = fitMatrix(fit)
    root.setdefault("extras", {})[FIT_KEY] = list(fullFit(fit))
    _write(target, document, rest)


def originalPath(path):
    return path[:-len(".glb")] + ".orig.glb"


def correctInstalled(modelsFolder, fit):
    fit = fullFit(fit)
    changed = []
    for hand in HANDS:
        path = os.path.join(modelsFolder, QUEST_FOLDER, f"{hand}.glb")
        original = originalPath(path)
        current = glbFit(path)
        if not os.path.exists(original):
            if current is not None:
                raise ValueError(f"{path} is already moved and its original is missing")
            shutil.copyfile(path, original)
        if current == fit or (fit == NO_FIT and current is None):
            continue
        if fit == NO_FIT:
            shutil.copyfile(original, path)
        else:
            fitGlb(original, path, fit)
        changed.append(path)
    return changed
