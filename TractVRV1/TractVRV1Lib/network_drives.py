import ctypes
import os
import string
import threading
import time

DRIVE_REMOTE = 4


def remoteDrives():
    if os.name != "nt":
        return []
    kernel = ctypes.windll.kernel32
    mask = kernel.GetLogicalDrives()
    return [f"{letter}:\\" for i, letter in enumerate(string.ascii_uppercase)
            if mask >> i & 1 and kernel.GetDriveTypeW(f"{letter}:\\") == DRIVE_REMOTE]


def remoteName(drive):
    if os.name != "nt":
        return ""
    size = ctypes.c_ulong(1024)
    buffer = ctypes.create_unicode_buffer(size.value)
    ok = ctypes.windll.mpr.WNetGetConnectionW(drive.rstrip("\\"), buffer, ctypes.byref(size)) == 0
    return buffer.value if ok else ""


def silentDrives(drives, timeoutS, probe=os.path.isdir):
    answered = set()

    def ask(drive):
        probe(drive)
        answered.add(drive)

    threads = [threading.Thread(target=ask, args=(drive,), daemon=True) for drive in drives]
    for thread in threads:
        thread.start()
    end = time.monotonic() + timeoutS
    for thread in threads:
        thread.join(max(0.0, end - time.monotonic()))
    return [drive for drive in drives if drive not in answered]
