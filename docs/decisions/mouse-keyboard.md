date: 2026-12-18
sources: grill of 2026-12-18, answers Q1 to Q10; MENU_MAIN_ROWS in TractVRV1Lib/vr_menu.py; the Save list and VR keyboard in TractVRV1.py
status: built

# Mouse and keyboard in passthrough

A Windows low-level hook in its own small process feeds the PC mouse and keyboard to the VR menu in passthrough. This rejects a Qt event filter, which hears input only while a Slicer window has Windows focus (Q2). It also rejects pointing at VR panels with the mouse cursor (Q3).

In passthrough the user sees the real desk, so a mouse and keyboard become usable with the headset on. The user asked for the keyboard to type the fiber name before saving, and the mouse to move through the menu.

## Settled

- One main-menu row, "Mouse and keyboard", sits just below Passthrough. A right push switches it. It is grey and does nothing in the virtual room. There is no panel checkbox (Q1).
- The hook runs outside Slicer's main thread and puts actions on a queue that the frame tick reads, like voice commands. A hook on the main thread would lag the whole PC mouse during the 7 s subject load (Q2).
- The mouse stands in for the left stick. The wheel moves the highlight or steps a detail value. Left click does a right push, and right click does a left push. Any click opens a closed menu. Mouse movement does nothing in VR (Q3).
- The keyboard types only while the VR name keyboard is open. Keys appear in its field, Backspace deletes, Enter is Done and Esc cancels. Only letters, digits, `_` and `-` pass, the same set as the VR keys. The ray and A keep working (Q4).
- Leaving passthrough keeps the setting on but removes the hook. Returning to passthrough puts it back (Q5).
- The switch is off at every Slicer start (Q6).
- Clicks and the wheel are swallowed while the switch is on. Keys are swallowed only while the name keyboard is open, so the PC keyboard keeps working otherwise (Q7).
- One wheel notch moves one row or one value step. Wheel down moves the highlight down (Q8).
- The session log gains a "Mouse and keyboard" column that counts clicks, notches and typed keys (Q9).
- The README controls, docs/controls-and-performance.md and this record change. The slide deck does not (Q10).

## Working assumptions, not grilled

- The hook comes off when the headset session stops, so the PC mouse never stays captured after VR.
- Mouse movement passes to the PC. Only buttons and the wheel are swallowed.
- The row tab is green when on and red when off, like Passthrough.

## Built, 2026-12-18

The hook runs in a child process, `TractVRV1Lib/input_hook.py`, and not on a thread in Slicer as Q2 said. A thread's hook callback needs the Python lock, which Slicer holds through long main-thread work such as the subject load. Windows drops a low-level hook whose callback stalls past its timeout, and the PC mouse lags until then. The child speaks one line per event on its stdout and reads `typing 1` or `typing 0` on its stdin, and it exits when Slicer closes that pipe.

The frame tick starts the child when the switch is on in passthrough and stops it otherwise, so a mode change needs no hook of its own. Typed keys reach the VR keyboard through its own press, so they flash their key like a ray press.

A main-menu row without a right tab crashed the menu when highlighted. The grey Mouse and keyboard row hit it, and so did Surfaces on a subject without surfaces. The menu now hides the tab instead.

## Mac

TractVR cannot run on macOS, because SlicerVirtualReality has no OpenXR or OpenVR backend there, Quest Link has no Mac app, and SteamVR left macOS in 2020. The Windows-only hook therefore costs no platform.
