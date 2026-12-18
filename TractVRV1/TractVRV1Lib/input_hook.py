import os
import queue
import subprocess
import sys
import threading

LEFT_CLICK, RIGHT_CLICK, WHEEL_UP, WHEEL_DOWN = "right push", "left push", "up", "down"
KEY_PREFIX = "key "
TYPING_ON, TYPING_OFF = "typing 1", "typing 0"
BACK, DONE, CANCEL = "Back", "Done", "Cancel"
WHEEL_NOTCH = 120

WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP = 0x0201, 0x0202, 0x0204, 0x0205
WM_MOUSEWHEEL = 0x020A
SHIFT_KEYS = {0x10, 0xA0, 0xA1}
HOLD_KEYS = {0x11, 0x12, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C}
PASS_KEYS = SHIFT_KEYS | HOLD_KEYS | {0x14}
CLICKS = {WM_LBUTTONDOWN: LEFT_CLICK, WM_RBUTTONDOWN: RIGHT_CLICK}
SWALLOWED_MOUSE = {WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP, WM_MOUSEWHEEL}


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


class KeyState:
    def __init__(self):
        self.held = set()
        self.typing = False

    def key(self, message, vk, caps):
        down = message in (WM_KEYDOWN, WM_SYSKEYDOWN)
        if vk in SHIFT_KEYS | HOLD_KEYS:
            (self.held.add if down else self.held.discard)(vk)
        if not self.typing or vk in PASS_KEYS or self.held & HOLD_KEYS:
            return None, False
        return (keyFor(vk, bool(self.held & SHIFT_KEYS), caps) if down else None), True


class InputHook:
    def __init__(self):
        self.events = queue.Queue()
        self._process = None
        self._typing = False

    @property
    def running(self):
        return self._process is not None and self._process.poll() is None

    def start(self):
        if self.running:
            return True
        if os.name != "nt":
            print("[VR][mouse] mouse and keyboard need Windows")
            return False
        python = os.path.join(os.path.dirname(sys.executable), "python-real.exe")
        if not os.path.exists(python):
            python = sys.executable
        try:
            self._process = subprocess.Popen(
                [python, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as error:
            print(f"[VR][mouse] hook not started: {error}")
            self._process = None
            return False
        self._typing = False
        self.events = queue.Queue()
        threading.Thread(target=self._read, args=(self._process, self.events), daemon=True).start()
        return True

    def stop(self):
        process, self._process = self._process, None
        if process is not None:
            process.terminate()

    def setTyping(self, typing):
        if typing == self._typing or not self.running:
            return
        self._typing = typing
        try:
            self._process.stdin.write((TYPING_ON if typing else TYPING_OFF) + "\n")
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

    out = queue.Queue()
    state = KeyState()

    def write():
        while True:
            sys.stdout.write(out.get() + "\n")
            sys.stdout.flush()

    def onMouse(code, message, data):
        if code == 0 and message in SWALLOWED_MOUSE:
            if message in CLICKS:
                out.put(CLICKS[message])
            elif message == WM_MOUSEWHEEL:
                for step in wheelSteps(MSLLHOOKSTRUCT.from_address(data).mouseData):
                    out.put(step)
            return 1
        return user32.CallNextHookEx(None, code, message, data)

    def onKey(code, message, data):
        if code == 0:
            vk = KBDLLHOOKSTRUCT.from_address(data).vkCode
            key, swallow = state.key(message, vk, bool(user32.GetKeyState(0x14) & 1))
            if key is not None:
                out.put(KEY_PREFIX + key)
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
            state.typing = line.strip() == TYPING_ON
        user32.PostThreadMessageW(thread, 0x0012, 0, 0)

    threading.Thread(target=write, daemon=True).start()
    threading.Thread(target=listen, daemon=True).start()
    out.put("ready")
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        pass
    for hook in hooks:
        user32.UnhookWindowsHookEx(hook)


if __name__ == "__main__":
    _run()
