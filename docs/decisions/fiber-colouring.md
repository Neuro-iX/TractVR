date: 2026-12-15
sources: grill of 2026-12-15 with the project owner (Q1 to Q36), headless colouring of FiberBundle1_cut_1328.vtk (1259 fibers) with PythonSlicer, sheets TractVR-colouring-to-build.png, TractVR-colouring-ideas.png and TractVR-colouring-radial-centre.png in the owner's Documents folder
status: built on feat/fiber-colouring, headset check pending

# Fiber colouring list in Fiber features

The Fiber features list gets a "Colouring by" row that opens a list of colouring schemes. A right push on a scheme turns it on and turns the previous one off. This rejects a row that cycles schemes with each push, which takes too long once more schemes exist (Q27), and a one-shot Recolour action (Q1).

## The schemes

Every scheme gives each fiber one colour (Q12). Ranked schemes sort fibers by one value per fiber and spread the ranks over a 256-step blend (Q4). The blend runs from medium blue through cyan, green, yellow, orange, red and magenta to light pink-violet (Q5). Each fiber weighs the same in any average over the bundle, whatever its point count (Q6).

| Scheme | Value per fiber | Footer hint |
|---|---|---|
| Direction | Slicer's own mean fiber orientation colouring. It is the default and Slicer keeps it live after cuts (Q21). | red L-R, green A-P, blue S-I |
| Radial | Mean distance of the fiber's points from the bundle's density peak, in the plane across the main axis, ranked. | core blue, edge violet |
| Length | Sum of segment lengths, ranked on the same blend (Q14). | short blue, long violet |
| Distinct | Hue n × 0.618 for the n-th fiber in file order, brightness cycling 100%, 72% and 50% (Q13). | each fiber its own colour |
| Clusters | Fibers grouped by shape, one golden-ratio hue per group, largest group first. | one colour per group, grey strays |

Radial finds the main axis by fiber-weighted PCA. The bundle is cut into 12 slices along that axis. In each slice, points projected across the axis go into a 1 mm grid that is smoothed over 1.5 mm, and the brightest cell is that slice's peak. Each point measures from the peak blended between the two nearest slices (Q20). This rejects the centroid and a single peak. On the test bundle a single peak sat 0.7 mm from the centroid, while the slice peaks drifted 6 mm along the bundle's S-shape. Both measured the bend as much as core versus edge. Radial took 25 ms on the test bundle.

Clusters resamples each fiber to 12 points and joins a fiber to the nearest group whose mean point distance is under 10 mm, in either direction. The 10 mm stays fixed (Q23). Groups under 5 fibers share one grey (Q22). Grouping runs on a sample of 2000 fibers and assigns the rest to the nearest group, so a full bundle does not freeze the headset (Q24). On the test bundle it made 22 groups, two of them large (922 and 247 fibers), in 64 ms. The sample size must be measured on a full bundle before it is built.

The code keeps the schemes in one list of name and colour function, so a new scheme is a new row with no menu change.

## The list

- The row reads "Colouring by: Radial" (Q9). A right push opens the list in the third panel, where the value panels open (Q28).
- The highlight starts on the active scheme (Q29). The active scheme is written in white and the others in grey (Q30).
- An inactive scheme has a red tab on the right. The active scheme has no tab, because it cannot be turned off.
- A footer line under the list shows the hint of the highlighted scheme (Q16, Q32).
- A left push rolls the list back, as in the other lists.
- The scheme lasts until Slicer closes and colours a newly loaded bundle (Q15).

## Cuts and undo

Colours never change on their own after a cut (Q2, Q10). Opening the list does not recolour (Q33). Once the bundle differs from the one the active scheme last coloured, the active row shows a red tab, and a push reapplies the scheme to the fibers left (Q31). Direction never shows it, because Slicer keeps it current (Q35). Each cut stores the colours with the fibers it keeps, so undo restores the colours from just before that cut (Q11). An undo back to the coloured bundle removes the red tab (Q34).

See-through fibers outside the tool show each fiber's colour, darkened by Darkness (Q25). The PC 3D view shows the same colours (Q26).

## Tool row renamed

The tool features row "Colour" becomes "Selection type: negative / positive". The tool stays drawn red for negative and green for positive, and the right grip still switches it. The README names both the type and its colour (Q19).

## Rejected schemes

- Angle: the fiber's angle around the axis on the hue circle. The owner found it of little interest.
- Position: where the fiber's middle sits along the main axis. Of little interest.
- Curvature: total turning per length. It only singled out the loops, which Length shows better.
- Region: the pair of `end_label` values at the fiber's ends. On the test bundle 1250 of 1259 fibers carried 0 at both ends.

## Idea list

- A one-shot Recolour action (Q1).
- Saving colours in the written `.vtk` (Q8).
- An adjustable Clusters grouping distance (Q23).
