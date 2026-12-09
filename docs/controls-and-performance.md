# VR controls and their cost per frame

The headset shows a smooth image only when Slicer finishes each frame in time. A Quest 3 on Quest Link at 72 Hz gives Slicer 13.9 ms per frame. At 90 Hz it gives 11.1 ms. TractVR runs its controller code on the same thread as the rendering, so any command that takes longer than that drops a frame and the image stutters.

## Commands

The cost column is the main-thread time TractVR adds. It was measured in Slicer 5.12.3 without a headset, on `FiberBundle1.vtk` (1,272 fibers, 119,185 points), with a 20 mm tool. The headset column waits for the next session's `[VR][perf]` log.

| Command | Input | What it does | When it runs | Cost, headless | Cost, headset |
| --- | --- | --- | --- | --- | --- |
| Move the tool | Move and turn the left controller | The active cube or sphere follows the controller, 20 mm in front of it, and turns with it | Every frame | 0.06 ms | next session |
| Live cut check | Automatic | Checks whether the fibers inside the tool changed | At most every 100 ms, paused while the left stick turns the bundle | 0.4 ms | next session |
| Live cut refresh | Automatic | Hides the fibers that pass through the tool and recolours the rest | Only when the check finds a change | 21 ms | next session |
| Turn the bundle | Left stick left/right, forward/back | Turns or tilts the bundle around its centre | Every frame while the stick is pushed | headset only | next session |
| Roll the bundle | Left grip held + left stick left/right | Rolls the bundle around your line of sight | Every frame while the stick is pushed | headset only | next session |
| Switch tool | Left trigger | Switches between cube and sphere. The first press creates the other tool. | Once per press | 22 ms | next session |
| Resize tool | Left X shrinks, left Y grows | Changes the active tool by 5 mm, from 5 to 150 mm | Once per press | 24 ms | next session |
| Update fiber | Right B | Removes the fibers inside the tool for good. The tool flashes white. | Once per press | 43 ms | next session |
| Recentre | Right A | Brings the bundle to the centre of your view at the same distance | Once per press | headset only | next session |
| Headset tracking | Automatic | Adds up the headset distance and rotation for the session log | Every headset pose change | 0.01 ms | next session |

The per-frame commands stay far under the frame budget. The live cut refresh takes about one and a half frames, and it runs at most 10 times a second, so it can drop up to 10 frames a second while the tool crosses fibers. Each button press drops two or three frames once.

## Reading the log in the next session

TractVR prints `[VR][perf]` lines to the Slicer log every 10 s and once more for the whole session when you click **End**. The log is `%LOCALAPPDATA%/Temp/Slicer/Slicer_5.12.3_*.log`.

Each line gives the count, average, 95th percentile and maximum, in milliseconds. These lines show the format with made-up values:

```
[VR][perf] session | frame interval, stick at rest: n=6480 avg 13.9 p95 14.2 max 31.0 ms, 12 frames over 1.5x median
[VR][perf] session | frame interval, stick turning bundle: n=900 avg 13.9 p95 14.5 max 28.0 ms, 3 frames over 1.5x median
[VR][perf] session | Cut refresh, fibers changed: n=140 avg 21.1 p95 25.2 max 26.6 ms
```

The frame interval lines measure the whole frame, rendering included. If the turning line shows many more slow frames than the resting line while the TractVR command costs stay small, the time goes to Slicer or SlicerVR rather than to TractVR.

The tuning constants are at the top of `TractVRV1/TractVRV1.py`. `CUT_REFRESH_MS` sets how often the live cut may refresh. `PERF_REPORT_SECONDS` sets how often the log summary prints.
