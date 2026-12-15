# VR controls and their cost per frame

The headset shows a smooth image only when Slicer finishes each frame in time. A Quest 3 on Quest Link at 72 Hz gives Slicer 13.9 ms per frame. At 90 Hz it gives 11.1 ms. TractVR runs its controller code on the same thread as the rendering, so any command that takes longer than that drops a frame and the image stutters.

## Commands

Both cost columns give the main-thread time TractVR adds. The headless column was measured in Slicer 5.12.3 without a headset, on `FiberBundle1.vtk` (1,272 fibers, 119,185 points), with a 20 mm tool. The headset column is the average from a 3.5-minute session on 2026-12-09 with the same bundle, on a Quest 3 over Quest Link with passthrough.

| Command | Input | What it does | When it runs | Cost, headless | Cost, headset |
| --- | --- | --- | --- | --- | --- |
| Move the tool | Move and turn the left controller | The active cube or sphere follows the controller, 40 mm in front of it by default, and turns with it. In VR, TractVR moves only the drawn shape each frame. Slicer's tool node catches up at the next cut check and before B. | Every frame | 0.02 ms | 4.5 ms (p95 12.7) before the change, not measured since |
| Live cut check | Automatic | Checks whether the fibers inside the tool changed | At most every 100 ms, paused while the left stick turns the bundle | 0.4 ms | 0.7 ms |
| Live cut refresh | Automatic | Makes the fibers B would delete see-through: those touching a red tool, or those not touching a green one. A second fiber node cuts them with its own filter and draws them through a copy of the colour table, 50% darker at 50% opacity by default. The headset view turns depth peeling off, so these fibers blend in one pass. | Only when the check finds a change | 21 ms before the dark tracks were fixed. The dark cut adds 9 to 24 ms headless. | 18 ms before the fix |
| Turn the bundle | Left stick left/right, forward/back | Turns or tilts the bundle around its centre. The T1 and aseg volumes stay off the bundle transform, so the PC's 2D slice views do not reslice them at each step. While the stick turns, the volumes leave the bundle transform and the surface outlines hide. Both return when the stick rests, in one 44 ms catch-up with all four surfaces shown. | Every frame while the stick is pushed | headset only | 0.4 ms. On 2026-12-14 a turn step cost 22 to 33 ms (p95) while the 2D views resliced, and the headset dropped to about 17 frames per second while turning. Headless, the step fell from 28 to 11-16 ms (p90). |
| Roll the bundle | Left grip held + left stick left/right | Rolls the bundle around your line of sight | Every frame while the stick is pushed | headset only | 0.4 ms |
| Cycle tool | Left grip, released without a roll | Cycles cube, sphere, no tool. With no tool, all fibers show. | Once per release | 22 ms, measured for the old cube and sphere switch | 20 ms, same |
| Resize tool | Left X shrinks, left Y grows | Steps the active tool through 1, 3, 5 mm, then multiples of 5 up to 50 mm | Once per press | 24 ms | 17 ms |
| Update fiber | Right B | Removes the see-through fibers for good. The tool flashes white and keeps its colour. A green tool touching no fiber refuses B unless one fiber is left. | Once per press | 43 ms | 66 ms |
| Place the steps | Automatic, passthrough off | Places three round floor steps in front of you and sets the bundle above them | Once, on the first headset pose after Start VR | not measured | not measured |
| Switch mode | Left stick right on the Passthrough row of the menu | Adds or removes the virtual room. The headset stays connected on OpenXR with passthrough. | Once per press | not measured | not measured |
| Keep or delete | Right A, short press | Switches the tool between red (delete what it touches) and green (keep what it touches). Switches on release. | Once per release | not measured | not measured |
| Undo cut | Right A held, then left X. Or Undo in the module. | Restores the bundle as it was before the last cut. One undo per A press, every cut since the bundle loaded, no redo. X does not shrink the tool while A is held. The session log counts undos in Nb Undo. | Once per chord | not measured | not measured |
| Fly | Right stick | Forward/back moves you along the headset gaze. Left/right moves you along the head's level right direction. In the room, without passthrough, forward is the gaze flattened onto the floor, so your height never changes. Speed is the Slicer VR motion speed, which TractVR sets to 0 during the session so Slicer's own controller-pointed flying stays off. | Every frame while pushed | not measured | not measured |
| Recentre | Right stick click, in both modes. Also runs once on the first headset pose in passthrough. | Brings the bundle to the centre of your view at the same distance. In the room it moves you level only, and the room stays. | Once per press | headset only | 1.8 ms |
| Menu | Left menu button | Opens or closes the menu 45 cm ahead and 35° below the gaze, then 10 cm higher, fixed in the room. Flying 25 cm away closes it. While it is open, the left stick drives the menu. | Every frame while open, for the stick and the distance check | not measured | not measured |
| Confirm menu row | Left stick right, menu open | On MRI, unrolls the MRI list. On Structures, unrolls the structure list. On Save fiber bundle, unrolls the save list. On Passthrough, switches the mode. On Stopping, closes the headset session and leaves Slicer running on the PC. | Once per push | not measured | not measured |
| MRI list | Left stick right on Plane or Wall switches to the next value. Forward/back moves between the rows, left rolls the list back. | Plane cycles Off, Axial, Coronal and Sagittal and shows each at once, with an orange tab, red on Off. Wall cycles A/C/S, S/A/C and C/S/A, the left-to-right order of the wall views, and is grey in passthrough. | Once per push, then every 0.1 s after 0.4 s held | not measured | not measured |
| Wall outlines | Automatic, with surfaces shown | Each wall view draws the shown surfaces as 1 px outlines. A view redraws only when its slice moves or the shown structures or surfaces change. | Once per change | 6 ms per view without surfaces, 10 ms with both pials, 13 ms with all four, headless | not measured |
| Structure list | Left stick right on Mode or a structure, forward/back in every mode, left to roll back | Cycles None, Some and All, or turns one structure on or off. Redraws the wall views. | Once per push | 17 ms headless with all 43 structures on the wall | not measured |
| Switch red and green | Right grip, or a right push on Selection type in Tool features | Switches the selection type between negative (red) and positive (green), also while the menu is open. A short press on A no longer does this. | Once per press | not measured | not measured |
| Tool features | Left stick right on Tool switches Cube, Sphere and Off, like the left grip. Right on Number shows or hides the fiber count inside the tool. Number size sets its height, 1 to 5 mm, 1 mm at start, and is grey while Number is Off. Forward raises, back lowers, in a Size or Distance panel. | Size steps the 1 … 50 mm ladder. Distance runs 10 to 200 mm in 10 mm steps, from the controller to the tool's near side, shared by both tools until Slicer closes. A fresh push wraps, a held stick stops at the end. | Once per press | not measured | not measured |
| Fiber features | Left stick right on Fibers shows or hides the bundle and greys the other rows while hidden. Forward raises, back lowers, in a feature panel. | Thickness sets every fiber's line width from 1 to 10 px, starting at 3 px. Opacity (10% to 100%) and Darkness (0% to 90%) change the see-through fibers only. A fresh push wraps, a held stick stops at the end. | Once per press | not measured | not measured |
| Colouring by | Left stick right on a scheme in the colouring list of Fiber features | Colours each fiber by Radial, Length, Distinct or Clusters, or hands back to Slicer's Direction colouring. After a cut, a push on the active scheme recolours the fibers left. | Once per press | Radial 34 ms, Length 9 ms, Distinct 6 ms, Clusters 64 ms on 1259 fibers. Radial 134 ms and Clusters 286 ms on 10 072 fibers, headless | not measured |
| Save fiber bundle | Left stick right on the Save row | Applies the cut and writes the bundle as `.vtk` to the chosen folder. | Once per press | 40 ms headless for 1272 fibers | not measured |
| Move the slice | Left trigger down, right trigger up | Moves the slice 1 mm, repeating while held, and stops at the last slice with head signal. Works with the menu open or closed. In the room, it also redraws that plane's wall view. | Once per step | 11 ms with the wall views | not measured |
| Headset tracking | Automatic | Adds up the headset distance and rotation for the session log | Every headset pose change | 0.01 ms | 0.04 ms |

In the headset, Slicer delivered a new image every 27 ms on average, about 36 per second, both with the stick at rest and while it turned the bundle. That is about twice the 13.9 ms budget, so the headset shows each image at least twice. About 1 frame in 11 at rest and 1 in 27 while turning took 40 ms or more, and those are the visible stutters.

TractVR's own per-frame work adds up to about 5 ms of each 27 ms frame. Almost all of it is the tool following the hand, which takes 4.5 ms in the headset against 0.06 ms headless. The extra time goes to Slicer reacting each time the tool moves. The other 22 ms per frame are spent outside TractVR's code, most likely in rendering.

## Reading the log in the next session

TractVR prints `[VR][perf]` lines to the Slicer log every 10 s and once more for the whole session when you click **End**. The log is `%LOCALAPPDATA%/Temp/Slicer/Slicer_5.12.3_*.log`.

Each line gives the count, average, 95th percentile and maximum, in milliseconds. These lines show the format with made-up values:

```
[VR][perf] session | frame interval, stick at rest: n=6480 avg 13.9 p95 14.2 max 31.0 ms, 12 frames over 1.5x median
[VR][perf] session | frame interval, stick turning bundle: n=900 avg 13.9 p95 14.5 max 28.0 ms, 3 frames over 1.5x median
[VR][perf] session | Cut refresh, fibers changed: n=140 avg 21.1 p95 25.2 max 26.6 ms
```

The frame interval lines measure the whole frame, rendering included. If the turning line shows many more slow frames than the resting line while the TractVR command costs stay small, the time goes to Slicer or SlicerVR rather than to TractVR.

A `[VR][stall]` line appears when the headset stops receiving frames for 2 s. It says when the last headset pose and the last left controller pose arrived. If frames had been flowing on that connection and stay stopped for 3 more seconds, TractVR reconnects the headset once, as holding A does, and logs how far the headset pose moved during the stall. It tries again only after frames flowed on the new connection, at most every 15 s. A last line reports when frames resume.

A `[VR][files]` line lists every Qt file-system model, its owner and its folder, each time that list changes. TractVR checks every 10 s during VR, at about 1 ms. Two freezes on 2026-12-11 blocked in such a model's file query, so the last `[VR][files]` line before a freeze names the suspect.

When the frame loop stalls for 5 s, TractVR writes the Python stacks to `%TEMP%\Slicer\TractVR_freeze_*.txt`. A freeze inside VTK, the OpenXR runtime or the GPU driver shows there as `<no Python frame>`. For that case a small watcher process starts with VR. It writes the native stack of every Slicer thread to `%TEMP%\Slicer\TractVR_native_stack_*.txt`, main thread first. It takes at most three such snapshots per session, 15 s apart. The module name on the main thread's top frames tells where the freeze sits: a `vtkRenderingOpenXR` or `LibOVRRT` frame points to SlicerVR's OpenXR loop, a `nvoglv64` or `atio6axx` frame to the GPU driver.

The `Render, both eyes` line shows where a frame's time goes. It and the frame interval lines name the scene: room or passthrough, the MRI plane and the structures, so one log compares them. It is the time Slicer takes to draw one frame for both eyes. A Quest 3 at 72 Hz needs it under 13.9 ms. Above that, Slicer delivers every second refresh at best, and the Quest fills the gaps with shifted old images. Fine wall patterns shimmer during those gaps.

The tuning constants are at the top of `TractVRV1/TractVRV1.py`. `CUT_REFRESH_MS` sets how often the live cut may refresh. `PERF_REPORT_SECONDS` sets how often the log summary prints.

## Decisions from the 2026-12-09 frame-time review

- **Tool drawing.** In VR, TractVR draws the tool with its own VTK actor and hides the tool's model in the VR view. It moves that actor every frame and moves Slicer's tool node only every 100 ms, at the cut check, and before B. Moving the node every frame cost 4.5 ms per frame because every Slicer view reacted to it. The cut reacts as fast as before because it already ran at most every 100 ms.
- **Room anchoring.** The room, the steps and the bundle share world space. TractVR places the room once, when the steps are placed, and never moves it after. Flying with the right stick moves you through the room, and the bundle stays above the table. An earlier version moved the room with every view change so it stayed around you. That cost a check every frame, and it left the bundle behind the table whenever the view moved.
- **Flying.** The right stick keeps flying in room mode, level with the floor at a constant height. It moves you, not the room, the steps or the bundle. TractVR flies you where the headset looks, not where the right controller points.
- **Steps cost.** On 2026-12-10, a frame rendered in 30.3 ms in the room and 27.9 ms in passthrough with the same MRI plane and structures. The whole room, the three steps included, costs about 2.4 ms per frame, so fewer steps would save under 1 ms.
- **Wall texture.** The walls use a 256-pixel copy of the tiles, blurred by 0.7 pixels, with 60% of the original contrast. In an offscreen test with a 1 cm sidestep, the image changed 44% less than with the 1k original, and the pattern stayed readable. A copy at 50% contrast changed even less but looked washed out. Going back to VRStage's plain walls was rejected because the tiles were wanted.
- **Target.** The first goal is a steady 28 ms, so every frame lands on the second 72 Hz refresh with no drops to 40 to 90 ms. A full 13.9 ms is the next goal if `Render, both eyes` shows frames close to it.
