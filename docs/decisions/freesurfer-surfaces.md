date: 2026-12-14
sources: grill of 2026-12-14 on adding the FreeSurfer pial and orig surfaces
status: built 2026-12-14 at 2ea626c

# FreeSurfer surfaces in the headset

TractVR loads the lh/rh pial and orig surfaces through the SlicerFreeSurfer extension. This rejects a reader of its own inside TractVR for now (Q2). Slicer 5.12.3 alone cannot open these files. The extension's "FreeSurfer model" reader uses NiBabel and moves the points from FreeSurfer's tkregister space to scanner RAS itself. On 2026-12-14 lh.pial loaded within 0.5 mm of the aseg left cortex. The first load on a machine installs NiBabel with pip, which took 24 s once. Later loads took about 0.3 s per surface.

## Settled answers

- Q1. A separate Surfaces main row, just below Structures shown (Q10).
- Q2. The SlicerFreeSurfer extension reads the files. It is installed in Slicer 5.12.3 on this machine.
- Q3. The surfaces load with the anatomy folder, from `surf` next to `mri`. A missing file is skipped with one log line.
- Q4. Only lh.pial, rh.pial, lh.orig and rh.orig.
- Q5. Each surface is thinned at load to about 25%, about 67,000 triangles. Full detail is about 270,000 triangles per surface.
- Q6. Pial uses the aseg cortex red (205, 62, 78). Orig uses the aseg white matter white (245, 245, 245). Both are drawn at 50% opacity, like the structures.
- Q7. The surfaces start hidden, so the mode starts on None.
- Q8 and Q9. The headset wall views and the headset T1 slice show no surface outlines. The extension cannot draw them.
- Q10 and Q11. The list works like Structures shown. Any number of surfaces can show at once, including none. A right push toggles a row, and its tab is green when shown and red when hidden.
- Q12. Without the extension or without `surf`, the anatomy loads as today. The Surfaces row reads "no extension" or "no surfaces" in grey, and a right push does nothing.
- Q14. The list has a Mode row cycling None, Some and All, then the four toggle rows. The main row shows the mode, as Structures does.
- Q15. The PC's 2D slice views outline the shown surfaces, as Slicer does by default. Each bundle turn step then re-cuts every shown surface in the three 2D views. Measured after the build, a turn step cost 25 ms with both pial surfaces and 50 ms with all four, against 5 ms without. TractVR therefore pauses the PC slice views while the left stick turns the bundle. The T1 and aseg leave the bundle transform and the outlines hide. When the stick rests, both return in one catch-up of about 44 ms, and the outlines sit on the T1 again. A paused turn step costs about 2 ms. Leaving the T1 off the bundle transform for good had shifted the outlines away from the T1 in the PC views.
- Q16. Some starts with both pial surfaces.

## Possible improvements

- A TractVR reader of its own, about 25 lines, so no extension or NiBabel install is needed. It adds the T1 centre offset (c_ras, -1, -17.15, 19 mm for subject 101107) to each point.
- Surface outlines on the headset wall views and the headset T1 slice, by cutting each shown surface along the view plane.
