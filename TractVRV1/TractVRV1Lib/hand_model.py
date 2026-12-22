import json
import os
import shutil
import struct
import zlib

from TractVRV1Lib.controller_models import GLB_MAGIC, JSON_CHUNK

MAPPING_FILE = "openxr_controllermodels.json"
BACKUP_SUFFIX = ".tractvr-original"
HAND_PROFILE = "/interaction_profiles/khr/simple_controller"
HAND_FOLDER = "tractvr_hand"
HAND_FILE = "triangle.glb"
BIN_CHUNK = 0x004E4942
TIP_M = 0.04
HALF_BASE_M = 0.012
COLOR = (0.85, 0.9, 1.0, 1.0)
TRIANGLE = ((-HALF_BASE_M, 0.0, 0.0), (HALF_BASE_M, 0.0, 0.0), (0.0, 0.0, -TIP_M))
TEXTURE_COORDS = ((0.0, 1.0), (1.0, 1.0), (0.5, 0.0))
TEXTURE_SIZE = 4


def _pad4(data):
    return data + b"\0" * (-len(data) % 4)


def _pngChunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def colorPng(color=COLOR, size=TEXTURE_SIZE):
    pixel = bytes(round(c * 255) for c in color[:3])
    rows = b"".join(b"\0" + pixel * size for _ in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _pngChunk(b"IHDR", header) + _pngChunk(b"IDAT", zlib.compress(rows))
            + _pngChunk(b"IEND", b""))


def triangleGlb():
    positions = b"".join(struct.pack("<3f", *p) for p in TRIANGLE)
    coords = b"".join(struct.pack("<2f", *t) for t in TEXTURE_COORDS)
    indices = _pad4(struct.pack("<3H", 0, 1, 2))
    png = _pad4(colorPng())
    views, binary = [], b""
    for part, length, target in ((positions, len(positions), 34962), (coords, len(coords), 34962),
                                 (indices, 6, 34963), (png, len(colorPng()), None)):
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": length}
        if target:
            view["target"] = target
        views.append(view)
        binary += part
    document = {
        "asset": {"version": "2.0", "generator": "TractVR"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "TractVR hand"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2,
                                    "mode": 4, "material": 0}]}],
        "images": [{"bufferView": 3, "mimeType": "image/png"}],
        "textures": [{"source": 0}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                                                "metallicFactor": 0.0, "roughnessFactor": 1.0},
                       "alphaMode": "OPAQUE", "doubleSided": True}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": views,
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
             "min": [min(p[i] for p in TRIANGLE) for i in range(3)], "max": [max(p[i] for p in TRIANGLE) for i in range(3)]},
            {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC2"},
            {"bufferView": 2, "componentType": 5123, "count": 3, "type": "SCALAR"}],
    }
    body = json.dumps(document, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + 8 + len(binary)
    return (struct.pack("<III", GLB_MAGIC, 2, total) + struct.pack("<II", len(body), JSON_CHUNK) + body
            + struct.pack("<II", len(binary), BIN_CHUNK) + binary)


def handEntry():
    path = f"{HAND_FOLDER}/{HAND_FILE}"
    return {"interaction_profile": HAND_PROFILE, "asset_paths": {"left_controller": path, "right_controller": path}}


def install(modelsFolder):
    changed = []
    modelPath = os.path.join(modelsFolder, HAND_FOLDER, HAND_FILE)
    data = triangleGlb()
    current = None
    if os.path.isfile(modelPath):
        with open(modelPath, "rb") as f:
            current = f.read()
    if current != data:
        os.makedirs(os.path.dirname(modelPath), exist_ok=True)
        with open(modelPath, "wb") as f:
            f.write(data)
        changed.append(modelPath)
    mappingPath = os.path.join(modelsFolder, MAPPING_FILE)
    with open(mappingPath, encoding="utf-8") as f:
        mapping = json.load(f)
    entries = [e for e in mapping if e.get("interaction_profile") != HAND_PROFILE]
    wanted = entries + [handEntry()]
    if mapping != wanted:
        backup = mappingPath + BACKUP_SUFFIX
        if not os.path.exists(backup):
            shutil.copyfile(mappingPath, backup)
        with open(mappingPath, "w", encoding="utf-8") as f:
            json.dump(wanted, f, indent=2)
        changed.append(mappingPath)
    return changed

