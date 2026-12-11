date: 2026-12-10
sources: grill of 2026-12-10, answers Q1 to Q16
status: merged. The menu rows and the structures were replaced by structures-and-save-menu.md

# Anatomy menu: T1 slice and limbic structures in VR

TractVR shows one T1 slice and the hippocampus and amygdala in VR, chosen from a panel opened by the left menu button. It rejects a button that cycles planes without a panel, and Slicer's Qt panel shown in VR.

## What the user sees

- The left menu button (three bars) opens and closes a panel whose bottom edge sits 8 cm above the left controller, facing the headset (Q2, Q14).
- The panel has four rows: MRI, Structures on/off, Passthrough on/off and Stopping. Stopping ends the headset session through SlicerVR and leaves desktop Slicer and the session counters running. It does not run End, so the results are saved only when End is clicked. MRI unrolls a list to the right of the panel with Off, Axial, Coronal and Sagittal, in Slicer's order. The left stick pushed right unrolls it. Moving the highlight in the list shows that plane at once. Pushed left, the stick rolls the list back. The list is titled MRI plane and the panel is titled Menu. One plane shows at a time (Q14).
- Passthrough adds or removes the virtual room. The headset always runs OpenXR with passthrough, because re-creating the OpenXR session from the menu froze Slicer.
- While the panel is open, the left stick up/down moves the highlight. Right confirms a row of the panel: it opens the MRI plane list, or toggles Structures or Passthrough. Opaque tabs inside the ends of the highlight bar, pointing to its centre, show what a sideways push does: the panel colour closes the menu, yellow, the colour of the Menu title, opens the plane list, green or red shows an on or off row, and blue in the plane list rolls the list back. Each tab has a white outline. The yellow tab replaced the > that marked the MRI list. A push acts on its stronger axis only, so a diagonal push never moves the highlight and opens the list together. The bundle turn pauses until the panel closes (Q12, Q13).
- The left trigger moves the slice 1 mm down and the right trigger 1 mm up, with hold-to-repeat, whether the panel is open or closed. The MRI row shows the slice number. The left grip cycles cube, sphere and no tool, so the triggers no longer switch tools.
- The slice is opaque, with the default grey window (Q15).
- The left and right hippocampus and amygdala (aseg labels 17, 18, 53, 54) show as surfaces at 50% opacity in FreeSurfer colours. They are on by default and the panel turns them off (Q5, Q6).
- The slice and the structures move and turn with the bundle (Q3).
- In the room, the front wall shows three fixed views, axial, coronal and sagittal, at each plane's current slice. Each view shows its slice number in its bottom right corner. TractVR blends the structures into them at 50% in numpy and draws them as textures, so they cost no transparent rendering. The selected plane is framed in its Slicer colour, red for axial, green for coronal and yellow for sagittal, and its slice is marked as a line in that colour on the other two. Passthrough has no wall views, so nothing floats in the real room.
- Each plane's slice stops at the last slice with T1 above 5% of its maximum. The FreeSurfer volume has empty margins, so a limit at the volume edge let the slice step into black slices.
- The cube and sphere cut fibers only. They never hide the slice or the structures (Q8).

## Loading

- `.slicerrc.py` gets a `TRACTVR_FREESURFER_DIR` line beside `TRACTVR_FIBER_BUNDLE`, and Slicer preloads `mri/T1.mgz` and `mri/aseg.mgz` at start (Q7).
- The desktop panel gets one "Load anatomy" button that picks a FreeSurfer subject folder. It gets no slice controls (Q7, Q16).

## Prototype alignment

No bundle matches subject 101107 yet. The anatomy is shifted so its centre sits on the bundle's centre, so the feature can be judged with the test bundle. Drop the shift when matching data arrives (Q1, Q11).

## Costs accepted

- Four semi-transparent surfaces add transparent rendering to a frame already at 27 ms. The user accepts a drop. `[VR][perf]` lines measure it, and decimated surfaces are the fallback (Q9).
- The session-log CSV keeps its columns. Plane changes go to the Slicer log only (Q10).

## Menu button

The VTK-level manifest binds the left menu button to `nextcamerapose`. SlicerVR 5.12.3 ships its own manifest, which maps it to `left_menu_click`, so TractVR observes `LeftMenuClickEvent` and the view never jumps.
