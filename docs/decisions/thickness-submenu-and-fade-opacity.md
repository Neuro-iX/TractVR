date: 2026-12-14
sources: request of 2026-12-14 from the project owner, TractVRV1/TractVRV1.py (_stepFiberWidth, _attachFade, _menuStickUpDown), TractVRV1/TractVRV1Lib/vr_menu.py (_Panel.setArrows), headless Slicer check with FiberBundle1_cut_1328.vtk
status: superseded by fiber-features-menu.md

# Thickness list on the left stick, see-through fibers at 60% opacity

This replaces the X/Y control of [fiber-thickness-and-none-list](fiber-thickness-and-none-list.md) and the half-brightness fade of [dark-tracks-in-step](dark-tracks-in-step.md).

## Fiber thickness list

- The Fiber thickness row now has a yellow tab, and a right push opens a one-row list titled Fiber thickness.
- The row reads the width, such as "5 px". Two white arrows on its right point up and down.
- Forward thickens by 1 px and back thins by 1 px, up to 10 px. Holding the stick repeats the step as in other lists.
- A fresh push past 10 px goes to 1 px, and past 1 px goes to 10 px, as in every other list. A held stick stops at the end.
- The first build stopped at both ends and greyed the arrow there. The owner asked for the wrap after a headset test on 2026-12-14, so both arrows stay white.
- The blue left tab rolls the list back. The right tab in the panel colour closes the menu, as in the MRI list.
- X and Y resize the tool on every row again.

## See-through fibers

- The fibers B would delete draw 10% darker at 60% opacity, for a red tool and a green tool alike. The constants are FIBER_FADE and FIBER_FADE_OPACITY.
- The first build used full colour at 80% opacity. In the headset at 4 px the owner saw no difference between the two sets.
- The bright fibers stay opaque.
