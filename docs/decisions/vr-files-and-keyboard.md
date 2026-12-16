date: 2026-12-16
sources: grill of 2026-12-16, answers Q1 to Q14
status: built on feat/vr-files, headset check pending

# Load and save through a VR file explorer and keyboard

The menu gets a Load row and a file explorer driven by the left stick, and Save gets a ray-pointed keyboard for the name. This rejects a floating explorer window pointed with a ray (Q3), and it reverses the 2026-12-11 choice of preset folders only and no keyboard (structures-and-save-menu.md, Q5 and Q13). The same branch stops A+X from moving the view.

## A+X no longer moves the view

- Slicer's Quest binding sends A and X to two actions each. One is the button event TractVR uses for undo. The other is VTK's two-hand complex gesture, which moves, turns and zooms the scene while both are held. That gesture is the view change.
- TractVR blocks the complex gesture for the whole VR session (Q1). The blocker runs only when the gesture fires, so it costs nothing per frame.

## Loading

- From VR you can load a fiber bundle file and a FreeSurfer subject folder (Q2).
- A new main row Load sits just above Save fiber bundle. It unrolls Fiber bundle and Subject folder, and each opens the explorer (Q13).
- A new bundle replaces the current one. The undo history clears. Tool, colouring and fiber settings stay. With cuts not yet saved, the row first reads "Unsaved cuts, push again to load" (Q9).
- A new subject replaces the T1, structures, surfaces and wall views (Q10).
- For a bundle, the explorer lists folders and `.vtk` and `.vtp` files. For a subject, a folder holding `mri/T1.mgz` gets a green tab, and a right push loads it instead of opening it (Q11).
- The anatomy load takes about 7 s and the headset gets no frames meanwhile. TractVR shows "Loading subject…" first and accepts the freeze. Building surfaces a few per frame was rejected for now because a subject swap is rare (Q12).

## Explorer

- The explorer is a list in the existing menu. Forward and back move, right opens a folder or picks a file, left goes up a level (Q3).
- It lists local fixed drives and the user folder. It never queries network or disconnected drives, because a query on the disconnected S: drive froze Slicer for minutes (tractvr freeze of 2026-12-14). It opens in the last folder used (Q4).

## Saving

- The save list has Folder, Name and Save (Q14).
- Folder opens the explorer. The `TRACTVR_SAVE_DIRS` folders stay as shortcuts at its top, then "Save here" for the current folder (Q5). There is no New folder entry (Q14).
- Name opens a QWERTY keyboard filled with the generated name. Keys are letters, digits, `_`, `-`, Backspace, Clear and Done. Accents and the characters Windows forbids are left out (Q7).
- You point at keys with a ray from the right controller and type with the right A button. This replaces typing with the right trigger, settled in the second grill below.
- A typed name that exists gets `_2`, as today, and the Save row shows the final name. A save never overwrites a file (Q8).

## Second grill, 2026-12-16, after the first headset test

The right A button types the key the ray points at, and the right trigger does nothing while the keyboard is open. This rejects typing with the trigger, typing with both, and a repeating key. The explorer keeps the left stick and gains a hint line, which rejects picking explorer rows with the ray.

The user asked for A to type and asked how to explore folders. The 11:17 session log shows the explorer worked: two folders were chosen. The keyboard was opened twice, cancelled once, and no name was set.

- A types the pointed key when the button goes down (Q1).
- The right trigger neither types nor moves the slice while the keyboard is open (Q2).
- A presses on the keyboard never arm the A then X undo, so a name cannot undo a cut (Q3).
- One letter per press. Holding A does not repeat (Q4).
- The pressed key flashes for 0.15 s. There is no controller buzz (Q5).
- The explorer keeps the left stick: forward/back moves, right opens a folder or picks "Save here" or a shortcut, left goes up. A hint line at its bottom reads "Right: open · Left: up · Save here: choose" (Q6).

## Third grill, 2026-12-16: X closes, left stick click confirms, explorer mode marks

Built on feat/vr-files. The title is cut at 34 characters, the room a render showed before the icons.

X closes the explorer and the left stick click confirms, and the explorer shows a yellow contour, yellow side tabs and two button icons. This rejects the "Save here" row, closing with left at This PC, and a hint line that lists every control.

The headset session of 11:29 saved 227 fibers as `ft.vtk` with the A-typed name, so the keyboard and save path work.

- X closes the explorer and returns to the Load or Save list. The save folder and the loaded files stay as they were. X in the explorer never shrinks the tool or undoes a cut (Q1).
- After X, the explorer next opens in the last folder confirmed, not the folder browsed when X was pressed (Q2).
- Saving: the left stick click confirms the folder you are in, the one named in the title (Q3).
- Loading a bundle: the click loads the highlighted file and does nothing on a folder row. Loading a subject: the click loads the folder you are in when it holds `mri/T1.mgz`, otherwise the highlighted subject row (Q4).
- The "Save here" row is gone. The `TRACTVR_SAVE_DIRS` shortcut rows stay (Q5).
- Left at This PC does nothing. X is the only way out (Q6).
- A yellow contour borders the whole explorer panel while it is open (Q7).
- The left tab is yellow on every row (up a folder) and hidden at This PC. The right tab is yellow on folders (open) and green on files, subjects and shortcuts (Q8).
- The title row ends on the right with two yellow icons, each followed by one grey word. The stick icon is a ring with a filled dot, followed by "choose", or "load" when loading. The X icon is a filled circle with a dark X, followed by "close". A long title is cut with "..." before the icons (Q7, Q10, Q11, Q12).
- The hint line reads "Right: open · Left: up" (Q9, Q11).
