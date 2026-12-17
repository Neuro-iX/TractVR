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

Vosk was chosen on 2026-12-17, with English commands first. docs/decisions/voice-commands.md records the design. French commands are a later step: vosk-model-small-fr-0.22 is 41 MB and takes a command list the same way.

## Hand tracking in passthrough

In passthrough the user sees their real hands, so the controllers become the odd part. With hand tracking the user could put the controllers down and work on the bundle with bare hands:

- Cut with the index fingertip. The tool sits on the fingertip and cuts while the thumb and index pinch.
- Grab and turn the bundle with a pinch, and scale it with a pinch of both hands.
- Press a menu row by touching it.
- Hide the fibers behind a real hand. Slicer draws the fibers over the passthrough image, so they cover the hands today. A hand model drawn only into the depth buffer, built from the finger joints, would let the real hand show in front.

What the current setup offers, checked on 2026-12-17:

- The Meta runtime 1.210 over Quest Link offers `XR_EXT_hand_tracking` (26 joints per hand) and `XR_EXT_hand_interaction` (pinch, aim and grasp as an input profile). It also offers `XR_FB_hand_tracking_aim`, `XR_META_hand_tracking_microgestures` and `XR_META_simultaneous_hands_and_controllers`. It does not offer `XR_MSFT_hand_interaction` or environment depth.
- VTK in SlicerVirtualReality turns on `XR_EXT_hand_tracking` and logs `Optional extensions HandTracking is supported`. It only stores that flag. It reads no joints and fires no hand events.
- VTK does not turn on `XR_EXT_hand_interaction`. Its only hand binding file targets `/interaction_profiles/microsoft/hand_interaction`, which the Meta runtime lacks. So with the controllers down, VTK gets no pose and no button.
- VTK's Python wrapping has no hand method. The `Pinch` methods are its two-controller zoom gesture.

Three ways to get there, best first:

1. **A small VTK change, sent upstream.** VTK turns on `XR_EXT_hand_interaction` and gains a binding file for `/interaction_profiles/ext/hand_interaction_ext`. It maps the aim pose to `handpose` and the pinch value to the trigger. TractVR's controls then work with bare hands with few changes, and every Slicer VR user gains hand input. A joint getter in the same change would serve the fingertip tool and the hand depth model. The cost is a VTK and SlicerVirtualReality build, or a wait for the next release.
2. **Python reads the joints through VTK's session.** `vtkRenderingOpenXR.dll` exports the session getters TractVR would need: `vtkOpenXRManager::GetInstance`, `GetXrRuntimeInstance`, `GetSession`, `GetReferenceSpace` and `GetPredictedDisplayTime`. TractVR would call them with ctypes, then create hand trackers and locate the joints each frame, and compute the pinch from the thumb and index tip distance. No build is needed. A headless call of `GetInstance` from Slicer crashed with an access violation, so this route is unproven. Mangled C++ names also tie it to one VTK build.
3. **A binding file alone.** Adding a `hand_interaction_ext` binding without the VTK change should fail, because the runtime rejects a profile whose extension the app did not turn on. This is untested in the headset.

Hand tracking must also be on in the headset, under Settings > Movement tracking.
