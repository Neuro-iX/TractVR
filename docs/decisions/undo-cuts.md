date: 2026-12-14
sources: grill of 2026-12-14 on an undo for fiber cuts
status: settled, not built

# Undo fiber cuts with A then X

Holding A and then pressing X undoes the last fiber cut, one cut per A press, with no redo. This rejects B+X, because B cuts on press and would cut before the chord formed (Q3). It also rejects undoing settings such as tool size or colour, which the same control already reverses (Q1).

## Settled answers

- Q1. Only fiber cuts are undone: B, the module's Update Fiber button and the cut that Save applies.
- Q2. Every cut since the bundle loaded can be undone. Each step keeps the bundle as it was before that cut. Loading a new bundle clears the history.
- Q3. The chord is A then X, not B+X.
- Q4. Undo is definitive. There is no redo, and the next cut starts from the restored bundle.
- Q5. The fibers come back and, with a tool shown, the tool flashes yellow, where B flashes white.
- Q6. With no cut left to undo, the chord does nothing but write a log line.
- Q7. The module panel gets an Undo button next to Update Fiber.
- Q8. The session log gets an undo count column after Nb Update.
- Q9. Undo never touches a saved file. A later save writes the restored bundle as a new file.
- Q10. Only A held, then X pressed, undoes. X then A does not, because X would shrink the tool first.
- Q11. Each undo needs a fresh A press. A second X press during the same A hold does nothing, as a safeguard.
- Q12. Holding A 2 s no longer reconnects the headset. A alone does nothing.
- Q13. The chord works with the menu open.

## Working assumptions

- The automatic reconnect after 5 s without headset frames stays. Q12 removes only the A hold.
- X pressed while A is held never shrinks the tool, as before.

## Ideas for later

- A manual headset reconnect on another control, to replace the A hold that Q12 removed.
