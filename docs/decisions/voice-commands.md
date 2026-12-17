date: 2026-12-17
sources: grill of 2026-12-17, answers Q1 to Q14; Vosk 0.3.45 and sounddevice 0.5.6 Windows wheels; microphone list from Slicer's Python
status: built 2026-12-17, headset check pending

# Voice commands with Vosk

TractVR recognizes a fixed list of English commands offline with Vosk while the user holds right A. This rejects Azure Speech, Whisper and Windows speech recognition, which docs/ideas-for-improvement.md compares. It also rejects always-on listening and a wake word (Q2).

## Settled

- Commands are English only (Q1). French is an idea for later.
- The user holds right A to talk (Q2). A held alone did nothing before. A red dot shows while A is held. Voice is off while the name keyboard is open, because A types a key there. The file explorer does not use A, so voice stays on there.
- Voice reaches display and editing: tool, slice, fibers, colouring, menu, passthrough, Update Fiber, Undo and Save (Q3). Stopping stays out, because a misheard word would end the headset session.
- The recognized command shows beside the red dot for 1.5 s, and "?" shows when the speech matched no command (Q4). Both sit low in the view, centred (Q11).
- TractVR uses the first input whose name holds "Headset Microphone" or "Oculus", else Windows' default, and logs which one (Q5). On this PC Windows' default is the laptop microphone array, and the Quest shows as "Headset Microphone (Oculus Virt…".
- On first use TractVR pip-installs vosk and sounddevice and downloads vosk-model-small-en-us-0.15 (40 MB) into a cache folder under %LOCALAPPDATA%, never into the repo (Q6).
- A "Voice commands" checkbox in the module panel switches the feature, off by default (Q7).
- The session log gains two columns: commands recognized and speech that matched no command (Q8).
- One A hold can carry several commands. Each runs when Vosk finalizes it at a pause, and the release finalizes the last (Q12).
- A held then X still undoes (Q13). A command said during that hold still runs.
- Commands work while the menu is open, and the open row shows the new value (Q14).
- "slice up" and "slice down" move the slice 5 mm (Q10).

## Command list (Q9)

Each command does what its button or menu row does.

| Say | Does |
|---|---|
| cube, sphere, no tool | Set the tool shape |
| bigger, smaller | Grow or shrink the tool one step, like Y and X |
| tool further, tool closer | Step the tool distance 10 mm |
| positive, negative | Set the selection type |
| update fiber | Cut, like B, with the green-tool guard |
| undo | Undo the last cut |
| save bundle | Save to the current Folder and Name, like the Save row |
| fibers on, fibers off | Show or hide the bundle |
| number on, number off | Show or hide the fiber count |
| bigger number, smaller number | Step the number size 1 mm, only while the number shows |
| colour direction, colour radial, colour length, colour distinct, colour clusters | Pick the colouring scheme. The scheme name alone works too. |
| axial, coronal, sagittal, slice off | Set the MRI plane |
| slice up, slice down | Move the slice 5 mm |
| face slice | Turn the bundle to face the slice, like a left stick click |
| other side | Half turn about the vertical, like a second left stick click |
| centre | Bring the bundle to the centre of view, like a right stick click |
| menu | Open or close the menu |
| passthrough on, passthrough off | Switch passthrough |
| commands | Open the menu on the Voice commands list |
| voice off | Switch voice commands off |

## Working assumptions, not grilled

- Recognition runs on a background thread and puts commands on a queue. The main thread reads the queue in its existing timer and runs each command there, so no Slicer call leaves the main thread.
- The microphone opens at 16 kHz mono, and Vosk's recognizer is limited to the command phrases plus [unk].
- A failed install, a failed download or a missing microphone unticks the checkbox and says why in the module panel.

## Built

The small English model has no word "passthrough", so the grammar asks Vosk for "pass through". It spells "colour" and "centre" the American way for the same reason. Windows' David voice spoke each command into a 16 kHz file, and Vosk in Slicer recognized all 30 commands, a three-command chain and an unrelated sentence as `?`. A silent hold shows nothing. The session log columns are "Voice commands" and "Voice unknown". Older log files gain both columns, left empty on their old rows.

## Headset check, 2026-12-17

Vosk on the Quest microphone ran 21 commands in one session: tool shape, size, selection type, undo, MRI plane and slice. Three tries at "colour clusters" gave `?` twice and "clusters" alone once. So each colouring scheme name now works alone as well.

## Menu row, 2026-12-17

The main menu has a Voice commands row second to last, above Stopping. It opens a list whose pinned first row switches voice on or off through the panel checkbox, so the two never disagree. The rows below recap the commands by group, from one grouped list in voice_commands.py that also builds the grammar.

## More commands, 2026-12-17

The user added commands, tool further, tool closer, bigger number, smaller number, other side and voice off. "other side" always turns half a turn, so it differs from "face slice" even when the slice does not face the viewer yet. There is no "voice on", because voice must be on to hear it. The small model knows every new word.
