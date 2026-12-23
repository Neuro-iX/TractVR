date: 2026-12-23
sources: grill of 2026-12-23, answers Q1 to Q13; TractVRV1.py _menuPointTick and _menuTabFire; vr_menu.py TabCross and MENU_ROW_M
status: built on feat/controller-grip, headset check pending; amends menu-pointer-tabs.md

# A swipe needs a 0.1 s rest on the row

A tab fires only after the ray has rested 0.1 s on the highlighted row inside the panel. This rejects arming the swipe the moment the ray touches the panel, which d61f1d9 built, because a quick sweep across the menu fired tabs by accident. It also rejects the 0.3 ms in the request. One headset frame lasts about 11 ms, so 0.3 ms would never block anything. The user then chose 0.1 s over 0.3 s (Q1).

## Settled

- **The clock.** It restarts whenever the highlighted row changes, whether the ray, the stick, voice or a list scroll moved it (Q2).
- **Outside the panel.** The ray outside the panel highlights nothing, earns no arm and adds no time (Q3). Leaving and coming back restarts the clock from zero. The clock never resumes (Q10).
- **An earned arm.** Once the ray has rested 0.1 s on the panel, the arm holds while the ray crosses the 0.5 cm margin to the firing line (Q11).
- **An early exit.** Crossing the firing line before 0.1 s fires nothing. The ray must come back onto the panel and rest again. This rejects holding the fire until 0.1 s passes, because a late fire comes after the user has looked away (Q4).
- **Tab growth.** The tab grows only once the swipe is armed, so the growth tells the user the swipe will fire (Q5).
- **Value panel.** The ray highlights no row there, so the clock times the ray on the panel itself (Q6).
- **Which tabs.** The guard covers every tab, including closing the menu and both Stop session exits (Q7).
- **Closing a child panel.** Landing on another parent row still closes the child panel at once, with no rest (Q8).
- **Log.** Each blocked exit writes one `[VR][menu]` line with the panel, the side, the row and the time the ray spent on it (Q9).
- **Taller rows.** Every menu row is 1.2x taller, 22 mm to 26.4 mm local, 44 mm to 53 mm as seen at the menu's 2x scale. Text keeps its size. This rejects scaling the whole menu, which would widen every panel, and rejects reading 1.2 as the tab growth (Q12).
- **Row counts.** Panels keep their row counts and grow 1.2x in height. This rejects showing fewer rows in long lists (Q13).
