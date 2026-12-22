from TractVRV1Lib import input_hook as ih

MOUSE_MM_PER_PIXEL = 25.4 / 800.0
LATERAL_MAX_MM = 200.0
VOICE_SIDE_STEP_MM = 10.0

FLY_KEYS = {"w": (0.0, 1.0), "s": (0.0, -1.0), "a": (-1.0, 0.0), "d": (1.0, 0.0)}
TURN_KEYS = {"right": (1.0, 0.0), "left": (-1.0, 0.0), "up": (0.0, 1.0), "down": (0.0, -1.0)}
ROLL_KEYS = {"q": -1.0, "e": 1.0}
SLICE_KEYS = {"pageup": 1, "pagedown": -1}

MENU, VOICE_TOGGLE, SLICE_ON, SLICE_OFF = "menu", "voice toggle", "slice on", "slice off"
GROW, SHRINK, CYCLE_TOOL, UNDO, RECENTRE, FACE = "grow", "shrink", "cycle tool", "undo", "recentre", "face"
PICK, BACK, CLOSE_MENU, UPDATE_FIBER, SELECTION, CENTRE_TOOL = "pick", "back", "close menu", "update fiber", "selection", "centre tool"
MENU_UP, MENU_DOWN, SLICE_UP, SLICE_DOWN, SWITCH, TYPE = "menu up", "menu down", "slice up", "slice down", "switch", "type"

KEY_ROWS = (
    ("Menu closed", True),
    ("M: open the menu", False),
    ("Space: voice commands on or off", False),
    ("W S: fly forward, back", False),
    ("A D: fly left, right", False),
    ("Left Right arrows: turn the bundle", False),
    ("Up Down arrows: tilt the bundle", False),
    ("Q E: roll the bundle", False),
    ("Page Up, Page Down: move the MRI slice", False),
    ("Wheel: move the MRI slice 1 mm", False),
    ("Mouse: move the tool, not up or down", False),
    ("Middle click: tool back to the centre", False),
    ("Left click: update fiber", False),
    ("Right click: switch the selection type", False),
    ("+ -: grow, shrink the tool", False),
    ("T: cube, sphere, no tool", False),
    ("Ctrl+Z: undo the last cut", False),
    ("C: bundle to the centre of the view", False),
    ("F: face the MRI slice", False),
    ("Pause or F12: Keyboard+Mouse off", False),
    ("Menu open", True),
    ("Arrows: move in the menu", False),
    ("Enter or left click: pick", False),
    ("Right click: back", False),
    ("Wheel: up and down the list", False),
    ("Esc or M: close the menu", False),
    ("Name field: the keys type the name", False),
)


def _sum(held, table):
    x = sum(table[k][0] for k in held if k in table)
    y = sum(table[k][1] for k in held if k in table)
    return max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y))


def heldAxes(held, menuOpen):
    fly = _sum(held, FLY_KEYS)
    turn = _sum(held, TURN_KEYS)
    roll = sum(v for k, v in ROLL_KEYS.items() if k in held)
    if menuOpen or not roll:
        return fly, turn, None
    return fly, (max(-1.0, min(1.0, roll)), 0.0), True


def eventAction(line, held, menuOpen):
    if line == ih.TOGGLE:
        return SWITCH, None
    if line.startswith(ih.KEY_PREFIX):
        return TYPE, line[len(ih.KEY_PREFIX):]
    if line == ih.LEFT_CLICK:
        return (PICK if menuOpen else UPDATE_FIBER), None
    if line == ih.RIGHT_CLICK:
        return (BACK if menuOpen else SELECTION), None
    if line == ih.MIDDLE_CLICK:
        return CENTRE_TOOL, None
    if line in (ih.WHEEL_UP, ih.WHEEL_DOWN):
        up = line == ih.WHEEL_UP
        if menuOpen:
            return (MENU_UP if up else MENU_DOWN), None
        return (SLICE_UP if up else SLICE_DOWN), None
    if line.startswith(ih.UP_PREFIX):
        name = line[len(ih.UP_PREFIX):]
        if name in SLICE_KEYS:
            return SLICE_OFF, SLICE_KEYS[name]
        return None, None
    if not line.startswith(ih.DOWN_PREFIX):
        return None, None
    name = line[len(ih.DOWN_PREFIX):]
    if name == "m":
        return MENU, None
    if name == "space":
        return VOICE_TOGGLE, None
    if name in SLICE_KEYS:
        return SLICE_ON, SLICE_KEYS[name]
    if name == "plus":
        return GROW, None
    if name == "minus":
        return SHRINK, None
    if name == "t":
        return CYCLE_TOOL, None
    if name == "z" and "ctrl" in held:
        return UNDO, None
    if name == "c":
        return RECENTRE, None
    if name == "f":
        return FACE, None
    if menuOpen and name == "enter":
        return PICK, None
    if menuOpen and name == "esc":
        return CLOSE_MENU, None
    return None, None


def trackHeld(held, line):
    if line.startswith(ih.DOWN_PREFIX):
        held.add(line[len(ih.DOWN_PREFIX):])
    elif line.startswith(ih.UP_PREFIX):
        held.discard(line[len(ih.UP_PREFIX):])


def parseMove(line):
    if not line.startswith(ih.MOVE_PREFIX):
        return None
    try:
        dx, dy = line[len(ih.MOVE_PREFIX):].split()
        return int(dx), int(dy)
    except ValueError:
        return None


def moveTool(distanceMm, lateralMm, dx, dy, minMm, maxMm):
    distance = max(minMm, min(maxMm, distanceMm - dy * MOUSE_MM_PER_PIXEL))
    lateral = max(-LATERAL_MAX_MM, min(LATERAL_MAX_MM, lateralMm + dx * MOUSE_MM_PER_PIXEL))
    return distance, lateral


def hookMode(sessionReady, passthrough, kmMode, framesFlowing):
    if not (sessionReady and passthrough and framesFlowing):
        return ih.OFF
    return ih.FULL if kmMode else ih.WATCH
