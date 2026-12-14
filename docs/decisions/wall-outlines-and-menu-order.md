date: 2026-12-14
sources: grill of 2026-12-14 on wall surface outlines, menu order, the MRI submenu and the value panel
status: built 2026-12-14 at 32ddd7b

# Wall surface outlines, menu order and the MRI submenu

The three wall MRI views draw the outlines of the shown FreeSurfer surfaces into their picture. This rejects outlines on the MRI slice in the 3D scene, where the surfaces already cross the slice. The outlines redraw only when a slice moves or the shown surfaces change, never while the bundle turns, so they cannot bring back the turning cost of the PC slice views.

## Settled answers

- Q1. The main rows run MRI, Structures shown, Surfaces, Tool features, Fiber features, Passthrough, Save fiber bundle, Stopping.
- Q2. Each outline takes its surface colour: pial cortex red, orig white.
- Q3. Outlines are 1 px wide, one wall pixel being 1 mm of brain.
- Q4. Outlines are solid and drawn over the structure colours.
- Q5. The MRI submenu becomes a features list of two rows, "Plane: Off/Axial/Coronal/Sagittal" and "Wall: A/C/S". The Off row and the plane rows go.
- Q6. The wall order sets the left-to-right order of the three wall views. A/C/S, S/A/C and C/S/A are the three rotations.
- Q7, Q9. Both rows work like Tool features and Fiber features. A right push opens the value panel, forward and back step through the values with wrap, and each step applies at once. A left push closes the panel. No grey Mode band.
- Q8. The wall order lasts for the Slicer session only and starts at A/C/S.
- Q10. The main row keeps reading "MRI: axial", without the wall order.
- Q11. In passthrough the Wall row is greyed out and a push does nothing.
- Q12. The value panel opens over the highlighted submenu row, same left edge, about 5 mm closer to the viewer.
- Q13. The value panel takes the width of the submenu under it.
- Q14. While the value panel is open, the submenu (background, text, tabs) shows at 50% opacity. The main menu stays at full strength.
- Q15. This applies to the value panels of Tool features, Fiber features and MRI.
- Q16. Where an outline crosses a 2 px plane line on the wall, the plane line stays on top.

## Ideas for later

- Save the wall order in Slicer's settings so the next session starts with it (Q8).
- Let the Wall row change the order in passthrough too, shown on return to the room (Q11).
