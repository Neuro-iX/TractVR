date: 2026-12-17
sources: grill of 2026-12-17, answers Q1 to Q14; Vosk 0.3.45 and sounddevice 0.5.6 Windows wheels; microphone list from Slicer's Python
status: built 2026-12-17, headset check pending

# Voice commands with Vosk

TractVR recognizes a fixed list of English commands offline with Vosk while the user holds right A. This rejects Azure Speech, Whisper and Windows speech recognition, which docs/ideas-for-improvement.md compares. It also rejects always-on listening and a wake word (Q2).

## Settled

- Commands are English only (Q1). French is an idea for later.
- The user holds right A to talk (Q2). A held alone did nothing before. A red dot shows while A is held. Voice is off while the name keyboard is open, because A types a key there. The file explorer does not use A, so voice stays on there.
- Voice reaches display and editing: tool, slice, fibers, colouring, menu, passthrough, Update Fiber, Undo and Save (Q3). Stopping stayed out at first, because a misheard word would end the headset session. It came in later behind a spoken confirm.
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
| further, closer | Step the tool distance 10 mm |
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

## Anatomy, fiber look, load, again and stop, 2026-12-17

The user picked six ideas from a brainstorm: structures by name, surfaces by name, fiber look, load, again and stop session.

- Show and hide take a name, with left or right before it for one side. A name alone covers both sides. Cerebellum covers its cortex and white matter. Brainstem takes no side.
- The small model lacks putamen, caudate, pial and orig. Speech synthesis in two voices gave "pew tame in" for putamen, "caught eight" and "cod eight" for caudate, and "pie all" and "pile" for pial. The grammar lists those spellings, and the parser maps them back. Orig is said as white, because it is the white matter surface.
- Structures and surfaces all, none and some set the mode directly. Some shows the last chosen set, like the menu row.
- Again repeats the last command. It skips update fiber and save bundle, because repeating an edit or a write by mistake costs more than saying it again.
- Stop session waits 5 s for confirm. Any other command cancels it, and again never repeats it. A misheard word now needs a second misheard word inside 5 s to end the session.
- Load bundle and load subject open the Load list and its explorer, because picking a file still needs the stick.
- The recap says a repeated first word once, such as "Load: load bundle, subject", so each row fits the panel.

## Shorter distance words, 2026-12-17

The user asked for "further" in place of "tool further". "closer" replaced "tool closer" so the pair stays alike. Neither word clashes with another command, and the small model knows both.

## Rotation, 2026-12-18

"rotation" keeps the bundle spinning on its own about the vertical through its centre, until "stop rotation". This rejects a fixed step per command and a spin about a chosen axis, because the stop and speed commands only make sense for a continuous spin (grill of 2026-12-18, Q1).

- The words are rotation, quicker rotation, slower rotation and stop rotation, with no short forms (Q2). "faster" alone sounds too close to "further", and a bare "slower" could fire from passing speech. The small model knows all of them.
- The spin starts at 15°/s. Quicker multiplies the speed by 1.5 and slower divides it by 1.5, between 5°/s and 90°/s (Q5). A fixed 5°/s step would barely show at 60°/s.
- The spin turns counterclockwise seen from above, like the left stick pushed right. No command reverses it (Q6).
- Quicker and slower start the spin when the bundle is still (Q7). A silent speed change would look like a failed command.
- The left stick adds to the spin. Face slice and other side stop it, or the facing would turn away at once. Centre and an open menu leave it running (Q8).
- During a spin the cut keeps refreshing every 100 ms, so the tool number stays live. The PC slice views stay paused as they are while the stick turns (Q9). This rejects freezing the tool number for the whole spin.
- The label beside the red dot shows the command and the new speed, such as "quicker rotation 22°/s" (Q10).
- The spin stops when the headset session stops, when voice goes off and when a new bundle loads. The speed lasts until Slicer closes (Q11). Voice off stops it because "stop rotation" could no longer be heard.
- The voice recap gains a Rotation row. No menu row or log column is added (Q12).
- The slide deck gains a Voice commands slide. Its code map, helper list, A button and per-frame tick slides are updated for voice. Other slides stay as they are (Q3).

Built on 2026-12-18. The headset label writes "deg/s", because its vector font has no degree sign. A headless Slicer run turned a real bundle 22.2° in 1 s at 22.5°/s, with its centre fixed and 7 cut refreshes. Windows' David and Zira voices spoke the four commands, a chain of three and "stop rotation stop session", and Vosk recognized all twelve. The headset check is pending.
