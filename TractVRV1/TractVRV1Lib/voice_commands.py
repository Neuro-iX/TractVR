COMMAND_GROUPS = (
    ("Tool", ("cube", "sphere", "no tool")),
    ("Size", ("bigger", "smaller")),
    ("Distance", ("tool further", "tool closer")),
    ("Selection", ("positive", "negative")),
    ("Cut", ("update fiber", "undo")),
    ("Save", ("save bundle",)),
    ("Fibers", ("fibers on", "fibers off")),
    ("Number", ("number on", "number off")),
    ("Number size", ("bigger number", "smaller number")),
    ("Colour", ("colour direction", "colour radial", "colour length")),
    ("Colour", ("colour distinct", "colour clusters")),
    ("MRI", ("axial", "coronal", "sagittal", "slice off")),
    ("Slice", ("slice up", "slice down")),
    ("Facing", ("face slice", "other side")),
    ("View", ("centre", "menu")),
    ("Passthrough", ("passthrough on", "passthrough off")),
    ("Voice", ("commands", "voice off")),
)
COMMANDS = tuple(command for _, commands in COMMAND_GROUPS for command in commands)
VOSK_SPELLING = {"colour": "color", "centre": "center", "passthrough": "pass through"}
SHORT_FORMS = {command.split()[1]: command for command in COMMANDS if command.startswith("colour ")}
UNKNOWN = "[unk]"
MICROPHONE_NAMES = ("headset microphone", "oculus")


def voskPhrase(command):
    return " ".join(VOSK_SPELLING.get(word, word) for word in command.split())


def grammar():
    return [voskPhrase(command) for command in COMMANDS] + list(SHORT_FORMS) + [UNKNOWN]


_BY_WORDS = {tuple(voskPhrase(command).split()): command for command in COMMANDS}
_BY_WORDS.update({(word,): command for word, command in SHORT_FORMS.items()})
_LONGEST = max(len(words) for words in _BY_WORDS)


def parse(text):
    words = (text or "").split()
    found = []
    unknown = 0
    i = 0
    while i < len(words):
        for n in range(min(_LONGEST, len(words) - i), 0, -1):
            command = _BY_WORDS.get(tuple(words[i:i + n]))
            if command is not None:
                found.append(command)
                i += n
                break
        else:
            unknown += 1
            i += 1
    return found, unknown


def pickMicrophone(devices, defaultIndex):
    for index, device in enumerate(devices):
        name = device["name"].lower()
        if device["max_input_channels"] > 0 and any(key in name for key in MICROPHONE_NAMES):
            return index, device["name"]
    if 0 <= defaultIndex < len(devices) and devices[defaultIndex]["max_input_channels"] > 0:
        return defaultIndex, devices[defaultIndex]["name"]
    return None, None


def recapRows():
    return [f"{group}: {', '.join(command.removeprefix('colour ') for command in commands)}"
            for group, commands in COMMAND_GROUPS]
