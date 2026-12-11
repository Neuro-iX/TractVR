date: 2026-12-11
sources: grill of 2026-12-11 with the project owner, TractVRV1/TractVRV1.py (_onAButtonEvent, _onStickClick, _refreshCut, _placeMenu), TractVRV1/TractVRV1Lib/vr_menu.py (VRMenu.place)
status: built, headset check pending

# Keep or delete selection with A, darker tracks, menu below the gaze

A short press of A switches the cutting tool between red (delete what it touches) and green (keep what it touches). Tracks that B would delete show at 50% brightness instead of vanishing. It rejects hiding tracks live, as the red tool did before, and rejects true transparency for the faded tracks.

## Tool modes

- A short press of A, released before 2 s, switches the mode. The mode stays until the next short press (Q2).
- Red mode: tracks with any point inside the tool show at 50% brightness. B deletes them (Q3, Q8).
- Green mode: tracks with no point inside the tool show at 50% brightness. Tracks touching the tool keep full colour. B deletes the faded tracks (Q3, Q8).
- The tool keeps its colour after B, so the selection can be narrowed again (Q3).
- With no tool shown, every track has full colour and B does nothing (Q11).
- Fading uses a darker colour, fully opaque. True 80% opacity on every track would add transparent rendering on far more geometry than the 43 structures, which already slow the headset (Q4).

## Buttons

- Holding A for 2 s reconnects the headset. Pressing all four triggers and grips was considered and deferred (Q12 to Q14).
- A and X together do nothing. X does not resize while A is held, and releasing A after the chord does not switch the mode (Q5).
- Right stick click recentres the bundle in front of the viewer, in passthrough and in the room. In the room it moves the viewer, as flying does, and the room stays (Q1, Q7).

## Menu

- The menu opens 45 cm ahead and about 35 degrees below the gaze, level with the floor. It no longer floats above the left controller (Q9). A later grill lifted it 10 cm, see fiber-thickness-and-none-list.md.
- It stays fixed in the room while the viewer looks around. A head-locked panel was rejected as uncomfortable and impossible to look at directly (Q6).
- Flying 25 cm or more from where the menu opened closes it (Q6, Q10). The owner cut it from 1 m after the first headset test.

## Choices taken at implementation

- The reconnect fires once A has been held 2 s, while it is still down. Its release then does nothing.
- The mode switches on release, because a press may still become a reconnect.
- The mode is shared by the cube and the sphere and survives cycling the tool with the grip. A works with no tool shown.
- The green tool keeps the red tool's opacity.
- A recentre that moves the viewer 25 cm or more also closes an open menu, because it counts as a move.

## After the first headset test

- In green mode, B refuses to run when the tool touches no fiber and more than one fiber remains. A and B sit next to each other, and one mixed-up press would otherwise delete the whole bundle. Deleting a last single fiber stays allowed.
