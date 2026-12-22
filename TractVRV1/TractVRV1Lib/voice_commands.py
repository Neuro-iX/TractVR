import itertools

COMMAND_GROUPS = (
    ("Tool", ("cube", "sphere", "no tool")),
    ("Size", ("bigger", "smaller")),
    ("Distance", ("further", "closer")),
    ("Side", ("left", "right")),
    ("Hold", ("fix", "unfix")),
    ("Selection", ("positive", "negative")),
    ("Cut", ("update fiber", "undo")),
    ("Save", ("save bundle",)),
    ("Load", ("load bundle", "load subject")),
    ("Fibers", ("fibers on", "fibers off")),
    ("Thickness", ("thicker", "thinner")),
    ("Darkness", ("darker", "lighter")),
    ("Opacity", ("more opaque", "less opaque")),
    ("Number", ("number on", "number off")),
    ("Number size", ("bigger number", "smaller number")),
    ("Colour", ("colour direction", "colour radial", "colour length")),
    ("Colour", ("colour distinct", "colour clusters")),
    ("MRI", ("axial", "coronal", "sagittal", "slice off")),
    ("Slice", ("slice up", "slice down")),
    ("Facing", ("face slice", "other side")),
    ("Rotation", ("rotation", "quicker rotation", "slower rotation", "stop rotation")),
    ("Structures", ("structures all", "structures none", "structures some")),
    ("Surfaces", ("surfaces all", "surfaces none", "surfaces some")),
    ("View", ("centre", "menu")),
    ("Hints", ("hints",)),
    ("Zoom", ("zoom in", "zoom out")),
    ("Passthrough", ("passthrough on", "passthrough off")),
    ("Mode", ("keyboard mode", "mouse mode")),
    ("Mode", ("remotes mode",)),
    ("Repeat", ("again",)),
    ("Value", ("increase", "decrease")),
    ("Stop", ("stop session", "confirm")),
    ("Voice", ("commands", "voice off")),
)
MENU_ROW_GROUPS = (
    ("Menu", ("mri", "structures", "surfaces", "tool features", "fiber features", "passthrough", "input mode")),
    ("Menu", ("keyboard mouse keys", "load", "save fiber bundle", "voice commands")),
    ("Rows", ("mode", "fiber bundle", "subject folder", "folder", "name", "save", "voice", "plane", "wall")),
    ("Rows", ("fibers", "thickness", "opacity", "darkness", "colouring by", "tool", "size", "selection type")),
    ("Rows", ("distance", "number", "number size")),
)
STRUCTURE_NAMES = {
    "hippocampus": ("Hippocampus",),
    "amygdala": ("Amygdala",),
    "thalamus": ("Thalamus",),
    "caudate": ("Caudate",),
    "putamen": ("Putamen",),
    "pallidum": ("Pallidum",),
    "accumbens": ("Accumbens-area",),
    "cerebellum": ("Cerebellum-Cortex", "Cerebellum-White-Matter"),
    "ventricle": ("Lateral-Ventricle",),
    "brainstem": ("Brain-Stem",),
}
UNPAIRED_STRUCTURES = ("brainstem",)
SURFACE_NAMES = {"pial": "pial", "white": "orig"}
SIDES = {"left": ("Left", "lh"), "right": ("Right", "rh")}
SHOW_WORDS = ("show", "hide")


def _namedCommands():
    commands = []
    for verb in SHOW_WORDS:
        for name in (*STRUCTURE_NAMES, *SURFACE_NAMES):
            commands.append(f"{verb} {name}")
            if name not in UNPAIRED_STRUCTURES:
                commands.extend(f"{verb} {side} {name}" for side in SIDES)
    return tuple(commands)


MENU_ROW_COMMANDS = tuple(command for _, commands in MENU_ROW_GROUPS for command in commands)
FIXED_COMMANDS = tuple(command for _, commands in COMMAND_GROUPS for command in commands) + MENU_ROW_COMMANDS
NAMED_COMMANDS = _namedCommands()
COMMANDS = FIXED_COMMANDS + NAMED_COMMANDS
VOSK_SPELLING = {
    "colour": ("color",),
    "colouring": ("coloring",),
    "centre": ("center",),
    "unfix": ("un fix",),
    "passthrough": ("pass through",),
    "putamen": ("pew tame in",),
    "caudate": ("caught eight", "cod eight"),
    "pial": ("pie all", "pile"),
}
NUMBER_WORDS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
TIMES_WORDS = ("times", "time")
TIMES_PHRASES = tuple(f"{number} {times}" for number in NUMBER_WORDS for times in TIMES_WORDS)
ALIASES = {"recenter": "centre", "rotate": "rotation", "faster": "quicker rotation", "slower": "slower rotation"}
SHORT_FORMS = {command.split()[1]: command for command in COMMANDS if command.startswith("colour ")}
SHORT_FORMS.update(ALIASES)
NO_REPEAT = ("again", "update fiber", "save bundle", "stop session", "confirm") + MENU_ROW_COMMANDS
CONFIRM_SECONDS = 5.0
ROTATION_START_DEG_PER_S = 15.0
ROTATION_STEP = 1.5
ROTATION_MIN_DEG_PER_S = 5.0
ROTATION_MAX_DEG_PER_S = 90.0
RECAP_ROW_CHARS = 42
RECAP_NAMES_PER_ROW = 3
UNKNOWN = "[unk]"
MICROPHONE_NAMES = ("headset microphone", "oculus")


def voskPhrases(command):
    return [" ".join(words) for words in itertools.product(
        *(VOSK_SPELLING.get(word, (word,)) for word in command.split()))]


def voskPhrase(command):
    return voskPhrases(command)[0]


def grammar():
    return ([phrase for command in COMMANDS for phrase in voskPhrases(command)] + list(SHORT_FORMS)
            + list(TIMES_PHRASES) + [UNKNOWN])


_BY_WORDS = {tuple(phrase.split()): command for command in COMMANDS for phrase in voskPhrases(command)}
_BY_WORDS.update({(word,): command for word, command in SHORT_FORMS.items()})
_LONGEST = max(len(words) for words in _BY_WORDS)


def _times(words, i):
    if i + 1 < len(words) and words[i] in NUMBER_WORDS and words[i + 1] in TIMES_WORDS:
        return NUMBER_WORDS.index(words[i]) + 1
    return None


def parse(text):
    words = (text or "").split()
    found = []
    unknown = 0
    i = 0
    while i < len(words):
        times = _times(words, i)
        if times is not None:
            if found and found[-1] not in NO_REPEAT:
                found.extend([found[-1]] * (times - 1))
            elif not found or found[-1] == "again":
                found.extend(["again"] * (times - (1 if found else 0)))
            i += 2
            continue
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


def namedTarget(command):
    if command not in NAMED_COMMANDS:
        return None
    words = command.split()
    show = words[0] == "show"
    name = words[-1]
    sides = [SIDES[words[1]]] if len(words) == 3 else list(SIDES.values())
    if name in SURFACE_NAMES:
        return "surfaces", show, {f"{hemi}.{SURFACE_NAMES[name]}" for _, hemi in sides}
    if name in UNPAIRED_STRUCTURES:
        return "structures", show, set(STRUCTURE_NAMES[name])
    return "structures", show, {f"{side}-{part}" for side, _ in sides for part in STRUCTURE_NAMES[name]}


class Sequencer:
    def __init__(self):
        self.last = None
        self.stopAskedAt = None

    def armStop(self, now):
        self.stopAskedAt = now

    def disarmStop(self):
        self.stopAskedAt = None

    def stopArmed(self, now):
        return self.stopAskedAt is not None and now - self.stopAskedAt <= CONFIRM_SECONDS

    def resolve(self, command, now):
        if command == "again":
            if self.last is None:
                return None, "nothing to repeat"
            command = self.last
        if command == "confirm":
            asked, self.stopAskedAt = self.stopAskedAt, None
            if asked is None or now - asked > CONFIRM_SECONDS:
                return None, "nothing to confirm"
            return command, None
        if command == "stop session":
            self.armStop(now)
            return command, "say 'confirm' to stop"
        self.stopAskedAt = None
        if command not in NO_REPEAT:
            self.last = command
        return command, None


def rotationSpeed(command, speed):
    if command == "quicker rotation":
        return min(speed * ROTATION_STEP, ROTATION_MAX_DEG_PER_S)
    if command == "slower rotation":
        return max(speed / ROTATION_STEP, ROTATION_MIN_DEG_PER_S)
    return speed


def pickMicrophone(devices, defaultIndex):
    for index, device in enumerate(devices):
        name = device["name"].lower()
        if device["max_input_channels"] > 0 and any(key in name for key in MICROPHONE_NAMES):
            return index, device["name"]
    if 0 <= defaultIndex < len(devices) and devices[defaultIndex]["max_input_channels"] > 0:
        return defaultIndex, devices[defaultIndex]["name"]
    return None, None


def _recapCommands(commands):
    shown = [command.removeprefix("colour ") for command in commands]
    first = shown[0].split()[0]
    return [shown[0]] + [command.removeprefix(first + " ").removesuffix(" " + first)
                         if len(command.split()) > 1 else command for command in shown[1:]]


def recapRows():
    rows = [f"{group}: {', '.join(_recapCommands(commands))}" for group, commands in COMMAND_GROUPS]
    names = [*STRUCTURE_NAMES, *SURFACE_NAMES]
    rows.append("Also: " + ", ".join(ALIASES))
    rows.append("Repeat: any command + one to ten times")
    rows.append("Menu open: say a row you see to pick it")
    rows.append("Show, hide: optional left, right + name")
    rows.extend("Names: " + ", ".join(names[i:i + RECAP_NAMES_PER_ROW])
                for i in range(0, len(names), RECAP_NAMES_PER_ROW))
    return rows
