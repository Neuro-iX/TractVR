date: 2026-12-21
sources: grill of 2026-12-21, answers Q1 to Q11; headset session log of 17:12 on 2026-12-21
status: built on feat/controller-grip, headset check pending

# Fiber pin pinch, value voice, Stop session row

A short right hand pinch fixes the existing cutting tool as a 1 mm green sphere on the nearest fiber. This rejects a yellow highlight of the single picked fiber, built earlier the same day, and a second marker sphere beside the cutting tool (Q2, Q6).

## Why

The first headset test of the pick never picked. The log showed every right pinch either in a two-hand zoom or held past the 0.5 s limit, so each one recentred. Hand tracking reports the release late. The limit is now 1 s, and the log prints each pinch's length so the next session can tune it (Q1).

## What was settled

- Q2. The pinch moves the existing tool: sphere, positive, centred on the nearest point of the nearest fiber, fixed. The fiber is not cut. The positive preview keeps touched tracks bright and fades the rest, and that is the highlight.
- Q3. The sphere keeps whatever it touches, at the smallest size, 1 mm. A pinch is not precise enough to name one track, so exact single-fiber keeping was rejected.
- Q4. The sphere stays fixed in both Remotes and Keyboard+Mouse modes. It stays on its fiber when the bundle turns or zooms, because the pin is stored in the bundle's frame.
- Q5. A pinch with no fiber within 10 mm leaves the sphere and logs the distance.
- Q7. "increase" and "decrease" step the open value panel. They do nothing when no panel with up and down arrows is open. "up" and "down" were rejected as too short for Vosk.
- Q8. The last main row is Stop session. Its first pick or the voice command arms one shared 5 s window and the row reads Stop session: confirm. A second pick or "confirm" stops the session.
- Q9. The sphere is 1 mm, the smallest size on the ladder.
- Q10. Another short pinch moves the sphere to another fiber. A long pinch recentres and frees it. "unfix" and a mouse move free it too. The left hand does not free it.
- Q11. Freeing the sphere restores the earlier tool's shape, size and colour. Choosing another tool or no tool drops the pin without a restore.

## After the second headset test

The second test logged 20 short pinches between 0.11 s and 0.7 s, and long ones from 1.09 s. Pinch length was not the fault. Eighteen of the short pinches found no fiber within 10 mm of the hand pose, which is Meta's aim pose and sits back from the fingertips. The search now runs along the aim line from the hand to 10 cm ahead, every 5 mm, and takes the fiber nearest that line. The log gives how far ahead the fiber was, so the reach can be tuned. The long-pinch limit dropped to 0.8 s, still above every short pinch logged. A larger radius at the hand was rejected, because it would pick fibers beside the hand rather than at the fingertips.

## Two-hand move

Both pinches held now also move the bundle with the midpoint between the hands, one to one, up, down and sideways. Movement toward or away from the head is dropped, because hands apart and together already zoom. The midpoint is read in physical space, so the zoom's own shift of the viewer does not feed back into the move. One frame moves the bundle at most 5 cm, so a tracking jump cannot throw it.
