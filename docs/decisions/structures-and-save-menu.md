date: 2026-12-11
sources: grill of 2026-12-10 and 2026-12-11, answers Q1 to Q16
status: built on feat/structures-save-menu, headset test pending

# Structures list, fiber bundle save and larger wall views

The menu gets a per-structure list with a None, Some, All switch and a save row with preset folders and generated names. It rejects one global Structures on/off row and a VR keyboard for the file name.

## Wall views

- The three views on the front wall grow from 1 m to about 1.85 m each, side by side across the 6 m wall with 10 cm gaps and margins, centred at 1.5 m (Q1).
- Each view still shows the whole FreeSurfer volume. Cropping to the brain was deferred because it could differ between subjects and datasets (Q2).
- The views blend in exactly the structures switched on (Q7).

## Main menu

The rows are MRI, Passthrough, Structures shown, Save fiber bundle and Stopping. The Structures on/off row is removed (Q3).

## Structures shown

- The list opens to the right of the menu, like the MRI plane list. The stick pushed left goes back to the main menu.
- Its top row is a mode switch. The stick pushed right cycles None, Some and All, shown by a red, orange or green tab (Q3).
- Only in Some can the highlight go down into the list. There, the stick pushed right switches one structure on or off.
- The Mode row has a dark grey background. Structures that are off show in light grey. The list opens with the structures that are on first and the rest in their aseg order. The order holds while the list stays open and is rebuilt when it reopens.
- Cycling the mode back to Some moves the structures it turns back on to the top of the list at once. Structures turned off keep their relative order below them until the list rolls back (2026-12-11).
- The list holds every aseg label with voxels, 43 for subject 101107. The grill counted 36 from `aseg.stats`, which leaves out cerebral white matter and cortex. Left and right are separate rows, and the left row sits directly above its right row (Q4).
- The list shows a window of about 12 rows that scrolls with the highlight. The panel is wide enough for the longest FreeSurfer name (Q8).
- At load the mode is Some, with left and right hippocampus and amygdala on (Q9).
- The Some set is kept while the user cycles through None and All, and comes back with Some (Q10).
- Every surface is built when the anatomy loads. It took 7.0 s for 43 labels at Slicer start, under the 10 s limit, so no surface is built later (Q11).
- All costs frame rate with 43 surfaces at 50% opacity. The user accepts it. `[VR][perf]` lines measure it, and decimation is the fallback (Q11).

## Save fiber bundle

- The submenu has three rows. Folder cycles the preset folders with the stick pushed right. Name shows the generated name, for example `FiberBundle1_cut_1530`. Save writes the `.vtk` file (Q12).
- After a save the Save row reads the saved file name and the menu stays open (Q12).
- The names carry a timestamp, so a save never overwrites an earlier one. The prefix is the bundle node's name (Q5, Q15).
- Save applies the current tool's cut first, as B does, so the file matches what the user sees (Q6).
- Save works before any cut and writes the bundle as loaded (Q14).
- The folders come from a `TRACTVR_SAVE_DIRS` list in `.slicerrc.py`. For testing it holds `C:\Users\bverreman\Documents\test_save_location_1` and `C:\Users\bverreman\Documents\test_save_location_2`. No desktop folder picker or prefix field is built (Q13, Q15).
- Save creates a missing folder (Q16, taken on the recommendation).

## Built

- Slicer 5.12.3 ships no FreeSurfer colour table, so `anatomy.py` holds the standard aseg names and colours. An unknown label shows as `Label N` in grey.
- Save writes the bundle node's polydata in its own space, the space of the loaded file, as binary legacy `.vtk`.

## Deferred

- A VR keyboard for the file name (Q5).
- Cropping the wall views to the brain (Q2).
