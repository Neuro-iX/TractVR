date: 2026-12-21
sources: grill of 2026-12-21, answers Q1 to Q18; docs/decisions/mouse-keyboard.md; vtkMRMLVirtualRealityViewNode ControllerModelsVisible in SlicerVirtualReality
status: built on feat/controller-grip; the remotes/Keyboard+Mouse switch and hidden controllers are superseded by keyboard-mouse-with-hands.md

# Keyboard+Mouse mode

In passthrough, TractVR switches fully between Remotes mode and Keyboard+Mouse mode, where the PC keyboard and mouse do every remote action. This rejects mouse and keyboard as a helper that runs beside the remotes, as built on 2026-12-18 in [mouse-keyboard.md](mouse-keyboard.md) (Q1).

## Settled

- The two modes are Remotes mode and Keyboard+Mouse mode. In Keyboard+Mouse mode every remote button, stick and hand pose does nothing, the left menu button included (Q1, Q7).
- The main-menu row reads **Switch to: Keyboard+Mouse** in Remotes mode and **Switch to: Remotes** in Keyboard+Mouse mode. A right push switches. Remotes mode is the default again, changed back by the user on 2026-12-22, after Keyboard+Mouse as default hid the drawn hands and remotes. Switching to it closes the menu. In the virtual room the row is grey and does nothing (Q6).
- Turning passthrough off returns to Remotes mode. Passthrough coming back returns to the mode last picked in the session, Keyboard+Mouse by default. Q13 had it stay in Remotes before the default changed.
- Pause or F12 switches between the modes in passthrough, both ways. In Remotes mode TractVR takes only those two keys and passes every other key and the mouse to the PC (Q5, Q14, Q16).
- Keyboard+Mouse mode hides the drawn controllers and their rays (Q8).
- The tool sits in the horizontal plane of the view and turns with the head. Mouse forward and back moves it away and closer, one to one, within the 10 to 200 mm Distance range, and the Tool features Distance row follows. Mouse left and right moves it sideways, one to one, up to 20 cm from the centre line. It never moves up or down in the view. It starts on the centre line at each mode start, and a middle click brings it back there at the same distance (Q4, Q9, Q12, Q15).
- Menu closed: the wheel steps the MRI slice 1 mm per notch, wheel up moves the slice up. Left click is Update Fiber, as B. Right click switches the selection type, as the right grip. Menu open: the wheel and clicks drive the menu as before (Q10).
- Keys (Q2, Q11): M opens and closes the menu. Space switches voice commands on and off, and TractVR listens all the time while they are on (user change of 2026-12-21, replacing Space held). W and S fly forward and back along the gaze, A and D fly left and right. The left and right arrows turn the bundle, the up and down arrows tilt it, and Q and E roll it. Page Up and Page Down move the MRI slice and repeat while held. Plus and minus grow and shrink the tool. T cycles cube, sphere and no tool. Ctrl+Z undoes the last cut. C brings the bundle to the centre of the view. F faces the MRI slice. With the menu open, the arrows drive it like the left stick, Enter is a right push and Esc closes it. While the name keyboard is open, keys type into the name as before.
- In Keyboard+Mouse mode a main-menu row **Keyboard+Mouse keys** shows below the switch row. A right push unrolls a read-only list of every key and mouse button, grouped by menu closed and menu open. Remotes mode hides the row (Q17).
- The menu does not open by itself on entry (Q18).

## Rejected

- Remotes still working in Keyboard+Mouse mode (Q1).
- "On in passthrough" and "Off in passthrough" as the row value, a setting remembered across the virtual room (Q6).
- A tool fixed at the view centre with depth only (Q12).
- The switch row unrolling the key list (Q17).

## Working assumptions, not grilled

- Keys other than the arrows, Enter and Esc keep their action while the menu is open, as the triggers and X and Y do today.
- Space does nothing while the name keyboard is open, because names allow no spaces.
- The mouse cursor stays still in Keyboard+Mouse mode, because TractVR takes mouse movement.
- The session log column is renamed "Keyboard+Mouse" and counts every key and mouse action of the mode.

## Taken at build time

- The tool sits the Distance value ahead of the eyes, the same distance it had from the remote. The user chose this on 2026-12-21 over a 30 cm base ahead of the eyes, which the first build used.
- The mouse moves the tool 0.03 mm per screen pixel, which is one to one for an 800 dpi mouse without pointer acceleration. Windows pointer speed and display scaling change the feel, so the value is a constant to tune after the headset check.
- The hook moves the PC cursor to the middle of its screen while the mode is on, so a cursor near an edge never stops the tool, and puts it back on leaving.
- SlicerVR's ControllerModelsVisible acts on OpenVR only, so TractVR hides the two OpenXR controller models itself. VTK draws each ray inside its model, so the rays go with them.
- A session timer drives the frame work every 11 ms in Keyboard+Mouse mode, and in Remotes mode whenever the left remote sends no pose for 50 ms. The left controller pose event stops when the remotes rest or are off. Before this, a session that started with the remotes resting never entered Keyboard+Mouse mode, never ran heard voice commands, and left the cube where it was created (2026-12-21).
- Alt and Windows key shortcuts still reach the PC, so Alt+Tab and the Start menu keep working.
