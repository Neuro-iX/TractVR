import json
import os
import queue
import threading
import time
import urllib.request
import zipfile

import vtk

from TractVRV1Lib import voice_commands

MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
SAMPLE_RATE = 16000
BLOCK_SAMPLES = 1600
PACKAGES = ("vosk", "sounddevice")
HUD_AHEAD_M = 0.5
HUD_BELOW_M = 0.12
HUD_DOT_RADIUS_M = 0.006
HUD_TEXT_M = 0.014
HUD_GAP_M = 0.01
HUD_SHOW_S = 1.5
HUD_DOT_COLOR = (0.95, 0.1, 0.1)
HUD_TEXT_COLOR = (1.0, 1.0, 1.0)
HUD_UNKNOWN_TEXT = "?"


def cacheFolder():
    root = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(root, "TractVR", "vosk")


def modelFolder():
    return os.path.join(cacheFolder(), MODEL_NAME)


def ensureModel():
    folder = modelFolder()
    if os.path.isdir(folder):
        return folder
    os.makedirs(cacheFolder(), exist_ok=True)
    archive = folder + ".zip"
    partial = archive + ".part"
    urllib.request.urlretrieve(MODEL_URL, partial)
    os.replace(partial, archive)
    with zipfile.ZipFile(archive) as z:
        z.extractall(cacheFolder())
    os.remove(archive)
    return folder


def missingPackages():
    missing = []
    for name in PACKAGES:
        try:
            __import__(name)
        except ImportError:
            missing.append(name)
    return missing


class VoiceListener:
    def __init__(self):
        self.commands = queue.Queue()
        self.microphone = None
        self._audio = queue.Queue()
        self._recording = False
        self._stream = None
        self._worker = None
        self._stop = threading.Event()

    @property
    def running(self):
        return self._stream is not None

    def start(self):
        import sounddevice
        import vosk
        vosk.SetLogLevel(-1)
        index, name = voice_commands.pickMicrophone(list(sounddevice.query_devices()), sounddevice.default.device[0])
        if index is None:
            raise RuntimeError("no microphone found")
        recognizer = vosk.KaldiRecognizer(vosk.Model(ensureModel()), SAMPLE_RATE, json.dumps(voice_commands.grammar()))
        self._stop.clear()
        self._worker = threading.Thread(target=self._recognize, args=(recognizer,), name="TractVR voice", daemon=True)
        self._worker.start()
        self._stream = sounddevice.RawInputStream(samplerate=SAMPLE_RATE, blocksize=BLOCK_SAMPLES, device=index,
                                                  channels=1, dtype="int16", callback=self._onAudio)
        self._stream.start()
        self.microphone = name

    def stop(self):
        self._recording = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._stop.set()
        self._audio.put(None)
        if self._worker is not None:
            self._worker.join(timeout=2.0)
            self._worker = None

    def setRecording(self, recording):
        if recording == self._recording:
            return
        self._recording = recording
        if not recording:
            self._audio.put(None)

    def _onAudio(self, data, frames, timeInfo, status):
        if self._recording:
            self._audio.put(bytes(data))

    def _recognize(self, recognizer):
        while not self._stop.is_set():
            chunk = self._audio.get()
            if chunk is None:
                self._emit(json.loads(recognizer.FinalResult()).get("text", ""))
                recognizer.Reset()
            elif recognizer.AcceptWaveform(chunk):
                self._emit(json.loads(recognizer.Result()).get("text", ""))

    def _emit(self, text):
        if not text:
            return
        found, unknown = voice_commands.parse(text)
        for command in found:
            self.commands.put((command, text))
        if unknown and not found:
            self.commands.put((None, text))


def _overlayActor(port, color):
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(port)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetAmbient(1.0)
    prop.SetDiffuse(0.0)
    actor.GetShaderProperty().AddFragmentShaderReplacement("//VTK::Depth::Impl", True, "gl_FragDepth = 0.0;", False)
    actor.PickableOff()
    return actor


class VoiceHud:
    def __init__(self):
        self.pose = vtk.vtkMatrix4x4()
        disc = vtk.vtkRegularPolygonSource()
        disc.SetNumberOfSides(32)
        disc.SetRadius(HUD_DOT_RADIUS_M)
        self._dot = _overlayActor(disc.GetOutputPort(), HUD_DOT_COLOR)
        self._dot.SetUserMatrix(self.pose)
        self._text = vtk.vtkVectorText()
        self._textPlace = vtk.vtkTransform()
        placed = vtk.vtkTransformPolyDataFilter()
        placed.SetInputConnection(self._text.GetOutputPort())
        placed.SetTransform(self._textPlace)
        self._label = _overlayActor(placed.GetOutputPort(), HUD_TEXT_COLOR)
        self._label.SetUserMatrix(self.pose)
        self._renderer = None
        self._hideTextAt = None
        self._dot.SetVisibility(False)
        self._label.SetVisibility(False)

    def attach(self, renderer):
        if self._renderer is renderer:
            return
        self.detach()
        renderer.AddViewProp(self._dot)
        renderer.AddViewProp(self._label)
        self._renderer = renderer

    def detach(self):
        if self._renderer is not None:
            self._renderer.RemoveViewProp(self._dot)
            self._renderer.RemoveViewProp(self._label)
        self._renderer = None

    @property
    def visible(self):
        return self._dot.GetVisibility() or self._label.GetVisibility()

    def setRecording(self, recording):
        self._dot.SetVisibility(bool(recording))

    def showText(self, text, now=None):
        self._text.SetText(text)
        self._text.Update()
        b = self._text.GetOutput().GetBounds()
        scale = HUD_TEXT_M / max(b[3] - b[2], 1e-6)
        self._textPlace.Identity()
        self._textPlace.Translate(HUD_DOT_RADIUS_M + HUD_GAP_M, 0.0, 0.0)
        self._textPlace.Scale(scale, scale, scale)
        self._textPlace.Translate(-b[0], -(b[2] + b[3]) / 2.0, 0.0)
        self._label.SetVisibility(True)
        self._hideTextAt = (time.monotonic() if now is None else now) + HUD_SHOW_S

    def tick(self, head, worldPerMeter, now=None):
        if self._hideTextAt is not None and (time.monotonic() if now is None else now) >= self._hideTextAt:
            self._hideTextAt = None
            self._label.SetVisibility(False)
        if head is None or not self.visible:
            return
        x = [head.GetElement(r, 0) for r in range(3)]
        y = [head.GetElement(r, 1) for r in range(3)]
        z = [head.GetElement(r, 2) for r in range(3)]
        lengths = [max(sum(c * c for c in v) ** 0.5, 1e-9) for v in (x, y, z)]
        x, y, z = ([c / n for c in v] for v, n in zip((x, y, z), lengths))
        origin = [head.GetElement(r, 3) + (-z[r] * HUD_AHEAD_M - y[r] * HUD_BELOW_M) * worldPerMeter for r in range(3)]
        for r in range(3):
            self.pose.SetElement(r, 0, x[r] * worldPerMeter)
            self.pose.SetElement(r, 1, y[r] * worldPerMeter)
            self.pose.SetElement(r, 2, z[r] * worldPerMeter)
            self.pose.SetElement(r, 3, origin[r])
        self.pose.Modified()
