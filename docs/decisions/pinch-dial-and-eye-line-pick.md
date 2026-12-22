date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q12; headset session log of 10:14 on 2026-12-22
status: built on feat/controller-grip, headset check pending

# Pinch dial for MRI slices, eye-line fiber pick

A right hand pinch with a wrist turn steps the shown MRI slice. This rejects moving the pinched hand up and down, and drawing a circle with it (Q1). The fiber pick now follows the line from the eyes through the pinch. This rejects the hand's pointing line and a wider 30 mm side gap (Q5, Q11).

## Why

The 10:14 session logged short pinches that found the nearest fiber 1.2 m from the hand. The pointing line reached 100 mm, so a bundle at arm's length or beyond was never picked. The user sees the fiber behind the pinching fingers, so the line from the eyes through the pinch is where they aim. A 1 mm sphere on the first fiber along that line marks one chosen point in space.

The remote triggers already step slices. Bare hands had no slice control besides voice.

## What was settled

- Q1. The dial is a wrist turn about the hand's pointing axis, measured from the angle at the press.
- Q2. Once the turn passes the start threshold, the pinch is a dial for its whole length. It neither picks on release nor recentres at 0.8 s.
- Q3. The dial works only while an MRI slice is shown. A pinch that picks a menu row never dials. With no slice shown, the pinch works as before.
- Q4. Two pinch lengths stay: under 0.8 s picks, 0.8 s or more recentres. A third, very short class was rejected, because the logged short pinches run from 0.11 s to 0.7 s.
- Q5. The pick searches from the pinch outward along the eye-to-pinch line, to 300 mm, three times the old 100 mm reach. The accepted gap stays 10 mm.
- Q6. The dial is for bare hands only. The remote triggers keep their held stepping.
- Q7. The moving slice is the feedback. A log line closes each dial. A floating slice label beside the hand was rejected for now.
- Q8. A turn to the right moves the slice the same way as the right remote trigger, so the slice number goes up. A turn to the left goes back. The direction does not depend on where the viewer stands.
- Q9. The dial sets the position: 1 mm per 5° after a 15° start threshold. A speed dial, where a held turn keeps stepping, was rejected because the slice should stop when the wrist stops.
- Q10. The search walks outward from the pinch in 5 mm steps and stops at the first step with a fiber within 10 mm. The stretch between the eyes and the hand is not searched for now. docs/ideas-for-improvement.md keeps that as an idea.
- Q11. The eye line replaces the hand's pointing line, with no fallback, so one line decides the pick.
- Q12. The line starts at Meta's hand aim pose, with no fingertip offset.
- The eye point is the headset pose.

## Circles replace the wrist turn

Small circles drawn with the pinched right hand now step the slice. They replace the wrist turn of Q1 at the user's request after the 11:14 headset session of 2026-12-22. That session showed the wrist dial worked: two dials moved the slice 34 mm and 39 mm.

The circle is read as the user sees it, in the plane across the line from the eyes to the hand. The hand path is sampled every 5 mm of travel. The turn of the path direction between samples adds up, so the circle needs no centre and can drift. A turn over 90° between two samples is tracking noise and is dropped. A clockwise circle goes forward, the same way as the right remote trigger. The dial starts after 120° of circling, a third of a circle, and then moves the slice 1 mm per 30°, so 12 mm per full circle. A pinch held still or moved in a line never starts it, so the short pick and the long recentre work as before.
