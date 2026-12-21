import json
import math
import os
import shutil
import struct

GLB_MAGIC = 0x46546C67
JSON_CHUNK = 0x4E4F534A
PITCH_KEY = "tractvrPitchDeg"
QUEST_FOLDER = "meta_quest_touch_plus"
HANDS = ("left", "right")
DEFAULT_PITCH_DEG = 45.0
PITCH_SETTING = "TractVR/ControllerModelPitchDeg"


def pitchMatrix(degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [1.0, 0.0, 0.0, 0.0,
            0.0, c, s, 0.0,
            0.0, -s, c, 0.0,
            0.0, 0.0, 0.0, 1.0]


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


def glbPitch(path):
    document, _ = _read(path)
    return document["nodes"][0].get("extras", {}).get(PITCH_KEY)


def tiltGlb(source, target, degrees):
    document, rest = _read(source)
    root = document["nodes"][0]
    root["matrix"] = pitchMatrix(degrees)
    root.setdefault("extras", {})[PITCH_KEY] = degrees
    _write(target, document, rest)


def originalPath(path):
    return path[:-len(".glb")] + ".orig.glb"


def correctInstalled(modelsFolder, degrees):
    changed = []
    for hand in HANDS:
        path = os.path.join(modelsFolder, QUEST_FOLDER, f"{hand}.glb")
        original = originalPath(path)
        if not os.path.exists(original):
            if glbPitch(path) is not None:
                raise ValueError(f"{path} is already tilted and its original is missing")
            shutil.copyfile(path, original)
        if glbPitch(path) == degrees or (degrees == 0 and glbPitch(path) is None):
            continue
        if degrees == 0:
            shutil.copyfile(original, path)
        else:
            tiltGlb(original, path, degrees)
        changed.append(path)
    return changed
