# Qt and VTK in TractVR

Everything the headset shows comes from VTK. Everything on the PC screen around the 3D views comes from Qt. TractVR uses both, and neither can stand in for the other.

## What each one does

| | Qt 5.15 | VTK |
|---|---|---|
| Reaches the headset | No. Qt 5.15 has no OpenXR support. | Yes. SlicerVirtualReality renders the headset images with VTK and sends them to OpenXR. |
| In TractVR | The module panel, Controller fit, file dialogs, `Slicer.ini` settings, the frame tick timer, the heartbeats and the Keyboard+Mouse hook process | The fibers, the tool, the MRI planes and wall views, the surfaces, the room, the menu, the keyboard, the command hints and the drawn remotes and hand triangles |
| Draws | 2D widgets on the monitor, repainting only what changed | 3D scenes, redrawn in full every frame for each eye |
| Slicer data | No link to Slicer's scene. Slicer's MRML nodes feed VTK. | Every Slicer node shows in VR with no extra code. |
| Text and layout | Fonts, word wrap, lists and typing come built in | Each label, row and key is a text actor or plane placed by hand |

## Why the headset parts stay in VTK

A Qt widget can appear in the headset only as a texture. Qt paints it off screen, then VTK uploads the image to a flat panel each time it changes. A changing panel pays that copy at each change, on top of the quads VTK draws every frame.

TractVR's menu already draws each row as a texture: `vtkTextActor3D` renders its string to an image once per text change, and VTK then draws a textured quad each frame. A Qt panel would change how those images are painted, not what the frame costs. Moving a headset part to Qt saves no frame time. In the 15:10 session of 2026-12-22, drawing both eyes took 3.3 to 6.7 ms on average, against a 13.9 ms budget at 72 Hz. Frames still arrived every 13 to 36 ms, so most of the frame goes to the time between renders, not to VTK's drawing. The controllers take about 0.2 ms. [controls-and-performance.md](controls-and-performance.md) gives the measures.

## What a headset frame faster than VTK would take

Bypassing VTK means a separate headset program with its own renderer, such as Unity, Godot or Qt 6 Quick 3D XR, fed with the fibers, MRI and surfaces from Slicer through files or a network link. Such a renderer could draw both eyes in one pass, sharpen only where the eye looks and keep rendering off Slicer's Python thread. That could bring a frame under 13.9 ms. It is a rewrite: the fiber drawing, the cut preview, the MRI planes, the wall views, the surfaces, the tool and the menu would all be rebuilt outside Slicer. The gain would come from a renderer built for headsets, not from Qt.

Text is one lever inside VTK. Offscreen, ten or more `vtkTextActor3D` labels cost about 3.4 to 3.8 ms per render, against 0.3 to 0.75 ms for the same rows drawn as text baked once into textured planes. In the headset on 2026-12-22, in passthrough, drawing both eyes took 3.0 ms with the 4 hint labels, 5.1 ms with the menu open and hints off (13 labels) and 6.7 to 7.8 ms with both (18 labels). Each label adds about 0.3 ms per frame. Other levers stay inside VTK: fewer or simplified fiber lines, a lower render resolution, and the wall views, which cost 6 to 13 ms each when they redraw.

## The Qt version

On 2026-12-22, Slicer 5.12.3, the version TractVR runs, ships Qt 5.15. Qt Quick 3D XR needs Qt 6.8 or later, so it cannot load in Slicer 5.12.

- Slicer 5.12, released in July 2026, can be built with Qt 6. Its downloads still use Qt 5.15.
- The Slicer team plans Qt 6 by default for Slicer 6, aiming at Qt 6.9. No release date was announced.
- Slicer bundles only the Qt modules it uses. A Qt 6 Slicer would likely still lack Qt Quick 3D and its XR module, which would then need a custom Slicer build. This was not checked on a Qt 6 build.
- Qt Quick 3D is licensed under GPLv3 or a commercial licence, not the LGPL that covers most of Qt. This was not confirmed against Qt's licence pages.
- SlicerVirtualReality already holds the headset's OpenXR session. A Qt Quick 3D XR view would need a session of its own, so the two would compete for the headset.

So Qt Quick 3D XR fits only the separate headset program above, not a view inside Slicer.

Sources: [Announcing 3D Slicer 5.12](https://www.kitware.com/announcing-3d-slicer-5-12/), [Slicer 5.10 changelog](https://discourse.slicer.org/t/slicer-5-10-summary-highlights-and-changelog/45224), [When will 3D Slicer support Qt 6?](https://discourse.slicer.org/t/when-will-3d-slicer-support-qt-6/44319), [Project Week 45: Qt6 and arm64 builds](https://projectweek.na-mic.org/PW45_2026_Boston/Projects/Qt6AndArm64SlicerBuildsOnTheFactoryMachines/).
