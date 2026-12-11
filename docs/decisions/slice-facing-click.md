date: 2026-12-11
sources: grill of 2026-12-11 with the project owner, TractVRV1/TractVRV1.py (_rotateBundle, _applyTurntableRotation)
status: built, headset check pending

# Left stick click turns the MRI slice to face the viewer

The left stick click turns the bundle so the shown MRI slice faces the viewer. It turns only the bundle, its slice and its structures, through the existing "TractVR bundle rotation" transform. It rejects turning the world around the viewer, which would also turn the room.

## What the click does

- It works only when an MRI plane is shown and the menu is closed. Otherwise the click does nothing in the headset and writes a log line (Q6).
- It turns the bundle about the bundle centre, the same pivot the left stick uses. The bundle stays anchored above the steps (Q3, Q5).
- The slice ends vertical. Its normal points at the viewer's head in the horizontal plane only. A viewer who looks down at the bundle tilts their head to read it (Q7).
- The slice's horizontal axis stays level with the real horizon, not with a tilted head (Q2).
- The side of the slice closer to the viewer stays facing the viewer. The other side would show the slice mirrored. The slice is semi-opaque, so the side seen decides which tracks it hides (Q1).
- Coronal and sagittal slices end with superior up. An axial slice keeps up whichever of anterior and posterior is closer to up before the click, because both readings are in use (Q8).
- The turn snaps at once, for now (Q4).
- A click on a slice that already faces the viewer flips it to show its other side, by turning it 180 degrees about the vertical (Q9).

## Rejected

- Turning the world around the viewer. In the room, that would turn the room and the wall views too. In passthrough the two look the same, so the bundle transform serves both modes with one path.
- A slice tilted back toward the viewer's eyes (Q7 a). The owner wants the head tilt to stay with the viewer.
- Matching the wall views' fixed facing side (Q1 a). It would ignore which tracks the semi-opaque slice hides.
- A second click that does nothing (Q9 a).

## Choices taken at implementation

- "Already facing" means the normal and the up axis are both within 5 degrees of the target.
- The closer side uses the full 3D direction to the head, so a slice lying flat below the viewer keeps its upper face toward them.
- When an axial slice lies flat, anterior and posterior are both level. The edge farther from the viewer then goes up, which is the smaller turn.
