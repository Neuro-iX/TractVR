date: 2026-12-11
sources: grill of 2026-12-11 with the project owner, TractVRV1/TractVRV1.py (_ensureFadeNode, _configureFiberFilter), headless sweep of 22 tool positions and B presses
status: built, headset check pending

# Cut the dark tracks inside their own fiber node

The dark tracks now come from the extract filter of the "TractVR faded fibers" node itself, as the bright tracks come from the bundle's own filter. This rejects drawing the whole bundle dark behind the bright tracks, which costs nothing per cut but relies on a depth offset a headless test could not confirm (Q1).

## The defect

In the headset, a track sometimes flickered between bright and dark, and sometimes vanished until the tool moved. The dark tracks came from a separate extract filter feeding the fade node. The fade node redrew its output only when its own pipeline changed, so it always showed the previous cut. A track then sat in both sets, and the two copies fought in depth, or it sat in neither and vanished. A headless sweep found up to 1231 tracks in the wrong set after one move.

## The fix and its cost

- The fade node takes the bundle's mesh, turns on its markup selection and uses its own extract filter with the tool's implicit function.
- Over 22 tool positions in both colours, with B presses in between, no track was drawn twice or missed.
- Each cut refresh costs 9 to 24 ms more headless. The bright cut costs about 21 ms. Refreshes come at most every 100 ms, only while the fibers inside the tool change.

## Possible improvement

- Draw the whole bundle dark once, just behind the bright tracks, with a depth offset on the dark actor. This removes the per-cut cost. It needs a headset check that the bright tracks win at every angle and width.

## Startup freeze

The first build turned on the fade node's markup selection before giving its filter the tool's implicit function. The node then ran its filter once with an empty vtkPlanes, which logged one VTK error per fiber point, about 50 000 to 120 000 lines. Slicer froze at every start while it printed them. The fade node now gets the implicit function before the selection turns on and before it receives the bundle's mesh. A startup then logs no vtkPlanes error.
