# Ideas for improvement

## Voice commands

A user in the headset could say a command such as "undo", "next tool" or "hide MRI" instead of finding it in the menu. No Slicer or SlicerVirtualReality module offers voice commands, so TractVR would hold its own speech code.

The Quest 3 microphone reaches the PC over Quest Link. Windows lists it as an input device, usually "Headset Microphone (Oculus Virtual Audio Device)". Slicer's Python installs a speech library with `slicer.util.pip_install`.

Each option below delivers its results on a background thread. TractVR must pass them to the main thread through a queue that a Qt timer reads. A Slicer call from the speech thread could stall a frame or crash VTK.

Three options run offline, so they need no account, key or network:

- **Vosk.** It runs on the CPU and fast, and it accepts a fixed list of words, which raises accuracy on a small command set. It is the first one to try.
- **Whisper, through faster-whisper.** It is the most accurate for free speech. On the GPU it competes with the VR rendering, which already sits near the 13.9 ms frame budget at 72 Hz. On the CPU it is slower than Vosk.
- **Windows speech recognition.** It ships with Windows and is free. Python reaches it through `winrt` or `pythonnet`. It is less accurate than the other two.

The first check is a script that installs one library in Slicer 5.12.3 and prints what it hears through the Quest microphone.
