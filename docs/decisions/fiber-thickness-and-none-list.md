date: 2026-12-11
sources: grill of 2026-12-11 with the project owner, TractVRV1/TractVRV1Lib/vr_menu.py (MENU_MAIN_ROWS, _Tab), TractVRV1/TractVRV1Lib/anatomy.py (toggleStructure), FiberBundle1 line display node (line width 1 px, tubes off)
status: built, headset check pending

# Fiber thickness row, structure list in None, menu 10 cm higher

Fiber thickness sets the on-screen line width from 1 to 4 px with X and Y. It rejects 3D tubes, which would rebuild the bundle geometry on every cut while frames already take 60 to 160 ms (Q3). Fibers therefore look the same width at any distance.

## Fiber thickness

- A Fiber thickness row sits before Stopping: MRI, Passthrough, Structures shown, Save fiber bundle, Fiber thickness, Stopping.
- The row reads "Fiber thickness: 2 px" (Q5).
- X thins by 1 px and Y thickens by 1 px, only while the menu is open with the highlight on this row. Elsewhere X and Y keep resizing the tool (Q4).
- The width wraps both ways. X at 1 px goes to 4 px, and Y at 4 px goes to 1 px (Q6).
- The darker fibers get the same width (Q7).
- Slicer's 3D view on the PC shows the same width, because both views read one display node. The width lasts until Slicer closes (Q8).
- The left tab closes the menu as on other rows. The right side shows the white text "X/Y" instead of a tab. A right push does nothing on this row (Q9).

## Structure list in None

- In None the stick moves through the list, as in Some and All.
- Turning a structure on in None switches the mode to Some with only that structure on. This replaces the earlier Some set, as turning one off in All does (Q1).
- That structure moves to the first row under Mode, and the highlight follows it (Q2).
- Cycling the Mode row from None to Some still brings back the earlier Some set.

## Menu placement

- The menu opens 10 cm higher than before, along the room's vertical. It stays 45 cm ahead and 35° below the gaze before that lift.
