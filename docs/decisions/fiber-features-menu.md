date: 2026-12-14
sources: grill of 2026-12-14 with the project owner (Q1 to Q5), %TEMP%\Slicer\TractVR_native_stack_20261214_104112.txt, Slicer_5.12.3_34627_20261214_103527_449.log, headless Slicer check with FiberBundle1_cut_1328.vtk
status: built, headset check pending

# Fiber features list, see-through fibers without depth peeling

The headset view draws see-through fibers in one blended pass with depth peeling off. This rejects keeping depth peeling, which froze the headset, and dropping opacity for darkness alone (Q1). It replaces the thickness list of [thickness-submenu-and-fade-opacity](thickness-submenu-and-fade-opacity.md).

## The freeze of 2026-12-14 10:41

The headset stopped getting frames for about 3 s at the end of a test with see-through fibers at 80% opacity. The native stack shows the main thread in VTK's dual depth peeling pass, waiting on the graphics driver. Depth peeling redraws every see-through fiber several times per frame. The render took 27 ms per frame in that session against about 12 ms on 2026-12-11.

Headless, one 60% fade render took 3.1 ms with depth peeling and 0.2 ms without. Crossing see-through fibers may now layer in the wrong order. Thin lines make that hard to see.

## Fiber features list

- The main row reads "Fiber features" with no value (Q2).
- A right push opens the list Thickness, Opacity, Darkness. Each row shows its value and a yellow tab.
- A right push on a row opens a one-row panel beside it, as the thickness list did. Forward raises, back lowers, left goes back, and the dark right tab closes the menu (Q3).
- Thickness runs 1 to 10 px from 1 px. Opacity runs 10% to 100% from 60%. Darkness runs 0% to 90% from 10%. Every step is one unit or 10%. A fresh push wraps and a held stick stops at the end (Q4).
- 100% opacity with 0% darkness makes see-through fibers look like kept ones. The menu allows it (Q4).
- Thickness sets every fiber. Opacity and Darkness change the see-through fibers only. Slicer's 3D view on the PC follows all three, and the values last until Slicer closes (Q5).

## Controller rays

Thickness widened the red controller rays. VTK draws the rays after the scene without setting a line width, so they took the last fiber width left in the OpenGL state. TractVR now resets the line width to 1 px when the headset renderer ends each eye. A headless run cannot show the rays, so this waits on a headset check.
