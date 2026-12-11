date: 2026-12-11
sources: grill of 2026-12-11 with the project owner, TractVRV1/TractVRV1.py (_menuTick, MENU_STICK_PRESS), TractVRV1/TractVRV1Lib/vr_menu.py (_Panel.first, MENU_SUB_VISIBLE_ROWS), %TEMP%\Slicer\TractVR_native_stack_20261211_152832.txt
status: built, headset check pending

# Hold the left stick to scroll menus, pin the Mode row

Holding the left stick forward or back repeats the step at a fixed pace. It rejects a speed set by the stick tilt and the faster slice-trigger pace. Before this, each step needed a fresh push, so walking 43 structure labels took 43 pushes.

## Scrolling

- The first step comes on the push. After 0.4 s held, a step follows every 0.1 s, so the 43 labels pass in about 4 s (Q1).
- Every list and the main menu repeat this way, for forward and back only. Left and right stay one action per push, because they open, close and toggle (Q2).
- A fresh push past the last row wraps to the first, and past the first wraps to the last. A held stick stops at the end and does not wrap (Q4, Q6).
- Wrapping applies to every list and the main menu (Q7).

## Structure list

- The Mode row (None, Some, All) stays pinned as the first visible row, with its grey band. The 11 rows below it scroll (Q3).
- A thin divider under the Mode row shows where the scrolling part starts (Q3).

## Freeze of 2026-12-11 15:28

The headset stopped while the sagittal slice stepped with all 43 structures shown. The native stack shows Slicer's main thread blocked over 20 s in one Windows file-attribute query, inside a Qt file-system model sort. No TractVR frame is on the stack. The 12:51 freeze had a background file-model thread stuck in the same query. No file-system model exists right after start, so a widget creates one later. The freeze watcher runs in a separate process and cannot read Qt objects. So TractVR scans for file-system models on the main thread every 10 s during VR and logs a `[VR][files]` line when the list changes. The scan costs about 1 ms. A model with no Qt parent escapes the scan (Q5).

## Deferred

- Scroll speed set by the stick tilt (Q1 b).
- A faster repeat, as the slice triggers use (Q1 c).
