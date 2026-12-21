date: 2026-12-21
sources: grill of 2026-12-21, answers Q1 to Q7; Slicer_5.12.3_34627_20261221_112838_676.log; Windows AppHangB1 of 11:42 with hang signature 3e19; vtkOpenXRRenderWindow::RenderModels and vtkOpenXRRenderWindowInteractor in VTK; qMRMLVirtualRealityView.cxx in SlicerVirtualReality
status: built, headset check pending

# Controller tilt, freezes and SteamVR

TractVR rewrites the installed Quest controller models with a fixed upward pitch, 45 degrees by default. This rejects measuring the grip-to-aim offset at runtime, because every OpenXR pose event VTK sends carries the aim pose, so Python never sees the grip pose.

## Why the controllers looked tilted

SlicerVirtualReality draws each controller model at the `handpose` action, which its Oculus binding maps to the aim pose. The Meta Quest Touch Plus models are built for the grip pose. The user saw them about 45 degrees nose-down (Q4).

## Settled

- The freeze at 11:42 was Windows reaching the disconnected `S:` drive on a phone hotspot without the ETS VPN. The README and the troubleshooting table now say to connect the VPN first (Q1).
- The hang watcher runs for the whole Slicer session, not only during VR frames. The native stack watcher captures only stalls of 15 s or more, so a 7 s subject load does not use up its three snapshots (Q2).
- When the OpenXR render window fails to start, TractVR says "VR could not start" with SlicerVirtualReality's error, and starts no session. It no longer prints "VR works" (Q3).
- The controller models tilt up by `TractVR/ControllerModelPitchDeg` in `Slicer.ini`. The rewrite happens once when the module opens, in about 40 ms. Frames cost nothing more, because the models keep the same points (Q4).
- After the first headset check the tilt matched, but the models sat a bit high and looked smaller. Quest puts the pointing pose at the controller tip and the grip at the palm, so the models also move down and back, 15 mm and 40 mm by default. Meta publishes no value for that offset, so a **Controller fit** section in the panel tunes all three values and reconnects the headset on Apply.
- The second headset check found the models still smaller than the real controllers where they overlap. The original model is 123 mm long. The fit gained a size value, 110 percent by default, that scales the model about the palm without moving it.
- Start VR checks each mapped network drive in a background thread and warns when one does not answer within 3 s. On 2026-12-21 at 12:29 Slicer froze right after Stopping, on the same unreachable `S:` drive.
- The ray, the menu pointer and the left tool keep the aim pose (Q5).
- TractVR does not use SteamVR. The docs recommend uninstalling it, because it can take over the OpenXR runtime (Q6).
- TractVR no longer remembers a non-OpenXR backend. OpenXR is the only path (Q7).

## Rejected

- Hiding SlicerVirtualReality's models and drawing TractVR's own at the grip pose. The ray is drawn inside the model, so hiding the model hides the ray.
- Swapping the model object in the render window. VTK does not wrap `SetModelForDeviceHandle` for Python.
- Pointing the models manifest at a TractVR folder. SlicerVirtualReality sets the manifest folder itself just before each start.
- Editing SlicerVirtualReality's binding file to use the grip pose. The ray and the tool would then point along the grip, which Q5 refused.

## Open

- The third headset check put the models 1 to 2 cm ahead of the real ones along the ray, so the default back shift grew from 40 mm to 55 mm.
- The 15 mm down, 55 mm back and 110 percent size are estimates. The next headset check tunes them in the panel.
- A SlicerVirtualReality update replaces the models. TractVR rewrites them again at the next module start.
