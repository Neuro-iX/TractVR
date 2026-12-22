date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q12; Slicer_5.12.3_34627_20261222_135732_227.log; xr_controller_models/openxr_controllermodels.json in SlicerVirtualReality
status: built; the per hand mode is superseded by keyboard-mouse-with-hands.md, where both hands switch together

# Switching between remotes and hands

TractVR keeps a remotes or hands mode for each hand and changes only what it draws, not what it listens to. This rejects ignoring remote input in hands mode, or hand input in remotes mode, because the Meta runtime only sends what is really in the hand, so ignoring it would drop real presses (Q1). It also rejects any VTK or SlicerVirtualReality build for now. Those routes wait in docs/ideas-for-improvement.md.

## The bug

In the 13:57 session of 2026-12-22, the remote models stayed drawn on the hands until near the end of the session. The runtime picks remotes or hands per hand within seconds: the log shows right hand pinches and right remote buttons two seconds apart. SlicerVirtualReality maps a model only for the remote profile, so VTK may keep the last remote model while the runtime reports hands.

## What was settled

- Q1. A mode changes what TractVR draws: remote models shown or hidden, and the command hints on the remotes or on the wrists. Input is never ignored.
- Q2. First, TractVR adds a `/interaction_profiles/khr/simple_controller` entry with its own hand model to `openxr_controllermodels.json`, as it already rewrites the remote models. If VTK then swaps models on each runtime switch, no check is needed for the drawing. One headset run settles it.
- Q11. The hand model is one small flat triangle pointing forward along the aim pose.
- Q12. An offscreen render timing compares the triangle with the current remote model of 3342 points, 1000 draws each. The next headset run's `Render, both eyes` line confirms it.
- Q3. Each hand switches on its own.
- Q8. A session starts in hands mode.
- Q4 and Q9. A hand goes to remotes mode on a remote-only event: a button, grip, trigger or thumbstick event. Movement does not count, because in hands mode a moving hand and a moving remote reach TractVR through the same pose.
- Q10. A hand pinch on a hand in remotes mode switches it to hands mode at once.
- Q5 and Q6. A hand in remotes mode goes to hands mode after 5 s still. Twice a second TractVR compares that hand's pose with an anchor. A move over 5 mm or 3 degrees resets the anchor and the timer. Stillness alone counts. A surface or flat-pose test was rejected, because it would miss a remote resting on a lap. The check runs only for a hand in remotes mode.
- Q7. Keyboard+Mouse mode keeps the remotes hidden and pauses switching. Switching resumes when the mode ends. The remotes-or-hands mode it resumes in is not settled. See the open point.

## Open

- After Q8, a lifted remote shows no model until a remote-only event, unless the Q2 entry makes VTK swap the model itself. The Q2 headset run settles whether this gap is visible.
- If the runtime keeps reporting a resting remote, a bare hand on that side sends no pinch. Hiding the model then makes the hand look free when it is not. Only the Quest's own auto switch setting, or a build from the ideas list, removes this.
- Q7's "resumes in remotes mode" predates Q8's hands mode at start. The build resumes in hands mode, so both match.
- The left pinch and the left remote menu button reach TractVR as the same event, so only stillness moves the left hand back to hands mode.
- Settled by the 14:50 headset session: VTK keeps the first model it loads for each hand and never swaps it when the profile changes. Python cannot reach the profile or the device handles to force a reload. TractVR now hides VTK's models and draws its own remote or triangle for each hand, following its mode. This needs the extension's own vtkmodules wrappers, which Slicer leaves off the Python path, so TractVR adds them at start.

## Remote texture

Before ffd919f, SlicerVirtualReality handed the Quest .glb file to the OpenXR render window of VTK. That window loads the controller model itself, uploads its texture once and draws it with its own shader in each eye, outside the scene's actors. It showed the texture the right way up.

Since ffd919f, TractVR reads the same file with vtkGLTFReader and draws it as an ordinary textured actor. The reader stores the 2048 x 2048 texture with its bottom row first, as VTK images are. It keeps the file's texture coordinates, which count rows from the top. Every point therefore read the mirrored row of the texture. The black face landed on the grip and the white grip on the face, which looked like an offset. TractVR now flips each point's V coordinate to 1 - V when it loads the model. An offscreen render shows the black face with A, B and the Meta button, and a white grip.
