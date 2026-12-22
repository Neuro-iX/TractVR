import os
import queue
import subprocess
import sys
import threading
import time

LEFT_CLICK, RIGHT_CLICK, MIDDLE_CLICK = "left click", "right click", "middle click"
WHEEL_UP, WHEEL_DOWN = "wheel up", "wheel down"
KEY_PREFIX = "key "
DOWN_PREFIX, UP_PREFIX = "down ", "up "
MOVE_PREFIX = "move "
TOGGLE = "toggle"
TYPING_ON, TYPING_OFF = "typing 1", "typing 0"
MODE_PREFIX = "mode "
ALIVE = "alive"
RELEASED, RESUMED = "released", "resumed"
OFF, WATCH, FULL = "off", "watch", "full"
BACK, DONE, CANCEL = "Back", "Done", "Cancel"
WHEEL_NOTCH = 120
MOVE_EVERY_S = 0.01
STOP_WAIT_S = 0.5
SILENT_RELEASE_S = 1.0
BEAT_EVERY_S = 0.2
SILENCE_CHECK_S = 0.1

WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP = 0x0201, 0x0202, 0x0204, 0x0205
WM_MBUTTONDOWN, WM_MBUTTONUP = 0x0207, 0x0208
WM_MOUSEWHEEL = 0x020A
SHIFT_KEYS = {0x10, 0xA0, 0xA1}
CTRL_KEYS = {0x11, 0xA2, 0xA3}
ESCAPE_KEYS = {0x12, 0xA4, 0xA5, 0x5B, 0x5C}
MODIFIER_KEYS = SHIFT_KEYS | CTRL_KEYS | ESCAPE_KEYS | {0x14}
TOGGLE_KEYS = {0x13, 0x7B}
CLICKS = {WM_LBUTTONDOWN: LEFT_CLICK, WM_RBUTTONDOWN: RIGHT_CLICK, WM_MBUTTONDOWN: MIDDLE_CLICK}
SWALLOWED_MOUSE = {WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP,
                   WM_MBUTTONDOWN, WM_MBUTTONUP, WM_MOUSEWHEEL}
KEY_NAMES = {0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x13: "pause", 0x1B: "esc", 0x20: "space",
             0x21: "pageup", 0x22: "pagedown", 0x23: "end", 0x24: "home", 0x25: "left", 0x26: "up",
             0x27: "right", 0x28: "down", 0x2D: "insert", 0x2E: "delete", 0x6B: "plus", 0x6D: "minus",
             0xBB: "plus", 0xBD: "minus", 0x14: "capslock"}


def wheelSteps(mouseData):
    delta = (mouseData >> 16) & 0xFFFF
    if delta >= 0x8000:
        delta -= 0x10000
    notches = int(delta / WHEEL_NOTCH)
    return [WHEEL_UP if notches > 0 else WHEEL_DOWN] * abs(notches)


def keyFor(vk, shift, caps):
    if 0x41 <= vk <= 0x5A:
        letter = chr(vk).lower()
        return letter.upper() if shift != caps else letter
    if 0x30 <= vk <= 0x39 and not shift:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return chr(vk - 0x30)
    if vk == 0xBD:
        return "_" if shift else "-"
    if vk == 0x6D:
        return "-"
    return {0x08: BACK, 0x0D: DONE, 0x1B: CANCEL}.get(vk)


def keyName(vk):
    if 0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39:
        return chr(vk).lower()
    if 0x70 <= vk <= 0x87:
        return f"f{vk - 0x6F}"
    if vk in SHIFT_KEYS:
        return "shift"
    if vk in CTRL_KEYS:
        return "ctrl"
    if vk in ESCAPE_KEYS:
        return "alt" if vk in {0x12, 0xA4, 0xA5} else "win"
    return KEY_NAMES.get(vk, f"vk{vk:02x}")


class KeyState:
    def __init__(self):
        self.held = set()
        self.typing = False
        self.mode = OFF
        self.wanted = OFF
        self.heardAt = 0.0

    def key(self, message, vk, caps):
        down = message in (WM_KEYDOWN, WM_SYSKEYDOWN)
        repeat = down and vk in self.held
        (self.held.add if down else self.held.discard)(vk)
        if self.mode == OFF:
            return [], False
        if vk in TOGGLE_KEYS:
            return ([TOGGLE] if down and not repeat else []), True
        if self.mode != FULL:
            return [], False
        edge = [] if repeat else [(DOWN_PREFIX if down else UP_PREFIX) + keyName(vk)]
        if vk in MODIFIER_KEYS:
            return edge, False
        if self.held & ESCAPE_KEYS:
            return [], False
        if self.typing:
            if not down:
                return edge, True
            key = None if self.held & CTRL_KEYS else keyFor(vk, bool(self.held & SHIFT_KEYS), caps)
            return ([KEY_PREFIX + key] if key else []), True
        return edge, True

    def mouse(self, message, mouseData=0):
        if self.mode != FULL or message not in SWALLOWED_MOUSE:
            return [], False
        if message in CLICKS:
            return [CLICKS[message]], True
        if message == WM_MOUSEWHEEL:
            return wheelSteps(mouseData), True
        return [], True

    def command(self, line, now=None):
        if now is not None:
            self.heardAt = now
        line = line.strip()
        if line in (TYPING_ON, TYPING_OFF):
            self.typing = line == TYPING_ON
        elif line.startswith(MODE_PREFIX):
            mode = line[len(MODE_PREFIX):]
            if mode in (OFF, WATCH, FULL):
                self.mode = self.wanted = mode
                return mode
        return None

    def checkSilence(self, now):
        silent = now - self.heardAt > SILENT_RELEASE_S
        if silent and self.mode != OFF:
            self.mode = OFF
            return RELEASED
        if not silent and self.mode != self.wanted:
            self.mode = self.wanted
            return RESUMED
        return None


class InputHook:
    def __init__(self):
        self.events = queue.Queue()
        self._process = None
        self._typing = False
        self._mode = OFF
        self._beatAt = 0.0

    @property
    def running(self):
        return self._process is not None and self._process.poll() is None

    @property
    def mode(self):
        return self._mode if self.running else OFF

    def start(self):
        if self.running:
            return True
        if os.name != "nt":
            print("[VR][keys] the PC keyboard and mouse hook needs Windows")
            return False
        python = os.path.join(os.path.dirname(sys.executable), "python-real.exe")
        if not os.path.exists(python):
            python = sys.executable
        try:
            self._process = subprocess.Popen(
                [python, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            print(f"[VR][keys] hook not started: {error}")
            self._process = None
            return False
        self._typing = False
        self._mode = OFF
        self.events = queue.Queue()
        threading.Thread(target=self._read, args=(self._process, self.events), daemon=True).start()
        return True

    def stop(self):
        process, self._process = self._process, None
        self._mode = OFF
        if process is None:
            return
        try:
            process.stdin.close()
            process.wait(timeout=STOP_WAIT_S)
        except (OSError, subprocess.TimeoutExpired):
            process.terminate()

    def setMode(self, mode):
        if mode == OFF:
            self.stop()
            return True
        if not self.start():
            return False
        if mode != self._mode:
            self._mode = mode
            self._send(MODE_PREFIX + mode)
        return True

    def beat(self, now):
        if self.running and self._mode != OFF and now - self._beatAt >= BEAT_EVERY_S:
            self._beatAt = now
            self._send(ALIVE)

    def setTyping(self, typing):
        if typing == self._typing or not self.running:
            return
        self._typing = typing
        self._send(TYPING_ON if typing else TYPING_OFF)

    def _send(self, line):
        try:
            self._process.stdin.write(line + "\n")
            self._process.stdin.flush()
        except OSError:
            pass

    @staticmethod
    def _read(process, events):
        for line in process.stdout:
            events.put(line.rstrip("\n"))


def _run():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    if not user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
        user32.SetProcessDPIAware()
    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    class MSLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.SetWindowsHookExW.restype = wintypes.HHOOK
    user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype = LRESULT
    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.GetKeyState.restype = ctypes.c_short
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE

    user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HMONITOR

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]

    out = queue.Queue()
    state = KeyState()
    lock = threading.Lock()
    motion = {"dx": 0, "dy": 0, "anchor": None, "home": None}

    def cursor():
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        return point

    def holdCursor(full):
        with lock:
            if full and motion["anchor"] is None:
                home = cursor()
                info = MONITORINFO()
                info.cbSize = ctypes.sizeof(MONITORINFO)
                x, y = home.x, home.y
                if user32.GetMonitorInfoW(user32.MonitorFromPoint(home, 2), ctypes.byref(info)):
                    r = info.rcMonitor
                    x, y = (r.left + r.right) // 2, (r.top + r.bottom) // 2
                user32.SetCursorPos(x, y)
                motion["home"], motion["anchor"] = (home.x, home.y), (x, y)
            elif not full and motion["anchor"] is not None:
                home = motion["home"]
                motion["anchor"] = motion["home"] = None
                user32.SetCursorPos(*home)

    def write():
        while True:
            try:
                line = out.get(timeout=MOVE_EVERY_S)
            except queue.Empty:
                line = None
            with lock:
                dx, dy = motion["dx"], motion["dy"]
                motion["dx"] = motion["dy"] = 0
            if dx or dy:
                sys.stdout.write(f"{MOVE_PREFIX}{dx} {dy}\n")
            if line is not None:
                sys.stdout.write(line + "\n")
            if line is not None or dx or dy:
                sys.stdout.flush()

    def onMouse(code, message, data):
        if code == 0:
            info = MSLLHOOKSTRUCT.from_address(data)
            lines, swallow = state.mouse(message, info.mouseData)
            if message == WM_MOUSEMOVE and swallow:
                with lock:
                    anchor = motion["anchor"]
                    if anchor is not None:
                        motion["dx"] += info.pt.x - anchor[0]
                        motion["dy"] += info.pt.y - anchor[1]
            for line in lines:
                out.put(line)
            if swallow:
                return 1
        return user32.CallNextHookEx(None, code, message, data)

    def onKey(code, message, data):
        if code == 0:
            vk = KBDLLHOOKSTRUCT.from_address(data).vkCode
            lines, swallow = state.key(message, vk, bool(user32.GetKeyState(0x14) & 1))
            for line in lines:
                out.put(line)
            if swallow:
                return 1
        return user32.CallNextHookEx(None, code, message, data)

    mouseProc, keyProc = HOOKPROC(onMouse), HOOKPROC(onKey)
    module = kernel32.GetModuleHandleW(None)
    hooks = [user32.SetWindowsHookExW(14, mouseProc, module, 0), user32.SetWindowsHookExW(13, keyProc, module, 0)]
    if not all(hooks):
        sys.stdout.write(f"error hook {ctypes.get_last_error()}\n")
        sys.stdout.flush()
        return
    thread = kernel32.GetCurrentThreadId()

    def listen():
        for line in sys.stdin:
            with lock:
                mode = state.command(line, time.monotonic())
            if mode is not None:
                holdCursor(mode == FULL)
        holdCursor(False)

    def watchSilence():
        while True:
            time.sleep(SILENCE_CHECK_S)
            with lock:
                change = state.checkSilence(time.monotonic())
            if change is not None:
                holdCursor(state.mode == FULL)
                out.put(change)
        user32.PostThreadMessageW(thread, 0x0012, 0, 0)

    threading.Thread(target=write, daemon=True).start()
    threading.Thread(target=listen, daemon=True).start()
    threading.Thread(target=watchSilence, daemon=True).start()
    out.put("ready")
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        pass
    for hook in hooks:
        user32.UnhookWindowsHookEx(hook)


if __name__ == "__main__":
    _run()
