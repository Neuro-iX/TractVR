date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q14; supersedes parts of keyboard-mouse-mode.md and remote-hand-switching.md
status: built on feat/controller-grip, headset check pending

# Keyboard+Mouse with hands, one input mode, and pointing back in the menu

Keyboard+Mouse becomes an on/off row that works only in hands mode, with pinches still working beside it. This rejects Keyboard+Mouse as a full switch that hides the hands and ignores every pinch, as settled on 2026-12-21 in [keyboard-mouse-mode.md](keyboard-mouse-mode.md). Remotes or hands also becomes one mode for both hands. This rejects a mode kept for each hand, as built at f8ede52 from [remote-hand-switching.md](remote-hand-switching.md).

## Settled

- The main-menu row reads **Keyboard+Mouse: on** or **Keyboard+Mouse: off**. A right push switches it. Off at start. Log lines and the panel use the same words, and "Remotes mode" no longer names the non-keyboard state (Q1).
- The row is grey in remotes mode and in the virtual room. A push on a grey row does nothing and logs why (Q2, Q3).
- Pause or F12 and the voice command refuse to turn Keyboard+Mouse on in remotes mode, with a log line (Q5).
- Remotes or hands is one mode for both hands. Remotes mode draws two remotes, hands mode two triangles, never one of each (Q2, user addition).
- Any remote button, trigger or stick press puts both hands in remotes mode. A right pinch puts both in hands mode only when no remote press came in the last 5 s. Remotes still for 5 s also switch back to hands. The left menu button counts for neither, because a left pinch sends the same event (Q7).
- A remote press while Keyboard+Mouse is on turns Keyboard+Mouse off and puts both hands in remotes mode. That press does nothing else (Q4, Q8).
- Keyboard+Mouse leaves hands mode on. The triangles stay drawn, and pinches keep working beside the keyboard and mouse (Q6).
- The pinch hints show in Keyboard+Mouse mode, as in plain hands mode (Q9).
- With the menu open, the right-hand pointer and pinch and the mouse wheel and keys all drive it. The last input wins (Q10).
- Superseded by [menu-pointer-tabs.md](menu-pointer-tabs.md): the ray now closes the panel in front at once, and the row that opened it keeps it open. Before: when the ray rests 0.3 s on a main-menu row while a submenu is open, the submenu closes, also on the row that opened it. That row is then highlighted. Resting on a submenu row closes a value, colour list or file browser panel the same way. The rule holds with remotes and hands (Q11 to Q14).

## Rejected

- Keyboard+Mouse staying on when a remote is picked up, with the remote ignored (Q4).
- Keyboard+Mouse hiding the hands and ignoring pinches, or showing triangles that do nothing (Q6).
- The last input switching remotes and hands at once. It flips the drawing with each press and pinch when one hand holds a remote. Better signals are in docs/ideas-for-improvement.md (Q7).
- A remote press that ends Keyboard+Mouse also doing its normal job, such as B updating the fiber (Q8).
- Closing the submenu the moment the ray crosses the main menu, which a sweep towards the bundle would trigger (Q11).
