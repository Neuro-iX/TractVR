date: 2026-12-18
sources: grill of 2026-12-18, answers Q4 to Q10; Meta passthrough camera API docs; TABLE_BELOW_HEAD_M and BUNDLE_CLEARANCE_M in TractVRV1.py
status: open, grill paused at Q11

# ArUco marker places the bundle in passthrough

The laptop webcam finds a printed ArUco marker, and the bundle settles over it once. This rejects placing the bundle by resting the left controller on the marker with no camera (Q7, the user wants the camera). It also rejects a marker handle the bundle follows live (Q4).

Slicer cannot read the Quest cameras. Meta's camera API exists only for apps on the headset, and over Link the PC gets the finished passthrough image but no frames. So a PC camera reads the marker. The laptop has one webcam, "USB2.0 IR UVC WebCam". Slicer's Python has no OpenCV.

## Settled

- The marker marks a spot once. It can go away after the bundle settles (Q4).
- The bundle's lowest point sits 5 cm above the marker, the clearance it keeps above its level in the room (Q5).
- A main-menu row, Marker, sits below Mouse and keyboard. It works in passthrough only, is grey in the room and is off at every Slicer start (Q6).
- The bundle turns to face the user across the marker, as the room does at Start VR (Q8).
- While a spot is set, a right stick click puts the bundle back over it instead of in front of the user (Q9).
- The spot lasts until Slicer closes and clears on a Start VR in a new place (Q10).

## Open, for the next grill

Each line carries the recommendation given, not yet answered.

- Q11. How TractVR learns the webcam's place in headset space. Recommended: touch the marker centre, then one corner, with the left controller tip. Rejected in the recommendation: a second marker taped to the controller.
- Q12. Marker type and size. Recommended: ArUco 4x4, id 0, printed 10 cm wide, with a print file in the repo.
- Q13. Webcam lens. Recommended: assume a 78 degree view and measure the error. Add a checkerboard lens calibration only if a 30 cm marker move lands more than 2 cm off.
- Q14. Marker row behaviour. Recommended: a right push reads the webcam for up to 3 s, averages, places, then closes the camera. The row reads "placed" with a green tab, or "not found" with the bundle left in place.
- Q15. Camera choice. Recommended: a camera list in the module panel, first camera by default.
- Q16. OpenCV install. Recommended: pip-install `opencv-python-headless` on the first Marker push, like the voice packages.
- Q17. Calibration life. Recommended: until Slicer closes, with a Calibrate step to redo it.

Calibration UI and the Calibrate row wait on Q11.
