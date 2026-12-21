# Passthrough (mixed reality) setup and troubleshooting

Passthrough shows the fiber bundle and the red cutting tool over the real room, seen through the cameras of a Meta Quest 3. This guide covers the headset, the Meta account, the PC apps and the checks that tell where a setup is stuck.

## How it works
TractVR always connects the headset over OpenXR with passthrough requested. It switches SlicerVirtualReality to OpenXR on **Start VR** and puts the saved backend setting back afterwards, so other modules keep their backend.

| Mode | What surrounds the bundle |
| --- | --- |
| Room (box unticked) | The virtual room and the steps |
| Passthrough (box ticked) | The real room, seen through the headset cameras |

The **Passthrough (mixed reality)** box and the Passthrough row of the VR menu both switch the mode. A switch only adds or removes the virtual room, so the headset stays connected. Earlier versions reconnected the headset on each switch, and Slicer froze when it re-created the OpenXR session from the menu.

Meta's runtime offers passthrough to PC apps only when the Meta account is a developer account and the Link app allows it. Most problems in this guide come from that requirement.

## 1. Headset and Meta account
The account that owns the headset must have developer mode.

1. Go to developers.meta.com and sign in with the Meta account. Create an organization under **My organizations**. It is free. Meta may ask to verify the account with a phone number or a card.
2. In the Meta Horizon phone app, open **Devices**, select the Quest 3, then **Headset settings > Developer mode**, and turn it on.
3. Restart the headset.
4. Restart the PC. Meta's Link service keeps the account status it read at startup, so it does not see developer mode until it restarts.

### Changing the account that owns the headset
Only the first account set up on a headset can turn on developer mode. To change that account, factory reset the headset.

1. In the Meta Horizon app, remove the headset from the old account under **Devices**.
2. Turn the headset off. Hold **power** and **volume down** together until the boot menu appears.
3. Use the volume buttons to select **Factory reset**, press power, then confirm **Yes, erase and factory reset**.
4. After the restart, put the headset on, pick a language and connect to Wi-Fi. Let it install updates.
5. The headset then shows a 5-character pairing code on screen. In the Meta Horizon app, choose **Devices > Add device > Meta Quest 3** and enter the code. The code mixes letters and digits.

A reset clears the Link settings below, so do section 2 again after one.

## 2. Meta Quest Link app on the PC
1. Sign in with the same Meta account.
2. Under **Devices**, add the Quest 3 with **Link (cable)**. Use a USB 3 port.
3. **Settings > General**: turn on **Unknown sources**. Slicer is not a Meta store app, so it needs it. Turn on **Allow apps to access passthrough** if it is listed.
4. **Settings > Beta** or **Settings > Developer**: turn on **Developer Runtime Features**, then **Passthrough over Meta Quest Link**. These tabs appear only for a developer account, after the PC restart in section 1.
5. **Settings > General**: set Meta Quest Link as the active OpenXR runtime.

If the Beta or Developer tab does not appear, install **Meta Quest Developer Hub** from developers.meta.com. Its Link panel has a passthrough over Link switch.

## 3. Start Link from the headset
The cable alone does not start Link.

1. Put the headset on and open **Quick Settings**.
2. Choose **Quest Link**, then **Launch**. If the option is missing, turn it on under **Settings > System > Quest Link**.
3. The headset shows the Link space instead of the Quest home.

## 4. Start Slicer
Start 3D Slicer 5.12.3 from the Start menu entry **3D Slicer 5.12.3**, which runs `Slicer.exe`.

A taskbar icon pinned from a running Slicer window points to `bin\SlicerApp-real.exe`. That program cannot find its libraries and fails with "CTKCore.dll introuvable" or "CTKCore.dll not found". Unpin that icon and pin the Start menu entry instead.

## 5. Run a passthrough session
1. Load the fiber bundle.
2. Click **Create cube** or **Create sphere**.
3. Tick **Passthrough (mixed reality)**, or switch later with the Passthrough row of the VR menu.
4. Click **Start VR**.

The Python console prints `Passthrough enabled (headset running on OpenXR)` after the connection.

## Controls on OpenXR
SlicerVirtualReality maps some Quest buttons differently on OpenXR than on OpenVR. TractVR's own controls stay the same.

| Action | OpenVR (earlier versions) | OpenXR (current) |
| --- | --- | --- |
| Move the cube or sphere | Left controller | Left controller |
| Move the scene with both hands | Both grips | Not available. |
| Fly forward and back | Right thumbstick | Right thumbstick or right trigger |
| Update Fiber | Right B | Right B, deletes the darker fibers |
| Switch the tool between red and green | Not available | Right grip |
| Reconnect the headset | Right A, on release | Automatic after 5 s without headset images |
| Undo the last cut | Not available | Right A held, then left X |
| Centre the fiber bundle in view | Not available: the bundle floats above the steps | Right stick click, in both modes |
| Switch between room and passthrough | Right A, on release | Passthrough row of the left menu |
| Turn and tilt the fiber bundle | Left thumbstick | Left thumbstick |
| Roll the fiber bundle | Left grip held and left thumbstick | Left grip held and left thumbstick |

On OpenXR the Python console prints a `[VR][controls]` line for each controller event. Those lines show which button SlicerVirtualReality received. Each tool change prints a `[VR][tool]` line with the active tool and its size.

## Troubleshooting
Slicer writes one log per session in `%LOCALAPPDATA%\Temp\Slicer\`, named `Slicer_5.12.3_<revision>_<date>_<time>.log`. Search it for the messages below.

| Symptom | Log message or check | Cause and fix |
| --- | --- | --- |
| Black background with the passthrough box ticked | `Passthrough requested but no passthrough mechanism is available` and `XR_FB_passthrough ... is not in the runtime's extension list` | Meta's runtime does not offer passthrough. Finish sections 1 and 2, then restart the PC. |
| Black background, console says another backend | `Passthrough enabled (headset running on OpenVR)` | Set **XR backend** to **OpenXR** in the **Virtual Reality** module and click **Start VR** again. |
| Camera view only when stepping back | No Slicer message | That is the Quest boundary view, not passthrough. See the first row. |
| VR does not start, or SteamVR asks to continue a game | The log's `Runtime Name:` line names SteamVR | SteamVR took over the OpenXR runtime. Set Meta Horizon Link as the active OpenXR runtime in the Link app (section 2), uninstall SteamVR, then restart Slicer. TractVR does not use SteamVR. |
| A message says VR could not start | `Failed to initialize OpenXR RenderWindow`, then `XR_ERROR_LIMIT_REACHED` on later tries | The headset was not ready when Slicer first asked for it, and the runtime refuses new tries from the same Slicer. Put the headset on, launch Quest Link, click **Restart Slicer**, then **Start VR**. |
| Nothing shows in the headset | | Link is not active. Turn on **Unknown sources** and launch Quest Link from the headset (section 3). |
| Red cube moves but B removes no fibers | Error in `onCubeCreate` | The cube was created before the fiber bundle loaded. Restart Slicer and load the fiber bundle first. The current version refuses to create the cube without a fiber bundle. |
| Slicer fails with "CTKCore.dll not found" | | The taskbar icon starts `SlicerApp-real.exe`. See section 4. |
| Slicer freezes for minutes, Windows says it is not responding | A `TractVR_native_stack_*.txt` file in `%LOCALAPPDATA%\Temp\Slicer\` names `ntlanman.dll` or `MPR.dll` | Slicer reached a mapped ETS network drive, such as `S:`, that is out of reach. This happens on a phone hotspot without the ETS VPN. Connect the ETS VPN before starting Slicer, or disconnect the drive in File Explorer. Start VR checks the mapped drives and warns when one does not answer within 3 s. |
| Headset dark after a Link setting change | | The Link runtime restarts when its settings change. Launch Quest Link again from the headset. |
