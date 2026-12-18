date: 2026-12-18
sources: grill of 2026-12-18, answers Q1 to Q3; docs/decisions/mouse-keyboard.md
status: agreed, not built

# Typed name line replaces the VR keyboard

While Mouse and keyboard is on in passthrough, the Name row of the save list shows a single name line instead of the VR key grid. This rejects showing nothing in VR and reading the name on the Save row after Enter (Q1).

## Settled

- The name line sits where the keyboard's text field sits now. A hint under it reads "Type the name. Enter: done, Esc: cancel." (Q1)
- There is no ray, A does nothing, and voice stays off while the line shows, as with the VR keyboard (Q2).
- If passthrough switches off while typing, the key grid comes back holding the text typed so far, because the hook stops outside passthrough (Q3).
- The slide deck is updated after the feature is built, along with the mouse and keyboard work.
