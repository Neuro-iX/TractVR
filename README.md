# TractVR

## Overview
TractVR is a 3D Slicer module developed for interactive tractography cleaning and manipulation in virtual reality. It is intended to support routine professional use through immersive visualization and direct interaction with fiber bundles. The module relies on functionalities provided by the [SlicerVirtualReality](https://github.com/KitwareMedical/SlicerVirtualReality) extension within 3D Slicer

[Demo video of TractVR](https://etsmtl365-my.sharepoint.com/:v:/g/personal/sylvain_bouix_etsmtl_ca/IQB_sn0tMeV1TKlLqOjRbw6dAVOCsrOC13_3xfgKTJsY1I0?e=76V5iR)

## Repository context
This repository contains the operational virtual reality module intended for routine professional use. It is separate from the repositories developed specifically for the experimental user study

## Related repositories
- [TractDesktop](https://github.com/TinaNant28/TractDesktop) – operational desktop module for routine professional use
- [TractVRRandomisation](https://github.com/TinaNant28/TractVRRandomization) – study planning and session randomization module
- [TractVR_UserStudy](https://github.com/TinaNant28/TractVR_UserStudy) – VR module used in the experimental study
- [TractDesktop_UserStudy](https://github.com/TinaNant28/TractDesktop_UserStudy) – desktop module used in the experimental study

## Main features
- Virtual reality visualization of tractography data
- Interactive manipulation and cleaning of fiber bundles
- Immersive interaction through VR controllers
- Integration within a 3D Slicer workflow
- Use of VR functionalities provided by SlicerVirtualReality (SlicerVR)

## Intended users
This module is intended for trained professionals using tractography tools in a virtual reality environment.

## Dependencies
- Windows 10 version 1903 or later, or Windows 11, 64-bit
- An NVIDIA RTX 20 series graphics card or better, as Meta recommends for Link
- A Meta Quest 3 with a USB 3 cable
- Meta Horizon Link, the Quest Link PC app, as the OpenXR runtime. TractVR does not use SteamVR. Uninstall SteamVR if it is on the PC, because it can take over the OpenXR runtime and stop VR from starting.
- 3D Slicer 5.12.3, the only version tested
- SlicerVirtualReality extension
- SlicerDMRI extension, for loading fiber bundles
- SlicerFreeSurfer extension, for the FreeSurfer pial and orig surfaces. Without it, the rest of the anatomy still loads.

## Installation
Install in this order.

1. Update Windows and the NVIDIA driver. On a laptop with two graphics chips, set `Slicer.exe` and the Meta Horizon Link app to **High performance** under **Settings > System > Display > Graphics**, so they run on the NVIDIA card.
2. Install the Meta Horizon Link app from meta.com and sign in with the Meta account of the headset. Under **Devices**, add the Quest 3 with **Link (cable)** on a USB 3 port.
3. In the Link app, open **Settings > General**. Turn on **Unknown sources**, because Slicer is not a Meta store app. Set Meta Horizon Link as the active OpenXR runtime. Uninstall SteamVR from Steam if it is installed. A SteamVR install can take the runtime role over, and then VR stops starting.
4. Install 3D Slicer 5.12.3, and start it from the Start menu entry.
5. In the Extensions Manager, install SlicerVirtualReality and SlicerDMRI, and SlicerFreeSurfer for the surfaces. Restart Slicer. The first surface load installs the NiBabel Python package, which takes about 25 s once.
6. Clone or download this repository.
7. In 3D Slicer, open **Edit > Application Settings > Modules** and add the `TractVRV1` folder of this repository to **Additional module paths**.
8. Restart 3D Slicer.
9. For voice commands, turn on **Let desktop apps access your microphone** in the Windows privacy settings. The first tick of **Voice commands** needs internet once, to install Vosk and download its model.
10. Off the ETS network, for example on a phone hotspot, connect the ETS VPN before starting Slicer. Without it, Slicer freezes for minutes when it reaches the mapped ETS network drive.
11. For passthrough, the Meta account needs developer mode and the Link app needs passthrough over Link. [docs/passthrough.md](docs/passthrough.md) walks through both.

## Usage
1. Launch **3D Slicer**
2. Open the **TractVRV1** module
3. Load the fiber bundle
4. Click on **Create cube** or **Create sphere** to create the tool used for fiber editing. Both buttons refuse to run until a fiber bundle is loaded. The slider sets the size of the active tool, from 1 to 50 mm.
5. Connect the headset with the cable, then open **Quick Settings** in the headset and launch **Quest Link**
6. Start the VR environment by clicking on **Start VR**
7. In the VR environment, the red tool follows your left controller, 120 mm in front of it by default. Move it to the region where fibers need to be removed. The fibers passing through it turn see-through. Press the side grip on the right controller to switch the selection type to positive, and the tool turns green. A positive (green) tool keeps the fibers it touches solid and makes all the others see-through. Press the grip again to go back to negative (red).
8. Press **B** on the right controller, or click **Update Fiber** in the module, to remove the see-through fibers. The tool keeps its colour. The tool flashes white to confirm. To bring back the fibers of the last cut, hold **A** and press **X**, or click **Undo** in the module.
9. Repeat the move and update steps as needed until the fiber bundle is cleaned
10. When the task is completed, click on **End** in the TractVR module
11. To start over, or to load a new version of TractVR, click **Restart Slicer** below **End**. If a session is running, Slicer asks first, because the session's results are saved only by **End**.

### Open a bundle and the cube at every start
Slicer runs `%USERPROFILE%\.slicerrc.py` each time it starts. Save this in that file, with the path of your bundle, of a FreeSurfer subject folder and of the folders the VR menu saves bundles to. Slicer then loads the bundle and the anatomy, opens TractVRV1 and creates the cube, so usage starts at step 5. Leave `TRACTVR_FREESURFER_DIR` empty to skip the anatomy.

```python
TRACTVR_FIBER_BUNDLE = r"C:\path\to\FiberBundle.vtk"
TRACTVR_FREESURFER_DIR = r"C:\path\to\subject_freesurfer"
TRACTVR_SAVE_DIRS = [r"C:\path\to\saves_1", r"C:\path\to\saves_2"]


def _openTractVR():
    import os
    import slicer
    if slicer.util.mainWindow() is None or not os.path.exists(TRACTVR_FIBER_BUNDLE):
        return
    slicer.util.loadFiberBundle(TRACTVR_FIBER_BUNDLE)
    slicer.util.selectModule("TractVRV1")
    widget = slicer.util.getModuleWidget("TractVRV1")
    if hasattr(widget.logic, "setSaveFolders"):
        widget.logic.setSaveFolders(TRACTVR_SAVE_DIRS)
    if TRACTVR_FREESURFER_DIR and hasattr(widget.logic, "loadAnatomy"):
        widget.logic.loadAnatomy(TRACTVR_FREESURFER_DIR)
    widget.ui.cubeButton.click()


qt.QTimer.singleShot(0, _openTractVR)
```

Slicer starts normally when the file is missing or the bundle path does not exist. The file does nothing in runs without a main window, such as `--no-main-window` scripts. Slicer runs this file after its startup signal, so the timer is what starts the function. Delete or rename the file to stop it.

### VR controls
| Control | Action |
| --- | --- |
| Move and turn the left controller | Move and turn the cube. The sphere follows the hand position only, so turning the hand alone costs no re-cut. |
| Left grip, press and release | Cycle the tool: cube, sphere, no tool, then cube again. With no tool, no fibers are cut. |
| Left trigger | Move the MRI slice 1 mm down. Hold to keep moving. The slice stops at the last slice that holds head signal, in each plane and both directions. |
| Right trigger | Move the MRI slice 1 mm up. Hold to keep moving. |
| Left **X** | Shrink the active tool one step: 50, 45 … 10, 5, 3, 1 mm |
| Left **Y** | Grow the active tool one step: 1, 3, 5, 10 … 50 mm |
| Right **B** | Update Fiber: remove the see-through fibers for good. With no tool shown, B does nothing. A green tool that touches no fiber refuses B, so one mistaken press cannot delete the whole bundle. A last single fiber can still be deleted. |
| Right grip (side button) | Switch the selection type between negative (red tool) and positive (green tool). A negative tool makes the fibers it touches see-through. A positive tool makes every fiber it does not touch see-through. The selection type stays until the next press and is shared by the cube and the sphere. It also works while the menu is open. With no tool shown, it does not change. See-through fibers start 50% darker at 50% opacity. The Fiber features list changes both. |
| Right **A** held, then left **X** | Undo the last fiber cut, from B, Update Fiber or Save. The fibers come back and the tool flashes yellow. Each undo needs a fresh press of A, so a second X during the same hold does nothing. You can undo every cut since the bundle loaded, one at a time. There is no redo, and the next cut starts from the restored bundle. A file already saved stays as it is. With nothing left to undo, nothing happens. X never shrinks the tool while A is held, and X held before A does not undo. It works with the menu open. The Undo button in the module does the same. |
| Right **A** alone | Switch voice commands on or off when you release it. See Voice commands below. It no longer reconnects the headset. TractVR reconnects on its own after 5 s without headset images, and keeps the session counters. **Start VR** also reconnects, but it restarts the session counters. |
| Right stick | Fly where you look: forward/back along your gaze, left/right level with the floor. In the room, without passthrough, you stay at the same height and forward follows your gaze flattened onto the floor. |
| Right stick click | Bring the fiber bundle to the centre of your view, at the same distance. In the room it moves you, as flying does, and the room stays. It moves you level only, so your height stays the same. |
| Left stick click | With an MRI plane shown and the menu closed: turn the bundle about its centre so the slice stands vertical and faces you. The side closer to you stays toward you. Coronal and sagittal end superior up. Axial keeps up whichever of anterior and posterior was closer to up. Click again to see the other side. |
| Left thumbstick left/right | Turn the fiber bundle around the vertical axis |
| Left thumbstick forward/back | Tilt the fiber bundle toward or away from you |
| Left grip held + left thumbstick left/right | Roll the fiber bundle around your line of sight. A grip press that rolls does not cycle the tool. |
| Left menu button (three bars) | Open or close the panel titled Menu. It opens 90 cm ahead of you, at twice its first size, and 35° below your gaze, then 10 cm higher, level with the floor, and then stays fixed in the room. Flying 25 cm or more away from where it opened closes it, and so does a recentre that moves you that far. Its rows are MRI, Structures, Surfaces, Tool features, Fiber features, Passthrough, Keyboard+Mouse, Load, Save fiber bundle, Voice commands and Stop session. With Keyboard+Mouse on, a Keyboard+Mouse keys row follows it. The MRI row shows the plane and slice number, such as Coronal 109/218. Two small rounded tabs with a white outline sit inside the blue highlight bar, pointing toward its centre. Each shows what the left stick does that way. The left tab, in the panel colour, closes the menu. The right tab is yellow, like the Menu title, on the rows that open a list: MRI, Structures, Surfaces, Tool features, Fiber features, Load, Save fiber bundle and Voice commands. On Passthrough it is green when passthrough is on and red when it is off. Keyboard+Mouse is green when on and red when off, with no tab while the row is grey. On Stop session it is red. In every list, a blue tab on the left rolls the list back. In a value panel, a tab in the panel colour on the right closes the menu. |
| Left hand menu pinch, right hand pinch (hands, no remotes) | Opens or closes the menu, like the left menu button. When the headset tracks your hands, look at your left palm and pinch the three bars button, or pinch with the left hand turned away. A short right hand pinch, under 0.8 s, fixes a 1 mm green sphere on the fiber nearest your hand's pointing line when one passes within 10 mm of it. The line runs 10 cm forward from your hand, so the fiber can sit at your fingertips. The green sphere keeps the tracks it touches bright and fades the rest, without cutting anything. The sphere stays on that fiber when you turn or zoom the bundle. Another short pinch moves it to another fiber. A short pinch with no fiber that close leaves the sphere where it is. A right hand pinch held for 0.8 s recentres the bundle and frees the sphere. Freeing it brings back the tool you had before, with its shape, size and colour. The log gives each pinch's length. The right hand pinch has its own event, so the right remote trigger keeps stepping the MRI slice. TractVR adds this hand entry to the VirtualReality extension's button list at each start, and keeps the original file as vtk_openxr_actions.json.tractvr-original. It works only if the Meta runtime passes hand input to PC apps over Link. |
| Both hand pinches held (hands, no remotes) | Zoom, turn and move. Move your hands apart to bring the bundle closer, and together to take it further. Turn your hands around each other, like a steering wheel, to turn the bundle the same way. Move both hands up, down or sideways to move the bundle as far the same way. Moving them toward you or away leaves the distance to zoom. Without passthrough the bundle stays anchored above the steps: moving both hands does not slide it, and zooming moves you along your gaze, height included. Releasing the left pinch after this leaves the menu as it was. The left pinch alone opens or closes the menu when you release it. |
| Right hand or right remote pointed at the open menu | A ray shows where you point and the row under it lights up. A right pinch, or the right trigger, picks that row. Pinching the left edge of a panel goes back. Moving the ray off the left or right side of the panel in front, 0.5 cm past its edge, does what the tab on that side shows, like the left stick. The ray must first rest 0.1 s on the lit row inside the panel. A new lit row or a trip outside the panel restarts that time, and an exit that comes sooner does nothing. The tab grows a little once the rest is done and the ray nears it, so you see what is about to happen. It fires once, and the ray must rest on the panel again before it fires again. Leaving through the top or bottom does nothing, and so does a side with no tab. On Stop session, a first exit asks for confirmation and a second within 5 s stops the session. Pointing at another row of a panel behind closes the panels in front at once and lights that row up. The row that opened them keeps them open. On a value panel, pinching the upper half of the row raises the value and the lower half lowers it. Holding the ray on the top or bottom row of a long list scrolls it. Pointing away from the menu, the right pinch fixes the green sphere on a fiber or recentres, and the right trigger steps the MRI slice. |
| Left thumbstick forward/back, menu open | Move the highlight up or down the menu or the open list. Hold to keep moving: after 0.4 s, one row every 0.1 s. A held stick stops at the first and last rows. A fresh push there wraps to the other end. |
| Left thumbstick right, menu open on MRI | Unroll the MRI list: Plane and Wall, each with its value. Forward and back move between the two rows. A right push switches the row to its next value at once, with no value panel. Plane cycles Off, Axial, Coronal and Sagittal. Its tab is orange, or red on Off. Wall cycles A/C/S, S/A/C and C/S/A, with an orange tab. Wall sets the left-to-right order of the three wall views and starts at A/C/S in each Slicer session. In passthrough the Wall row is grey, has no tab, and a push does nothing. |
| Left thumbstick left, MRI list open | Roll the list back |
| Left thumbstick left, menu open, no list | Close the menu |
| Left thumbstick right, menu open on Structures | Unroll the structure list: a Mode row, then every label of `aseg.mgz`, each left structure directly above its right one. The list shows 12 rows. The Mode row stays at the top, above a thin divider, and the 11 rows below it scroll with the highlight. |
| Left thumbstick right, structure list on Mode | Cycle None, Some and All. The Mode row has a dark grey background. The tab is red for None, orange for Some and green for All. |
| Left thumbstick forward/back, structure list | Move through the structures, in every mode. |
| Left thumbstick right, menu open on Surfaces | Unroll the surface list: a Mode row, then Left pial, Right pial, Left orig and Right orig. Mode cycles None, Some and All, as for the structures. Some first shows both pial surfaces. A right push on a surface shows or hides it, and any number can show at once. Hiding the last shown surface switches the mode to None. Showing the last hidden surface switches it to All. The row reads no extension or no surfaces, in place of the mode, when SlicerFreeSurfer or the `surf` folder is missing. |
| Left thumbstick right, structure list on a structure | Turn that structure on or off. A structure that is off shows in light grey, and its tab is red. The list puts the structures that are on first, the rest in their usual order. A structure keeps its place until you roll the list back, so the highlight never jumps. In All, turning a structure off switches the mode to Some with every other structure on, and the highlight stays on that structure. This replaces the earlier Some set. In None, turning a structure on switches the mode to Some with only that structure on. It moves to the first row under Mode and the highlight follows it. This also replaces the earlier Some set. In Some, turning off the last structure that is on switches the mode to None. Turning on the last structure that is off switches it to All. Both keep the Some set from before that push. Otherwise TractVR keeps the Some set while you cycle through None and All. Returning to Some moves the structures it turns back on to the top at once. The ones you turned off stay just below them, in the same order, until you roll the list back. |
| Left thumbstick right, menu open on Save fiber bundle | Unroll the save list: Folder, Name and Save |
| Left thumbstick right, save list on Folder | Cycle the folders of `TRACTVR_SAVE_DIRS` |
| Left thumbstick right, save list on Save | Apply the cut of the active tool, as B does, and write the bundle as a `.vtk` file named after the bundle and the time, such as `FiberBundle1_cut_1530.vtk`. A second save in the same minute adds `_2`. Save creates a missing folder. The row then shows the saved file name. |
| Left thumbstick left, structure or save list open | Roll the list back |
| Left thumbstick right, menu open on Passthrough | Switch passthrough on or off. Off shows the virtual room. The headset stays connected. |
| Left thumbstick right, menu open on Keyboard+Mouse | Turn Keyboard+Mouse on or off, in passthrough and hands mode only. The row is grey in the virtual room and while the remotes are in use, and a push on it then does nothing. See [Keyboard+Mouse mode](#keyboardmouse-mode) below. |
| Left thumbstick right, Tool features list | The list has six rows: Tool, Size, Selection type, Distance, Number and Number size, each with its value. A right push on Tool switches at once to the next of Cube, Sphere and Off, then wraps. Its tab is orange, or red on Off. The left grip cycles the same way, and the row follows it. A right push on Size or Distance opens the value panel, where forward raises and back lowers. Size steps through 1, 3, 5, 10 … 50 mm, like X and Y. Distance runs from 10 to 200 mm in 10 mm steps, from the controller to the near side of the tool. It starts at 40 mm, is shared by the cube and the sphere, and lasts until Slicer closes. A fresh push past either end wraps around. A held stick stops at the end. A right push on Selection type switches between negative (red tool) and positive (green tool) directly. Its tab shows the tool colour. With no tool shown, the rows below Tool read no tool in grey and a right push on them does nothing. A right push on Number switches it On or Off, with a green or red tab. It starts Off and lasts until Slicer closes. With Number On, the headset shows the count of fibers the tool touches at the tool centre. The count is 1 mm high by default, in a brighter tint of the tool colour, faces you and draws over the fibers and the tool. It hides while an open menu panel sits between it and your eyes, so it never covers the menu. It updates with the cut and holds while the bundle turns. It hides while Fibers is Off. Number size opens the value panel and sets the count height from 1 to 5 mm in 1 mm steps, until Slicer closes. With Number Off, Number size is grey and a push does nothing. |
| Left thumbstick right, Fiber features list | The list has five rows: Fibers, Thickness, Opacity, Darkness and Colouring by, each with its value. A right push on Fibers switches the bundle between On and Off at once. Its tab is green for On and red for Off. A new bundle starts On. With Fibers Off, the other rows turn grey and a right push on them does nothing. A right push on the other rows opens the value panel. In that panel, forward raises the value and back lowers it. Holding the stick repeats the step. A fresh push past either end wraps to the other end, and a held stick stops at the end. Two arrows on the row show the directions. A left push goes back to the list. Thickness runs from 1 to 10 px, starts at 3 px, and sets the width of every fiber, never of the controller rays. Opacity runs from 10% to 100% and Darkness from 0% to 90%, in 10% steps. Both change only the see-through fibers. Slicer's 3D view on the PC follows all three. The values last until Slicer closes. X and Y always resize the tool. A right push on Colouring by opens the colouring list, described in the next row. |
| Left thumbstick right, colouring list | The list holds Direction, Radial, Length, Distinct and Clusters. The highlight starts on the active scheme, which is written in white. The others are grey and carry a red tab. A right push on one colours the bundle with it and turns the previous scheme off. The active scheme has no tab and cannot be turned off. A grey line under the list explains the highlighted scheme. Every scheme gives each fiber one colour. Direction is Slicer's own colouring by mean fiber orientation and the default. Radial ranks fibers by their mean distance from the densest part of the bundle, measured across the main direction in 12 slices along it, from blue in the core through cyan, green, yellow, orange, red and magenta to violet at the edge. Length ranks fibers by length on the same scale. Distinct gives neighbouring fibers different colours. Clusters groups fibers of similar shape within 10 mm and gives each group one colour, largest group first. Groups under 5 fibers are grey. Colours never change on their own after a cut. Once a cut changes the bundle, the active scheme shows a red tab, and a right push recolours the fibers left. Undo brings back the colours from before the cut, and their scheme with them. Direction follows cuts on its own and never shows that tab. See-through fibers keep their colour, darkened by Darkness, and Slicer's 3D view on the PC shows the same colours. The scheme lasts until Slicer closes and colours the next bundle loaded. Save fiber bundle writes the fibers without their colours. A right push takes about 70 ms on a bundle of 1300 fibers. On 10 000 fibers, Radial takes about 0.13 s and Clusters about 0.3 s, and the headset view holds still meanwhile. A left push rolls the list back. [docs/decisions/fiber-colouring.md](docs/decisions/fiber-colouring.md) records the design. |
| Value panel | The panel opens over the row you pushed, with the width of its list and 5 mm closer to you. While it is open, the list under it shows at half opacity. A left push closes the panel. |
| Left thumbstick right, menu open on Voice commands | Unroll the voice list. Its first row, Voice, switches voice commands on or off, like the panel checkbox, and its tab is green when on and red when off. Turning voice on holds the headset view still for about 2 s while the model loads. The rows below recap every command by group. They are grey while voice is off, and the stick right does nothing on them. |
| Left thumbstick right, menu open on Stop session | The first press turns the row into Stop session: confirm for 5 s. A second press, or saying confirm, closes Slicer in the headset and returns it to its home. Slicer keeps running on the PC, and the session keeps counting until **End**. **Start VR** reopens the headset. |

While the menu is open, the left stick drives the menu only and the bundle does not turn. The triggers, the grip and X and Y keep working.

### Voice commands
Tick **Voice commands (Space switches)** in the module panel to give spoken commands in the headset. Voice commands are off when Slicer starts. Untick the box to turn them off again. The first start installs Vosk and sounddevice into Slicer's Python and downloads a 40 MB English model into `%LOCALAPPDATA%/TractVR/vosk`, which takes about 20 s. Later starts take about 2 s. TractVR listens on the Quest headset microphone when Windows lists one, and otherwise on the Windows default microphone. The line under the box names the microphone, or says why voice commands could not start and unticks the box.

TractVR listens all the time while voice is on, in both modes. The Voice commands row of the menu switches voice on and off, and so does Space in Keyboard+Mouse mode. Saying "voice off" also switches it off. Right A alone does nothing outside the name keyboard. A red dot shows low in your view while TractVR listens. Each recognized command runs at once and shows its name next to the dot for 1.5 s. Speech that matches no command shows `?`. You can say several commands in one go, such as "sphere bigger bigger". Voice commands work with the menu open, and the menu rows follow. They are off while the name keyboard shows, because A types there. A held, then left X, still undoes and leaves voice as it was. Recognition runs offline, on the PC.

| Say | Does |
| --- | --- |
| cube, sphere, no tool | Show that tool or hide the tool, like the left grip |
| bigger, smaller | Grow or shrink the tool one step, like Y and X |
| further, closer | Move the tool 10 mm away from or toward the left controller, like the Distance row |
| left, right | Move the tool 10 mm sideways with Keyboard+Mouse on, up to 20 cm from the centre line. With Keyboard+Mouse off the tool follows the left hand and these do nothing. |
| fix, unfix | In Keyboard+Mouse mode, "fix" leaves the tool where it is in the room while you look around. "unfix" makes it follow your view again. Moving the mouse, "left", "right", "further" or "closer" also make it follow again. |
| positive, negative | Set the selection type to green or red, like the right grip |
| update fiber | Update Fiber, like B |
| undo | Undo the last cut, like A then X |
| save bundle | Save the bundle, like the Save row |
| load bundle, load subject | Open the menu on Load and its file explorer for a bundle or a FreeSurfer subject |
| fibers on, fibers off | Show or hide the fibers |
| thicker, thinner | Step the fiber thickness, like the Thickness row |
| darker, lighter | Step the faded fiber darkness, like the Darkness row |
| more opaque, less opaque | Step the faded fiber opacity, like the Opacity row |
| number on, number off | Show or hide the tool number |
| bigger number, smaller number | Grow or shrink the tool number 1 mm, like the Number size row. Needs the number shown. |
| colour direction, colour radial, colour length, colour distinct, colour clusters | Colour the bundle with that scheme. The scheme name alone, such as "clusters", works too. |
| axial, coronal, sagittal, slice off | Show that MRI plane, or hide the slice |
| slice up, slice down | Move the slice 5 mm |
| face slice | Turn the slice to face you, like a left stick click |
| other side | Turn the bundle half a turn about the vertical, like a second left stick click on a facing slice |
| rotation, rotate | Spin the bundle on its own about the vertical through its centre, counterclockwise seen from above, like the left stick held right. It starts at 15°/s and keeps the last speed you set until Slicer closes. The left stick still turns the bundle during the spin. Face slice and other side stop it. |
| quicker rotation, slower rotation, or faster, slower | Multiply or divide the spin speed by 1.5, between 5°/s and 90°/s, so "faster three times" multiplies it by 3.4, and start the spin if it is still. The label shows the new speed, such as "quicker rotation 22 deg/s". |
| stop rotation | Stop the spin. Stop session, switching voice off and loading a bundle stop it too. |
| structures all, structures none, structures some | Set the Structures row to All, None or Some. Some shows the last chosen set. |
| surfaces all, surfaces none, surfaces some | Set the Surfaces row the same way |
| show, hide, then a name | Show or hide that structure or surface on both sides, such as "show hippocampus". Put left or right before the name for one side, such as "hide left amygdala". The names are hippocampus, amygdala, thalamus, caudate, putamen, pallidum, accumbens, cerebellum, ventricle, brainstem, pial and white. White is the orig surface. Brainstem takes no side. |
| centre, recenter | Bring the bundle to the centre of your view, like a right stick click |
| A row name you see on the open menu, such as fiber features, opacity or tool | Picks that row, as a right pinch on it would. Say the words before the colon. It does nothing when the row is not on a panel shown now. Saying stop session asks for confirm, like a first pick on that row. |
| zoom in, zoom out | Bring the bundle 20% closer to you, or take it 25% further, so one "zoom out" undoes one "zoom in". Without passthrough you move along your gaze by the same share of the distance, height included, and the bundle stays above the steps. |
| menu | Open or close the menu |
| passthrough on, passthrough off | Switch passthrough on or off |
| keyboard mode, mouse mode, remotes mode | Turn Keyboard+Mouse on, in passthrough and hands mode only, or turn it off with remotes mode |
| again | Repeat the last command, such as "slice up again again". It skips update fiber, save bundle, stop session and confirm. |
| one time to ten times | Run the command just before it that many times in all, such as "bigger three times". Said alone, it repeats the last command that many times. It skips the same commands as again. |
| stop session, then confirm | Close the headset session like the Stop session row. Stop session turns the row into Stop session: confirm, and a second pick on the row also confirms. Confirm must follow within 5 s, with no other command between. |
| increase, decrease | Raise or lower the value on an open panel with up and down arrows, such as Thickness, Opacity or Size. It does nothing when no such panel is open. |
| commands | Open the menu on the Voice commands list, which recaps every command |
| voice off | Switch voice commands off, like unticking the box |

[docs/decisions/voice-commands.md](docs/decisions/voice-commands.md) records the design.

### Anatomy
Click **Load anatomy** and pick a FreeSurfer subject folder. TractVR loads `mri/T1.mgz` and builds a surface for every label of `mri/aseg.mgz`, at 50% opacity in FreeSurfer colours. That takes about 7 s for 43 labels. The left and right hippocampus and amygdala show at first, and the Structures list of the VR menu picks the others. The slice and the structures move and turn with the fiber bundle. The cube and the sphere never cut them. This is a prototype: TractVR centres the anatomy on the bundle instead of registering it, so the overlay is only anatomically right once the bundle and the MRI come from the same subject in the same space. [docs/decisions/anatomy-menu.md](docs/decisions/anatomy-menu.md) records the design.

With SlicerFreeSurfer installed, the same load reads `surf/lh.pial`, `rh.pial`, `lh.orig` and `rh.orig`, thinned to 25% of their triangles. That adds about 10 s. Pial surfaces are cortex red and orig surfaces white, at 50% opacity, hidden at first. The PC slice views outline the shown surfaces on the T1. While the left stick turns the bundle, those views pause and the outlines hide, then catch up when the stick returns to rest. [docs/decisions/freesurfer-surfaces.md](docs/decisions/freesurfer-surfaces.md) records the design.

### Session log
Clicking **End** appends one row to `Resources/Logs/tractvrV1_log.csv`. The row holds the task duration, the number of updates, undos and cube moves (sphere moves are not counted), the remaining fiber count, the controller button counts, the distance and rotation of the headset, and the voice commands recognized and the speech that matched none, and the mouse clicks, wheel notches and typed keys TractVR received.

[docs/controls-and-performance.md](docs/controls-and-performance.md) lists each control with its computation time per frame.

[docs/qt-and-vtk.md](docs/qt-and-vtk.md) explains what Qt and VTK each draw, why the headset parts stay in VTK, and which Qt version Slicer ships.

## Virtual room
With passthrough off, TractVR places you in a 6 m virtual room with a floor grid, walls and a lit ceiling. TractVR borrows the room from the VR Stage module of SlicerVirtualReality. Without that module, the background stays empty.

On the first headset pose after **Start VR**, the room appears centred on you and facing where you look. Three round steps stand on the floor 60 cm in front of you. The bottom step is 1.2 m wide, the middle step 90 cm and the top step 60 cm, each 4 cm thick. The steps use the wood of the floor, and each has a dark brown border 2.4 cm wide that covers its whole side. The fiber bundle floats above them, its lowest point 5 cm above a level 60 cm below your eyes. The left stick turns the bundle in place, and the room and the steps do not move. The right stick flies you through the room, and the bundle stays above the steps. To move the steps, stand where you want to work and click **Start VR** again. In passthrough mode there is no room or steps. The bundle comes in front of you on the first headset pose. A right stick click recentres it in both modes. In room mode, a dark shell 12 m around your head hides the real room when you fly out of the virtual one. The Passthrough row of the menu switches between the two modes.

Once the anatomy is loaded, the front wall of the room shows three fixed MRI views side by side, each 1.85 m square with 10 cm gaps and centred 1.5 m above the floor: axial, coronal and sagittal at first, and in the order of the MRI list's Wall row after that. Each view shows its plane's current slice, with the structures shown blended in at 50%. The shown surfaces are drawn as outlines one image pixel wide, in their colours, pial red and orig white, over the structures. Its slice number, such as 80/199, sits in its bottom right corner in the plane's Slicer colour: red for axial, green for coronal and yellow for sagittal. The views do not turn with the bundle. The plane picked in the menu gets a frame in its colour, and a line in the same colour on the two other views marks where its slice cuts them. That line stays on top of the surface outlines. Moving the slice with the triggers updates the wall at once. Passthrough mode has no wall views. When the headset stops receiving images for 5 s after a working session, for example because you took it off, TractVR reconnects it once on its own. The headset stays connected and the session counters keep running.

The walls wear the Tiles 0099 marble texture and the floor wears the Wood 0057 hexagon texture, both from [TextureCan](https://www.texturecan.com) under CC0. The wall pattern repeats every 2 m and the floor pattern every metre. The wall copy is a 256-pixel version with softer edges and lower contrast. A fine, high-contrast pattern shimmers in the headset when Slicer misses a frame and the Quest fills the gap with a shifted old image. Walking out of the room hides the wall nearest to you, so you can look back in. To change a texture, put its colour JPEG in `TractVRV1/Resources/Textures` and set `WALL_TEXTURE_FILE` or `FLOOR_TEXTURE_FILE` in `TractVRV1.py`.

## Passthrough (mixed reality)
Passthrough shows the fiber bundle and the cube over the real room. It needs a Meta Quest 3 on Quest Link, a Meta developer account and the passthrough settings of the Meta Quest Link PC app.

The **Passthrough (mixed reality)** box is ticked when Slicer opens, so **Start VR** starts in passthrough. Untick it before Start VR for the virtual room. During a session, the box or a left stick push right on the Passthrough row of the VR menu switches it. Some controls change in this mode.

### Keyboard+Mouse mode
In passthrough you see your desk, so the PC keyboard and mouse can do everything the remotes do, with the headset on. Keyboard+Mouse is off at the start of each session. It works in hands mode only, so the hand triangles stay drawn and the hand pinches keep working while it is on. The pointer, the pinches, the mouse and the keys all drive the menu, and the last one used wins. Any remote button, trigger or stick press turns Keyboard+Mouse off and puts both hands in remotes mode. That press does nothing else.

Turn it on or off with the **Keyboard+Mouse: on/off** row of the menu, or press Pause or F12. Turning it on closes the menu. The row is grey in the virtual room and while the remotes are in use. Pause, F12 and the voice command then refuse too, and the log says why. Turning passthrough off turns Keyboard+Mouse off. Passthrough coming back restores what you last picked in this session. With Keyboard+Mouse off, TractVR takes only Pause and F12 from the PC and leaves every other key and the mouse to Windows.

The tool sits in the level plane of your view and turns with your head. Its distance from your eyes is the Distance value, the same distance it had from the remote, so switching modes keeps it. Moving the mouse forward and back moves the tool away and closer within the 10 to 200 mm Distance range, and the Distance row follows. Moving the mouse left and right moves it sideways, up to 20 cm from the centre line. It never moves up or down in your view. It starts on the centre line each time the mode starts. The PC cursor stays still while the mode is on and returns where it was afterwards.

| Input | Menu closed | Menu open |
|---|---|---|
| M | Open the menu | Close the menu |
| Space | Switch voice commands on or off. While on, TractVR listens all the time, so you speak without holding a key | Same |
| W, S, A, D | Fly forward, back, left and right along your gaze | Same |
| Left and right arrows | Turn the bundle | Move in the menu, as the left stick |
| Up and down arrows | Tilt the bundle | Move in the menu, as the left stick |
| Q, E | Roll the bundle | Nothing |
| Page Up, Page Down | Move the MRI slice, repeating while held | Same |
| Mouse wheel | Move the MRI slice 1 mm per notch, wheel up moves it up | Move the highlight one row per notch, or step an open value |
| Left click | Update Fiber, as B | Pick, as a left stick push right |
| Right click | Switch the selection type, as the right grip | Back, as a left stick push left |
| Middle click | Bring the tool back to the centre line at the same distance | Same |
| Plus, minus | Grow and shrink the tool, as Y and X | Same. Minus closes an open file explorer, as X |
| T | Cycle cube, sphere and no tool, as the left grip | Same |
| Ctrl+Z | Undo the last cut, as A then X | Same |
| C | Bring the bundle to the centre of the view, as the right stick click | Same |
| F | Face the MRI slice, as the left stick click | Same. In a file explorer it confirms, as the left stick click |
| Enter, Esc | Nothing | Enter picks and Esc closes the menu |
| Keys, name keyboard open | Type into the name | Same |

While the name keyboard is open, letters, digits, `_` and `-` type, with Shift and Caps Lock for capitals. Backspace deletes, Enter is Done and Esc cancels. The name keyboard then shows only the name line and a hint, without keys or a ray. In Keyboard+Mouse mode a **Keyboard+Mouse keys** row below the switch row unrolls this list in the headset. Alt and Windows key shortcuts still reach the PC. This needs Windows. [docs/decisions/keyboard-mouse-mode.md](docs/decisions/keyboard-mouse-mode.md) records the design.

[docs/passthrough.md](docs/passthrough.md) covers the account, headset and PC setup, the controls in passthrough mode and the troubleshooting steps.

## Notes
- TractVR uses SlicerVR to support VR visualization and controller-based interaction
For more details on how VR controllers are handled in 3D Slicer, please refer to the official [SlicerVirtualReality](https://github.com/KitwareMedical/SlicerVirtualReality) GitHub repository and developer documentation
- The controls are built and tested on the **OpenXR** backend with a Meta Quest 3. Passthrough mode needs OpenXR.
- This repository contains the operational version of the VR module. If you are looking for the version used specifically during the experimental study, please refer to the [TractVR_UserStudy](https://github.com/TinaNant28/TractVR_UserStudy) repository

## Funding
This work was developed as part of a project funded by the Canada Research Chair in Neuroinformatics for Multimodal Data
Designated responsible investigator: Sylvain Bouix  
Reference number: CRC-2022-00183

## Acknowledgments
This module was adapted from templates and components from the 3D Slicer ecosystem. It also relies on functionalities provided by the SlicerVirtualReality extension
