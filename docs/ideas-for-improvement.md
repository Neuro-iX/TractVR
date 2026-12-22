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

Two ways to get there without a VTK or SlicerVirtualReality build, best first. The build routes are under [Changes that need a VTK or SlicerVirtualReality build](#changes-that-need-a-vtk-or-slicervirtualreality-build).

1. **Python reads the joints through VTK's session.** `vtkRenderingOpenXR.dll` exports the session getters TractVR would need: `vtkOpenXRManager::GetInstance`, `GetXrRuntimeInstance`, `GetSession`, `GetReferenceSpace` and `GetPredictedDisplayTime`. TractVR would call them with ctypes, then create hand trackers and locate the joints each frame, and compute the pinch from the thumb and index tip distance. No build is needed. A headless call of `GetInstance` from Slicer crashed with an access violation, so this route is unproven. Mangled C++ names also tie it to one VTK build.
2. **A binding file alone.** Adding a `hand_interaction_ext` binding without the VTK change should fail, because the runtime rejects a profile whose extension the app did not turn on. This is untested in the headset.

Hand tracking must also be on in the headset, under Settings > Movement tracking.

### Gestures beyond the pinch

Since the khr_simple_controller binding of feat/controller-grip, each hand reaches Slicer as an aim pose, a grip pose and one button. The right pinch is the right button. The left pinch arrives as the menu button. No finger joint reaches TractVR. Each new gesture comes either from how the hands move or from a new way into the runtime. Ranked by fit, best first, without a build:

1. **Movement gestures from the pose and the pinch.** Pinch and flick in a direction, double pinch, turn the wrist like a dial while pinching, push forward. This works today in TractVR's Python with no build. The set is small, and a fast flick can fire by accident.
2. **Finger joints through VTK's session.** Route 1 above. With 26 joints per hand, TractVR could recognise hand shapes: fist, open palm, pointing, thumbs-up, finger count. It needs no build, but it is unproven and tied to one VTK build.
3. **Body zones and dwell.** A hand raised to the ear starts voice. Both hands dropped out of view pauses. A hand held still on a target for 1 s clicks it. This works today. It is slow, and a dwell can fire while the user is only thinking.
4. **A separate hand sensor.** An Ultraleap on the desk, or a PC webcam running MediaPipe, sends gestures to Slicer over a socket. It does not depend on the runtime or VTK. It needs extra hardware, and its tracking space must be lined up with the headset.

The eye-line fiber pick of docs/decisions/pinch-dial-and-eye-line-pick.md searches only outward from the pinch. It could also search between the eyes and the hand, for a bundle the user holds in front of the hand. A fiber there would hide the fingers, so this waits for a case that needs it.

Options 1 and 3 can start now.

## Switching between remotes and hands

The Meta runtime picks remotes or hands for each hand on its own, within seconds. The 13:57 session of 2026-12-22 shows right hand pinches and right remote buttons two seconds apart. SlicerVirtualReality maps a controller model only for the remote profile in `xr_controller_models/openxr_controllermodels.json`. The hand profile `/interaction_profiles/khr/simple_controller` has no entry there. Ways for TractVR to tell which one is in use, or to let you say it, without a build:

- **A hand model entry.** TractVR adds a `khr/simple_controller` entry with its own small hand model to `openxr_controllermodels.json`, as it already rewrites the remote models. VTK would then swap models itself when the runtime switches. TractVR needs no check at all. Untested: VTK may keep the last model when a profile has no entry.
- **A remote-only event.** A remote button, grip, trigger or thumbstick event means that hand holds a remote. It costs nothing between events. Picking a remote up without pressing anything does not count.
- **A hand pinch event.** The hand profile's select click means that hand is bare. It also costs nothing between events.
- **Remotes still for 5 s.** A remote lying on a surface moves under a millimetre. A held remote never stays that still. TractVR compares each remote's pose with an anchor twice a second.
- **A pose jump.** When the runtime switches a hand from remote to hand, the aim pose moves a few centimetres in one frame. A jump with no matching hand speed marks the switch. Fast hand moves could trigger it by mistake.
- **Voice.** "Remotes" and "hands" set the mode at once, beside the other voice commands.
- **A menu row.** An Input row with Remotes, Hands and Auto, like the other menu rows.
- **A double pinch or a remote button chord.** A gesture or chord forces the other mode. It costs a gesture you must remember.
- **The Quest's own setting.** The headset's auto switch between hands and controllers decides on its own. The headset owner sets it.

The grill of 2026-12-22 in [keyboard-mouse-with-hands.md](decisions/keyboard-mouse-with-hands.md) settled one mode for both hands. A remote press switches both to remotes. A right pinch switches both to hands only when no remote press came in the last 5 s, and remotes still for 5 s also switch back (Q7). The rejected rule let the last input win at once, which flips the drawing with each press and pinch when one hand holds a remote. Better signals would remove the 5 s guess:

- **The runtime's own answer.** `xrGetCurrentInteractionProfile` says per hand whether the runtime reads a remote or a hand. It needs the OpenXR session handle, which only the ctypes route above or a build reaches.
- **`XR_META_simultaneous_hands_and_controllers`.** The runtime offers it over Link. With it, a held remote and a bare hand are reported at once, so TractVR would know each side for sure.

## Changes that need a VTK or SlicerVirtualReality build

These wait until a build is acceptable. Each costs a VTK and SlicerVirtualReality build, or a wait for a release.

- **Hand input sent upstream to VTK.** VTK turns on `XR_EXT_hand_interaction` and gains a binding file for `/interaction_profiles/ext/hand_interaction_ext`. It maps the aim pose to `handpose` and the pinch value to the trigger. TractVR's controls then work with bare hands with few changes, and every Slicer VR user gains hand input. A joint getter in the same change would serve the fingertip tool and the hand depth model. The cost is a VTK and SlicerVirtualReality build, or a wait for the next release. Widened with `XR_FB_hand_tracking_aim`. It gives grasp (fist), a pinch strength from 0 to 1, and separate index, middle, ring and little-finger pinches. Every Slicer VR user gains from it. It costs a VTK and SlicerVirtualReality build, or a wait for a release.
- **Meta thumb microgestures.** `XR_META_hand_tracking_microgestures` gives a thumb tap on the side of the index and thumb swipes left, right, forward and back. That makes five small gestures per hand and suits long sessions. VTK must turn the extension on when it creates the OpenXR instance. Python cannot turn it on later, so this needs a VTK change.
- **Hands and remotes at once.** VTK turns on `XR_META_simultaneous_hands_and_controllers`. The runtime then tracks both hands and both remotes together. TractVR would draw the hands always and the remotes only while held, with no guessing.
- **An interaction profile event in Python.** VTK passes `XR_TYPE_EVENT_DATA_INTERACTION_PROFILE_CHANGED` on as a VTK event with the new profile for each hand. TractVR would then know remotes from hands at once, at no cost between switches.
- **A joint getter.** VTK exposes the 26 hand joints it can already read through `XR_EXT_hand_tracking`. It serves the fingertip tool, hand shapes and the hand depth model.

VTK master was checked again on 2026-12-22. It still turns on only `XR_EXT_hand_tracking` and `XR_MSFT_hand_interaction`, and still ships only the Microsoft hand binding file. No VTK merge request about hand input turned up. So route 1 still needs someone to write the change.
