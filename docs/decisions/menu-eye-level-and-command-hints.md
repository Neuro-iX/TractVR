date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q14; TractVRV1/TractVRV1.py (_placeMenu, MENU_AHEAD_M, MENU_BELOW_GAZE_DEG, MENU_LIFT_M); SlicerVirtualReality meta_quest_touch_plus right.orig.glb
status: built on feat/controller-grip, headset check pending

# Menu at eye level, command hints on the remotes and hands

The menu opens 70 cm ahead at eye level and faces the eyes. This rejects the old place, 90 cm out on a line 35° below the gaze and then lifted 10 cm, which put the menu centre about 42 cm below the eyes. Command hints show what each button or pinch does at that moment. This rejects one card per remote listing every button, and labels drawn on the buttons themselves.

## Menu

- Q1. The menu centre sits at eye height, straight ahead.
- Q2. Only the level direction of the gaze sets where it appears. Looking down at the bundle does not lower it.
- Q3. It opens 70 cm ahead, down from 90 cm.
- The menu already turned to face the head. It looked tilted only because it sat low in the view.

## Hints

- Q4. Remotes mode and hands get hints. Keyboard+Mouse mode gets none, because the menu has a Keyboard+Mouse keys row.
- Q5. Hints are on at start. A main menu row "Hints: On/Off" and the voice word "hints" switch them (Q10).
- Q6. A label shows what its button does now. The trigger reads one thing with the menu open and another with an MRI slice shown.
- Q7. On the remotes, each button gets its own label with a short leader line to the button, in the style of Google Earth VR. SlicerVR's Quest model is one mesh with no button nodes, so the button positions are measured by hand on the mesh.
- Q8. With bare hands, a small card follows each hand above the back of the wrist.
- Q9. Hints stay while the menu is open and show the menu actions.
- Q11. Hints use the menu style, white text on a dark translucent background, about 6 mm text. The labels sit beside the remote, never on the buttons.
- Q12. Labels go on the outer side: left remote labels to its left, right remote labels to its right. Labels between the hands would overlap each other and the bundle.
- Q13. A button that does nothing at that moment shows no label.
- Q14. TractVR cannot ask the headset whether remotes or bare hands are in use. The hints follow the last input: a pinch shows the hand cards, a remote button shows the remote labels.
