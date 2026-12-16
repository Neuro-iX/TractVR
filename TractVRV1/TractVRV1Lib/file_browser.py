import os
import sys

BUNDLE_EXTENSIONS = (".vtk", ".vtp")
SUBJECT_MARKER = os.path.join("mri", "T1.mgz")
DRIVE_FIXED = 3
ROOT = ""


def fixedDrives():
    if sys.platform != "win32":
        return ["/"]
    import ctypes
    kernel = ctypes.windll.kernel32
    mask = kernel.GetLogicalDrives()
    drives = []
    for i in range(26):
        if mask & (1 << i):
            drive = f"{chr(ord('A') + i)}:\\"
            if kernel.GetDriveTypeW(drive) == DRIVE_FIXED:
                drives.append(drive)
    return drives


def _driveOf(path):
    drive = os.path.splitdrive(os.path.abspath(path))[0]
    return drive.upper() + "\\" if drive else "/"


def isAllowed(path, drives):
    if not path:
        return False
    if path.startswith("\\\\") or path.startswith("//"):
        return False
    return _driveOf(path) in [d.upper() for d in drives]


def isSubject(folder):
    return os.path.isfile(os.path.join(folder, SUBJECT_MARKER))


class Entry:
    def __init__(self, label, path, kind):
        self.label = label
        self.path = path
        self.kind = kind

    def __repr__(self):
        return f"Entry({self.label!r}, {self.path!r}, {self.kind!r})"


class FileBrowser:
    def __init__(self, mode, drives, home, start=None, shortcuts=()):
        self.mode = mode
        self.drives = list(drives)
        self.home = home
        self.shortcuts = [s for s in shortcuts if s]
        self.error = None
        self.folder = ROOT
        self.entries = []
        if start and isAllowed(start, self.drives) and os.path.isdir(start):
            self.open(start)
        else:
            self.open(ROOT)

    def open(self, folder):
        self.folder = folder
        self.error = None
        self.entries = self._pinned() + self._list(folder)

    def up(self):
        if self.folder == ROOT:
            return False
        trimmed = self.folder.rstrip("\\/") or self.folder
        parent = os.path.dirname(trimmed)
        self.open(ROOT if not parent or parent == trimmed else parent)
        return True

    def pinnedCount(self):
        return len(self._pinned())

    def _pinned(self):
        if self.mode != "save":
            return []
        rows = [Entry(f"Folder: {_name(s)}", s, "shortcut") for s in self.shortcuts]
        if self.folder != ROOT:
            rows.append(Entry(f"Save here: {_name(self.folder)}", self.folder, "here"))
        return rows

    def _list(self, folder):
        if folder == ROOT:
            rows = [Entry(f"Drive {d.rstrip(chr(92))}", d, "folder") for d in self.drives]
            if self.home and isAllowed(self.home, self.drives):
                rows.append(Entry(f"Home: {_name(self.home)}", self.home, "folder"))
            return rows
        if not isAllowed(folder, self.drives):
            self.error = "Not a local drive"
            return []
        folders, files = [], []
        try:
            with os.scandir(folder) as it:
                for item in it:
                    if item.name.startswith((".", "$")):
                        continue
                    try:
                        isDir = item.is_dir()
                    except OSError:
                        continue
                    if isDir:
                        kind = "subject" if self.mode == "subject" and isSubject(item.path) else "folder"
                        folders.append(Entry(item.name, item.path, kind))
                    elif self.mode == "bundle" and item.name.lower().endswith(BUNDLE_EXTENSIONS):
                        files.append(Entry(item.name, item.path, "file"))
        except OSError as e:
            self.error = e.strerror or "Cannot open"
            return []
        key = lambda e: e.label.lower()
        return sorted(folders, key=key) + sorted(files, key=key)

    def title(self):
        return "This PC" if self.folder == ROOT else _name(self.folder)


def _name(path):
    stripped = path.rstrip("\\/")
    return os.path.basename(stripped) or path
