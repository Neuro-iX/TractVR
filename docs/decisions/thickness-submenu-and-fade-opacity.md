date: 2026-12-14
sources: request of 2026-12-14 from the project owner, TractVRV1/TractVRV1.py (_stepFiberWidth, _attachFade, _menuStickUpDown), TractVRV1/TractVRV1Lib/vr_menu.py (_Panel.setArrows), headless Slicer check with FiberBundle1_cut_1328.vtk
status: built, headset check pending

# Thickness list on the left stick, see-through fibers at 80% opacity

This replaces the X/Y control of [fiber-thickness-and-none-list](fiber-thickness-and-none-list.md) and the half-brightness fade of [dark-tracks-in-step](dark-tracks-in-step.md).

## Fiber thickness list

- The Fiber thickness row now has a yellow tab, and a right push opens a one-row list titled Fiber thickness.
- The row reads the width, such as "5 px". Two white arrows on its right point up and down.
- Forward thickens by 1 px and back thins by 1 px, up to 10 px. Holding the stick repeats the step as in other lists.
- The width stops at 1 and 10 px instead of wrapping. A wrap from 10 to 1 px would throw away the width the user had built up. The arrow toward a limit turns grey there.
- The blue left tab rolls the list back. The right tab in the panel colour closes the menu, as in the MRI list.
- X and Y resize the tool on every row again.

## See-through fibers

- The fibers B would delete keep their full colour and draw at 80% opacity, for a red tool and a green tool alike.
- The request read "80% opacity". A reading of 20% opacity would hide them more. The value is one constant, FIBER_FADE_OPACITY.
- The bright fibers stay opaque.
