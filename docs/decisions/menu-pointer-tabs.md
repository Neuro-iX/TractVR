date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q12; TractVRV1.py _menuPointTick and _menuPointBack; vr_menu.py BackDwell and _Tab
status: built on feat/controller-grip, headset check pending; replaces the 0.3 s back dwell of keyboard-mouse-with-hands.md; menu-swipe-rest.md adds a 0.1 s rest before a tab fires

# Menu pointer fires the tabs

The ray fires a tab by leaving the panel past it, with no pinch. This rejects a pinch or trigger to confirm the exit, because the menu should work by pointing alone (Q1). A ray landing on another row of a parent panel closes the panel in front at once. This rejects the 0.3 s rest built at 02ba660 (the user's request).

## Settled

- **Firing.** The ray fires the visible tab on the side where it leaves the panel in front. It fires once it is 0.5 cm past the panel edge, measured as seen in the headset after the menu's 2x scale (Q2).
- **Once per exit.** A tab fires once. The ray must come back onto the panel before it can fire again (Q3).
- **Which row.** The row that fires is the one highlighted when the ray left the panel, even when the ray leaves at a slant (Q12).
- **Growth.** The tab grows as the ray nears it. Growth starts 3 cm from the edge, at the highlighted row, and reaches 1.3 times the tab's size at the firing line (Q2, Q10).
- **Stop session.** The first exit past its red tab starts the 5 s confirm. A second exit within 5 s stops the session, as the stick does (Q4).
- **Closing the menu.** The left exit of the main menu closes the menu with no extra guard, because a pinch reopens it (Q4). The value panel's right tab, also in the panel colour, closes the menu the same way.
- **No tab.** Crossing beside a grey row, a title or a footer does nothing and logs nothing (Q5). A hidden tab never fires. This covers the main menu's tabs while a submenu is open (Q11).
- **Pinch and trigger.** They keep picking rows, the left-edge back zone stays, and the upper or lower half of a value row still raises or lowers it (Q6).
- **Closing a child panel.** The ray landing on another row of a parent panel closes the panel in front at once. Landing on the row that opened it keeps it open, because the ray passes that row on its way to the submenu (Q7). The rule holds at every depth. Another submenu row closes a value panel, colour list or file browser. Another main row closes both (Q8).
- **Which ray.** Both the right hand ray and the right remote ray fire tabs (Q9).

## Taken without a question

- **Leaving through the top or bottom.** It fires nothing. Q1 names only the sides.
- **Scrolling.** The ray resting on the top or bottom row of a long list still scrolls it.
